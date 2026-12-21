"""发布前自检：确认「仓库该有什么」「发行包该有什么」都没搞混。

用法：

    python tools\\check_release_ready.py
    python tools\\check_release_ready.py --allow-dirty   # 调试时跳过工作区干净检查

任何一条不过就以 1 退出。检查项与 docs/PACKAGE.md 的表格一一对应。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION_RE = re.compile(r'^version\s*=\s*"([^"]+)"', re.MULTILINE)

# 仓库里绝不能出现的本机/运行产物
TRACKED_BAD = (
    "python/", "logs/", "cache/", "screenshots/", "dist/",
    "stealth_shadow.txt", "stealth_launch.cmd", "stealth_build.log",
    ".workbuddy/", "__pycache__", ".pyc",
    "configs/main_window.json", "configs/devices.json", "configs/_ok.json",
    "configs/tasks_page.json", "configs/log_window.json",
    "configs/Notification.json", "configs/EndgameTab.json",
    "configs/custom_team_variants/",
)
# 发行包里绝不能出现的开发文件/本机文件（只按包根相对路径判断，
# 避免把 python/Lib/site-packages 里第三方包自带的 tests/tools 当成违规）
ZIP_BAD_TOP = ("tests/", "tools/", ".github/", ".git/", ".workbuddy/",
               "docs/release-notes/")
ZIP_BAD_EXACT = ("main_debug.py", "stealth_shadow.txt", "stealth_launch.cmd",
                 "stealth_build.log", "docs/DEVLOG.md", "docs/PACKAGE.md",
                 "docs/KNOWN-ISSUES.md")
EMPTY_RUNTIME_DIRS = ("logs/", "cache/", "screenshots/")


def package_leak(name: str) -> bool:
    prefix = "coco-ww-GB/"
    if not name.startswith(prefix):
        return False
    rel = name[len(prefix):]
    if any(rel.startswith(part) for part in ZIP_BAD_TOP):
        return True
    if rel in ZIP_BAD_EXACT:
        return True
    # 加密发行形态（§18）：包根引导文件 _enc_boot.pyc 是预期明文产物，
    # 只有这一个 .pyc 合法（其余 .pyc 仍按泄漏处理）
    if rel == "_enc_boot.pyc":
        return False
    if "__pycache__" in rel or rel.endswith(".pyc"):
        return True
    if any(rel.startswith(part) for part in EMPTY_RUNTIME_DIRS):
        # 只允许顶层的空目录条目（以 / 结尾），不允许任何文件
        return not rel.endswith("/")
    return False
PUBLIC_BAD_WORDS = ("stealthfw", "stealth.json", "stealth/", "宿主", "补丁",
                    "隐蔽层", "host_patches", "pyappify", "junction",
                    "上游基线", "修订位", "零宿主", "window_sweep", "MCWW",
                    "补装源")

results: list[tuple[bool, str, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((ok, name, detail))


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--allow-dirty", action="store_true")
    args = parser.parse_args()

    text = (ROOT / "config.py").read_text(encoding="utf-8")
    found = VERSION_RE.search(text)
    if not found:
        print("[FAIL] config.py 里找不到 version")
        return 1
    version = found.group(1)
    print(f"版本：{version}\n")

    if not args.allow_dirty:
        dirty = git("status", "--porcelain").strip()
        check("工作区干净", not dirty, dirty[:300] if dirty else "")

    # 版本三处一致
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    m = re.search(r"当前版本：\*\*(v[0-9.]+)\*\*", changelog)
    check("CHANGELOG 当前版本一致", bool(m) and m.group(1) == version,
          f"CHANGELOG={m.group(1) if m else '未找到'}")
    note = ROOT / "docs" / "release-notes" / f"{version}.md"
    check("存在公开发布说明", note.is_file(), str(note.relative_to(ROOT)))

    # 仓库不该跟踪的东西
    tracked = git("ls-files").splitlines()
    bad = [p for p in tracked if any(k in p for k in TRACKED_BAD)]
    check("仓库未误跟踪本机/运行产物", not bad, ", ".join(bad[:8]))

    # git 里的 seed 必须是 null
    staged = subprocess.run(["git", "show", ":stealth.json"], cwd=ROOT,
                            capture_output=True, text=True).stdout
    try:
        seed = json.loads(staged).get("seed")
    except Exception:
        seed = "解析失败"
    check("git 中 stealth.json 无 seed", seed is None, f"seed={seed!r}")

    # 发行包与校验
    zip_path = ROOT / "dist" / f"coco-ww-GB_{version}_share.zip"
    sha_path = Path(str(zip_path) + ".sha256")
    check("发行包存在", zip_path.is_file(), zip_path.name)
    if not zip_path.is_file():
        return report()
    digest = hashlib.sha256()
    with zip_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    actual = digest.hexdigest()
    expected = sha_path.read_text(encoding="ascii").split()[0] if sha_path.is_file() else ""
    check("sha256 文件存在且一致", actual == expected, f"zip={actual[:12]}… sha={expected[:12] or '无'}…")

    with zipfile.ZipFile(zip_path) as zf:
        names = zf.namelist()
        check("zip 完整性", zf.testzip() is None)
        check("含 python/python.exe", "coco-ww-GB/python/python.exe" in names)
        root_bats = [n for n in names if n.count("/") == 1 and n.endswith(".bat")]
        # v2.0.2.24 起：有且只有一个启动器——换身份并入隐蔽模式启动器默认行为，
        # .23 的第二个「换seed启动器.bat」已被维护者否决删除。
        check("根目录启动器白名单（仅一个）",
              root_bats == ["coco-ww-GB/启动 coco-ww (隐蔽模式).bat"], str(root_bats))
        # 加密发行形态（§18）：业务代码在 cocoww.enc 容器里，磁盘只有 stub + 引导
        for need in ("首次使用.txt", "NOTICE.md", "LICENSE.txt", "config.py",
                     "cocoww.enc", "_enc_boot.pyc", "stealthfw/__init__.py"):
            check(f"含 {need}", f"coco-ww-GB/{need}" in names)
        leaked = [n for n in names if package_leak(n)]
        check("包内无开发文件/本机文件", not leaked, ", ".join(leaked[:6]))
        data = json.loads(zf.read("coco-ww-GB/stealth.json"))
        check("包内 stealth.json 无 seed", data.get("seed") is None)
        basic = json.loads(zf.read("coco-ww-GB/configs/Basic Options.json"))
        check("包内默认不建快捷方式",
              basic.get("Create Desktop Shortcut") is False and basic.get("Create Start Menu Shortcut") is False)

    if note.is_file():
        body = note.read_text(encoding="utf-8")
        hits = [w for w in PUBLIC_BAD_WORDS if w in body]
        check("发布说明无开发内部词", not hits, ", ".join(hits))

    # dist 保留最近 4 版发行包（与 OKWW-GB 同策略，2026-12-17 维护者要求：
    # 旧版包是资源事故恢复的生命线，禁止"只留最新"删旧包；旧包必须配对 sha）。
    import re as _re
    dist = ROOT / "dist"
    zips = sorted(
        (m.group(1), p)
        for p in dist.glob("coco-ww-GB_v*_share.zip")
        if (m := _re.match(r"coco-ww-GB_(v.+)_share\.zip", p.name))
    )
    KEEP_N = 4
    keep = {v for v, _ in zips[-KEEP_N:]}
    if version not in keep:
        check("dist 保留最近 4 版", False, f"当前版本 {version} 的 zip 不在 dist/")
    else:
        keep.add(version)
    unpaired = [p.name for v, p in zips if v in keep
                and not p.with_suffix(".zip.sha256").exists()]
    check("dist 旧版包 sha 配对", not unpaired, ", ".join(unpaired[:6]))
    stale = [p.name for v, p in zips if v not in keep]
    stale += [p.name for p in dist.glob("*.sha256")
              if not any(p.name.startswith(f"coco-ww-GB_{v}_share.zip") for v in keep)]
    check("dist 保留最近 4 版（超期清理提醒）", not stale, ", ".join(stale[:6]))

    return report()


def report() -> int:
    print()
    failed = 0
    for ok, name, detail in results:
        mark = "[ok  ]" if ok else "[FAIL]"
        print(f"{mark} {name}" + (f"  —— {detail}" if detail and not ok else ""))
        failed += 0 if ok else 1
    print(f"\n{len(results) - failed}/{len(results)} 通过")
    if failed:
        print("发布前请先修掉上面的 FAIL 项。")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
