"""把当前 coco-ww-GB 打包成可以发给别人用的 zip（去掉本机痕迹与运行产物）。

用法：

    python tools\\build_share_zip.py                 # 输出 dist\\coco-ww-GB_v<版本>_share.zip
    python tools\\build_share_zip.py --out D:\\x.zip  # 指定输出
    python tools\\build_share_zip.py --dry-run        # 只统计，不写文件

打包口径
--------
1. **文件白名单来自 git**：只打 `git ls-files` 跟踪的文件。本机运行产生的
   logs / cache / screenshots / __pycache__ / configs 里的窗口状态、设备、罗盘
   等都不会进包；`python/` 被 .gitignore 忽略，单独整目录带上（自带运行时）。
2. **stealth.json 去掉 seed**：对方第一次启动会在他自己的 %LOCALAPPDATA% 下
   派生一套中性名与影子目录，不会和你的一模一样。
3. **不带本机生成的影子文件**：stealth_shadow.txt / stealth_launch.cmd /
   stealth_build.log 由启动器在对方机器上重建。
4. 保留空目录 logs / screenshots / cache，程序启动时不用自己建。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ZIP_TOP = "coco-ww-GB"

# git 跟踪之外、但必须整目录打进去的运行时
EXTRA_DIRS = ["python"]

# 即使被 git 跟踪也不该进包的本机/开发文件
SKIP_NAMES = {
    ".gitignore", ".gitattributes",
    "stealth_shadow.txt", "stealth_launch.cmd", "stealth_build.log",
    # 源码里保留，但不进发行包：防止使用者误点绕过隐蔽层 / 暴露调试控制台。
    # 发行包根目录只留「启动 coco-ww (隐蔽模式).bat」一个入口。
    "启动 coco-ww.bat", "调试启动(带控制台).bat",
    # 开发文档与发布说明不随包分发（README/首次使用/NOTICE 才面向用户）
    "DEVLOG.md", "PACKAGE.md", "KNOWN-ISSUES.md",
    # 开发用入口，不面向使用者
    "main_debug.py",
}
SKIP_SUFFIX = {".pyc", ".pyo"}
SKIP_DIRS = {".git", ".github", ".workbuddy", "dist", "tools", "__pycache__",
             "logs", "cache", "screenshots", "release-notes",
             # 开发用，不面向使用者
             "tests"}

EMPTY_DIRS = ["logs", "screenshots", "cache"]


def git_files() -> list[Path]:
    result = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True)
    if result.returncode != 0:
        raise SystemExit("git ls-files 失败：这不是一个 git 仓库？")
    names = result.stdout.decode("utf-8", "replace").split("\0")
    return [ROOT / name for name in names if name]


def collect() -> tuple[list[Path], list[Path]]:
    files: list[Path] = []
    for path in git_files():
        rel = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if path.name in SKIP_NAMES or path.suffix in SKIP_SUFFIX:
            continue
        if path.is_file():
            files.append(path)

    extra: list[Path] = []
    for dirname in EXTRA_DIRS:
        base = ROOT / dirname
        if not base.is_dir():
            continue
        for current, dirs, names in os.walk(base):
            dirs[:] = [d for d in dirs if d not in {"__pycache__"}]
            for name in names:
                if Path(name).suffix in SKIP_SUFFIX:
                    continue
                extra.append(Path(current) / name)
    return files, extra


def version() -> str:
    text = (ROOT / "config.py").read_text(encoding="utf-8")
    found = re.search(r'^version\s*=\s*"([^"]+)"', text, re.MULTILINE)
    if not found:
        raise SystemExit("config.py 里找不到 version =")
    return found.group(1)


def override(full: Path) -> bytes | None:
    """返回替换后的内容；None 表示按原文件写入。"""
    if full.name == "stealth.json":
        data = json.loads(full.read_text(encoding="utf-8-sig"))
        data.pop("seed", None)
        return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    if full.name == "Basic Options.json":
        # 发布包默认不往对方桌面/开始菜单写快捷方式：入口统一走启动 bat。
        data = json.loads(full.read_text(encoding="utf-8-sig"))
        data["Create Start Menu Shortcut"] = False
        data["Create Desktop Shortcut"] = False
        return (json.dumps(data, indent=4, ensure_ascii=False) + "\n").encode("utf-8")
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if not (ROOT / "stealthfw").is_dir():
        raise SystemExit("这不是 coco-ww-GB 根目录（找不到 stealthfw/）")

    ver = version()
    out = Path(args.out) if args.out else ROOT / "dist" / f"coco-ww-GB_{ver}_share.zip"
    tracked, extra = collect()

    print(f"根目录 : {ROOT}")
    print(f"版本   : {ver}")
    print(f"跟踪文件: {len(tracked)}，运行时文件: {len(extra)}")
    print(f"输出   : {out}")
    if args.dry_run:
        print("--dry-run：没有写文件")
        return 0

    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()

    total_in = 0
    manifest_files: dict[str, dict] = {}
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for rel_dir in EMPTY_DIRS:
            zf.writestr(f"{ZIP_TOP}/{rel_dir}/", "")
        for full in tracked + extra:
            rel = full.relative_to(ROOT).as_posix()
            arc = f"{ZIP_TOP}/{rel}"
            data = override(full)
            if data is None:
                # 跟踪文件用 git blob 的字节（与 raw.githubusercontent/jsDelivr/CNB
                # 下载到的完全一致）：工作树是 checkout 出来的 CRLF，git blob 是 LF，
                # 在线更新按清单 sha 逐文件比对，两边必须同源——否则全是假差异。
                blob = subprocess.run(["git", "show", f"HEAD:{rel}"], capture_output=True,
                                      cwd=str(ROOT)).stdout
                payload = blob if blob else full.read_bytes()
                zf.writestr(arc, payload)
                total_in += len(payload)
            else:
                zf.writestr(arc, data)
                payload = data
                total_in += len(data)
            # 在线更新清单：与 zip 内容严格一致（git archive 会把 CRLF 归一成 LF，
            # 用它生成的清单和实发文件 sha 对不上——v2.0.2.16 实测踩过）。
            # 排除更新器不参与的部分：运行时 python/（FORBIDDEN）、cache/logs、
            # 用户数据 configs/ 与 stealth.json（seed）——清单里就不能出现这些路径。
            import hashlib
            if (data is None and full in tracked
                    and not rel.startswith(("python/", ".git/", "cache/", "logs/", "configs/",
                                            ".update/", "update-manifest.json"))
                    and rel != "stealth.json"):
                manifest_files[rel] = {
                    "sha256": hashlib.sha256(payload).hexdigest(),
                    "size": len(payload),
                }

    size = out.stat().st_size
    print(f"完成：原始 {total_in/1024/1024:.0f} MB -> 压缩 {size/1024/1024:.0f} MB")
    # 发软件内更新清单（与 release_manifest.py 同格式，但以 zip 实际内容为准）
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                            cwd=str(ROOT)).stdout.strip()
    manifest = {"format": 1, "version": ver, "commit": commit, "files": dict(sorted(manifest_files.items()))}
    manifest_path = out.parent / "update-manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"更新清单: {len(manifest_files)} 个文件 -> {manifest_path.name}")
    with zipfile.ZipFile(out) as zf:
        print("完整性检查:", "OK" if zf.testzip() is None else "损坏")
        names = zf.namelist()
        print("包含 python/python.exe:", f"{ZIP_TOP}/python/python.exe" in names)
        print("包含 stealth_shadow.txt:", any(n.endswith("stealth_shadow.txt") for n in names))
        print("包含 logs 日志:", any("/logs/" in n and n.endswith(".log") for n in names))
        print("包含 __pycache__:", any("__pycache__" in n for n in names))
        print("包含 seed:", end=" ")
        stealth = zf.read(f"{ZIP_TOP}/stealth.json").decode("utf-8")
        print("是（异常）" if '"seed"' in stealth else "否")
    return 0


if __name__ == "__main__":
    sys.exit(main())
