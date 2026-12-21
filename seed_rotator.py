"""coco-ww-GB 每次启动换身份：被主启动器调用的核心逻辑。

由「启动 coco-ww (隐蔽模式).bat」在提权后、启动软件前调用，用包内
python.exe 执行。主启动器调用本模块做完"关旧宿主 → 清旧影子 → 换新 seed"
后，再交给 stealth_run.ps1：它的 repair 会用新 seed 重建影子并启动软件。

路径按 coco 布局适配（app 目录 = 安装根，python/python.exe）。
coco 的更新清单从 zip 实际内容生成，本文件随包自带，更新器天然同步。
绝不碰用户数据：configs/logs/cache/stealth.json 的非 seed 键一律不动。

流程（rotate）：
  [1/3] 关闭上一次的影子宿主进程（psutil 按 exe 完整路径精确匹配，
        绝不误杀恰好同名的其他软件；psutil 不可用才退回 taskkill 按映像名）；
  [2/3] 清扫本项目所有旧影子运行时——复用 stealthfw.cleanup_others：
        结构识别（不依赖 seed）+ owner.txt hex 锚点（与 OKWW-GB 共存
        互不误删）+ junction 只删链接不删目标 + 正在运行的影子自动跳过。
        删不掉的（句柄类占用）改名腾位并登记重启删除，不再原地堵路；
        结束时汇报总账（已删/排队/跳过/失败）。stealthfw 不可用时退回
        只删 stealth_shadow.txt 记录的那一个；
  [3/3] 生成 32 位 hex 新 seed 写入 stealth.json（其余键原样保留）。
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time

INSTALL_ROOT = os.path.dirname(os.path.abspath(__file__))
STEALTH_JSON = os.path.join(INSTALL_ROOT, "stealth.json")
SHADOW_STATE = os.path.join(INSTALL_ROOT, "stealth_shadow.txt")

CREATION_FLAGS = 0x08000000  # CREATE_NO_WINDOW


def _read_shadow_exe() -> str:
    """stealth_shadow.txt 第一行 = 上一次影子宿主 exe 路径。"""
    if not os.path.isfile(SHADOW_STATE):
        return ""
    try:
        with open(SHADOW_STATE, "r", encoding="utf-8") as handle:
            return handle.readline().strip()
    except OSError:
        return ""


def _kill_previous(exe_path: str) -> None:
    """[1/3] 关闭上一次的影子宿主进程。杀不掉也无妨：下一步清扫的
    in-use 保护会跳过它，未删净的影子留到下次启动再补刀。"""
    if not exe_path:
        print("  [1/3] 无上次进程记录，跳过")
        return
    exe_name = os.path.basename(exe_path)
    print(f"  [1/3] 正在关闭上次宿主: {exe_name}")
    try:
        import psutil
    except ImportError:
        psutil = None
    if psutil is not None:
        target = os.path.normcase(os.path.abspath(exe_path))
        victims = []
        for proc in psutil.process_iter(["exe"]):
            try:
                proc_exe = proc.info.get("exe") or ""
            except psutil.Error:
                continue
            if proc_exe and os.path.normcase(os.path.abspath(proc_exe)) == target:
                victims.append(proc)
        if not victims:
            print("        上次宿主未在运行")
            return
        for proc in victims:
            try:
                proc.kill()
            except psutil.Error:
                pass
        _gone, alive = psutil.wait_procs(victims, timeout=10)
        if alive:
            # 2026-12-21 v2.0.6.01 真机修复（移植自 OKWW-GB v3.8.37）：第一轮
            # kill 不掉（权限/杀软延迟/终止中卡住）时不能就此放弃——宿主活着
            # 则其 exe 镜像锁住整个旧影子目录，本启清算"删不掉"。升级
            # taskkill /F /T 树杀再等。
            import subprocess
            for proc in alive:
                try:
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                                   capture_output=True, creationflags=CREATION_FLAGS)
                except OSError:
                    pass
            _gone2, alive = psutil.wait_procs(alive, timeout=15)
        print("        已退出" if not alive else
              "        部分进程未退出(可能被杀软保护)：旧影子本次会排队等重启删，下次启动再补刀")
        return
    # 降级：按映像名（影子宿主名随机派生，全局误杀概率极低）
    subprocess.run(["taskkill", "/F", "/IM", exe_name],
                   capture_output=True, creationflags=CREATION_FLAGS)
    for _ in range(10):
        result = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {exe_name}"],
            capture_output=True, creationflags=CREATION_FLAGS)
        if exe_name.lower() not in result.stdout.decode("oem", "replace").lower():
            print("        已退出")
            return
        time.sleep(1)
    print("        等待超时，继续执行")


def _delete_recorded_shadow(exe_path: str) -> None:
    """降级定点删除：只删 stealth_shadow.txt 记录的那一个影子目录。
    os.rmdir 对 junction 只删链接不删目标。"""
    if not exe_path:
        print("        无影子记录，跳过")
        return
    shadow_dir = os.path.dirname(exe_path)
    if not os.path.isdir(shadow_dir):
        print("        旧影子目录不存在，跳过")
        return
    try:
        for entry in os.scandir(shadow_dir):
            try:
                if entry.is_dir(follow_symlinks=False):
                    os.rmdir(entry.path)   # junction: 只删链接
                else:
                    os.unlink(entry.path)
            except OSError:
                pass
        os.rmdir(shadow_dir)
        print(f"        已删除: {shadow_dir}")
    except OSError as error:
        print(f"        删除失败: {error}")


def _sweep_old_shadows() -> None:
    """[2/3] 清扫本项目所有旧影子（复用 stealthfw，识别/保护单源）。"""
    print("  [2/3] 正在清扫旧影子运行时...")
    try:
        sys.path.insert(0, INSTALL_ROOT)
        from stealthfw import shadow as shadow_module
    except Exception as error:  # noqa: BLE001 - 降级不拦启动
        print(f"        stealthfw 不可用（{error}），退回定点删除")
        _delete_recorded_shadow(_read_shadow_exe())
        return
    skipped: list[str] = []
    failed: list[str] = []
    moved: list[str] = []
    try:
        removed = shadow_module.cleanup_others(
            INSTALL_ROOT, current_app=INSTALL_ROOT,
            skipped=skipped, failed=failed, moved=moved)
    except Exception as error:  # noqa: BLE001 - 降级不拦启动
        print(f"        清扫异常（{error}），退回定点删除")
        _delete_recorded_shadow(_read_shadow_exe())
        return
    for path in removed:
        print(f"        已删除: {path}")
    for path in moved:
        print(f"        删不掉，已改名腾位（重启后自动删除）: {path}")
    if not (removed or moved or failed or skipped):
        print("        没有旧影子")
    for path in skipped:
        print(f"        正在运行，已跳过: {path}")
    for path in failed:
        print(f"        删除失败，下次启动再试: {path}")
    # 2026-12-21（维护者拍板）：启动日志末尾汇总总账——"删没删"一眼可见
    print(f"        汇总：已删 {len(removed)} 个 / 排队 {len(moved)} 个"
          f"（重启自动清）/ 运行中跳过 {len(skipped)} 个 / 失败 {len(failed)} 个")


def _generate_new_seed() -> None:
    """[3/3] 生成 32 位 hex 新 seed 写入 stealth.json（其余键原样保留）。"""
    print("  [3/3] 正在生成新 seed...")
    try:
        with open(STEALTH_JSON, "r", encoding="utf-8-sig") as handle:
            settings = json.load(handle)
    except (OSError, ValueError):
        settings = {}
    seed = hashlib.sha256(os.urandom(32)).hexdigest()[:32]
    settings["seed"] = seed
    try:
        with open(STEALTH_JSON, "w", encoding="utf-8") as handle:
            json.dump(settings, handle, indent=2, ensure_ascii=False)
        print(f"        新 seed 已写入: {seed}")
    except OSError as error:
        print(f"        写入失败: {error}（本次沿用旧 seed）")


def _remove_legacy_launcher() -> None:
    """清理 .23 遗留的第二个启动器「换seed启动器.bat」。

    coco 的更新清单从 zip 生成，旧 bat 不在新版清单里也不会被自动删除，
    所以从 .23 更新上来的老用户本地会残留这个旧入口。只删这一个特定文件名
    （且仅在确认是旧启动器时删），确保发行包有且只有一个启动器。
    """
    legacy = os.path.join(INSTALL_ROOT, "换seed启动器.bat")
    if not os.path.isfile(legacy):
        return
    try:
        with open(legacy, "rb") as handle:
            head = handle.read(512)
        if b"seed_rotator.py" in head and b"Chain: this bat" in head:
            os.remove(legacy)
            print("  [cleanup] 已删除 .23 遗留的第二个启动器")
    except OSError:
        pass


def rotate() -> None:
    """换身份三步：关旧宿主 → 清旧影子 → 换新 seed。由主启动器调用。"""
    print()
    print("  ===== 每次启动换身份 =====")
    print()
    _remove_legacy_launcher()
    _kill_previous(_read_shadow_exe())
    _sweep_old_shadows()
    _generate_new_seed()
    print()


def main(argv: list[str]) -> int:
    """独立运行入口（测试/排障用）。主启动器正常运行走 import rotate()。"""
    no_launch = "--no-launch" in argv
    if not os.path.isfile(STEALTH_JSON):
        print("  首次启动，无 seed 可换（软件会自动生成）")
        return 0
    try:
        with open(STEALTH_JSON, "r", encoding="utf-8-sig") as handle:
            settings = json.load(handle)
    except (OSError, ValueError):
        settings = {}
    if not settings.get("seed"):
        print("  无 seed，首次启动，跳过轮换")
        return 0
    rotate()
    if no_launch:
        print("  (--no-launch) 只换 seed，不启动软件")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
