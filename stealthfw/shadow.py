"""Shadow runtime.

The process name and image path are the two cheapest things for a kernel
anti-cheat to check and the two most expensive for a user-mode tool to fake:
the kernel records the image path at creation time and nothing in user mode can
rewrite it afterwards.  So the runtime is *launched* from a neutral location
instead of being disguised after the fact:

    %LOCALAPPDATA%\\Programs\\<hex>\\<RandomName>.exe          <- pythonw.exe
    %LOCALAPPDATA%\\Programs\\<hex>\\python312.dll             <- hard link
    %LOCALAPPDATA%\\Programs\\<hex>\\Lib                       <- junction -> python\\Lib
    %LOCALAPPDATA%\\Programs\\<hex>\\app                       <- junction -> working dir
    %LOCALAPPDATA%\\Programs\\<hex>\\<boot>.py                 <- loader

Hard links and directory junctions cost no disk space, keep a single copy of the
runtime, and make ``sys.prefix``, ``sys.executable``, the PEB image path and the
working directory all resolve inside an unremarkable directory.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import sys

from stealthfw import naming

logger = logging.getLogger("stealthfw.shadow")

_RUNTIME_FILES = ("python312.dll", "python3.dll", "vcruntime140.dll", "vcruntime140_1.dll")
_STATE_FILE = "stealth_shadow.txt"
_LAUNCH_FILE = "stealth_launch.cmd"
# 复制模式（建不出 junction）留下的标记：记录这份副本是谁的。
_COPY_MARK = ".cocowwgb-origin"
# FILE_ATTRIBUTE_REPARSE_POINT：junction / 符号链接都带这个属性。
_REPARSE_ATTR = 0x400
# 复制 app 目录时跳过可再生物。
_COPY_SKIP = ("cache", "logs", "screenshots", "__pycache__", ".git")


def paths(app_dir: str | None = None) -> dict:
    app_dir = os.path.abspath(app_dir or os.getcwd())
    root = naming.get("shadow_dir")
    if not root:
        naming.install()
        root = naming.get("shadow_dir")
    exe = os.path.join(root, naming.get("exe_name") or "RuntimeHost.exe")
    loader = os.path.join(root, naming.get("loader_name") or "boot.py")
    return {
        "app_dir": app_dir,
        "runtime_dir": _runtime_dir(),
        "root": root,
        "exe": exe,
        "loader": loader,
        "lib_link": os.path.join(root, "Lib"),
        "app_link": os.path.join(root, "app"),
        "state": os.path.join(app_dir, _STATE_FILE),
    }


def _runtime_dir() -> str:
    """The bundled interpreter directory (``...\\python``)."""
    candidate = os.path.join(os.path.dirname(sys.executable))
    if os.path.isfile(os.path.join(candidate, "python312.dll")):
        return candidate
    # Running from the shadow already: fall back to the recorded origin.
    origin = os.environ.get("STEALTH_ORIGIN_RUNTIME", "")
    if origin and os.path.isdir(origin):
        return origin
    return candidate


def _same_file(left: str, right: str) -> bool:
    try:
        a, b = os.stat(left), os.stat(right)
        return (a.st_dev, a.st_ino) == (b.st_dev, b.st_ino)
    except OSError:
        return False


def _link_or_copy(source: str, target: str, force: bool = False) -> str:
    if os.path.exists(target):
        if _same_file(source, target):
            # Hard link already points at the runtime image.  It cannot be
            # replaced while that image is mapped (the build itself runs on it).
            return "exists"
        if not force:
            return "exists"
        try:
            os.unlink(target)
        except OSError:
            return "locked"
    try:
        os.link(source, target)
        return "hardlink"
    except OSError:
        try:
            shutil.copy2(source, target)
            return "copy"
        except OSError as error:
            raise OSError(f"cannot stage {os.path.basename(source)}: {error}") from error


def _decode_console(data: bytes) -> str:
    """mklink 的错误信息是控制台代码页（中文系统 = GBK），按 OEM/MBCS 解码。"""
    if not data:
        return ""
    for encoding in ("oem", "mbcs", "utf-8"):
        try:
            return data.decode(encoding).strip()
        except (UnicodeDecodeError, LookupError):
            continue
    return data.decode("utf-8", "replace").strip()


def _is_reparse(path: str) -> bool:
    """是不是 junction / 符号链接这类重解析点（不跟随目标）。"""
    try:
        info = os.lstat(path)
    except OSError:
        return False
    return bool(getattr(info, "st_file_attributes", 0) & _REPARSE_ATTR)


def _points_to(link: str, target: str) -> bool:
    """link 是否真的指向 target（断链、指错、指到搬家前的旧路径都算 False）。"""
    try:
        if not os.path.isdir(link):
            return False
        return os.path.normcase(os.path.realpath(link)) == os.path.normcase(os.path.realpath(target))
    except OSError:
        return False


def _serves(link: str, target: str) -> bool:
    """这个条目是否已经代表 target：链接指对了，或复制模式的副本仍认这个源。"""
    if not os.path.lexists(link):
        return False
    if _is_reparse(link) or os.path.islink(link):
        return _points_to(link, target)
    if not os.path.isdir(link):
        return False
    try:
        with open(os.path.join(link, _COPY_MARK), "r", encoding="utf-8") as handle:
            return os.path.normcase(handle.read().strip()) == os.path.normcase(target)
    except OSError:
        return False


def _drop_entry(path: str) -> bool:
    """摘掉一个目录条目；对 junction 只删链接，绝不顺着链接删目标。"""
    try:
        os.rmdir(path)
        return True
    except OSError:
        pass
    if _is_reparse(path):
        return False
    try:
        shutil.rmtree(path)
        return True
    except OSError:
        return False


def _junction(link: str, target: str, force: bool = False, ignore=None) -> str:
    """把 link 指向 target：junction → 符号链接 → 直接复制，逐级降级。

    整包改名/搬家后 junction 会变成断链（指向旧路径）。断链的 isdir 是 False，
    若据此以为「没有旧链接」直接 mklink，会撞 WinError 183（文件已存在），
    复制兜底也会因同名目录存在而失败。所以存在性用 lexists，摘链接先 rmdir。
    """
    if os.path.lexists(link):
        if not force and _serves(link, target):
            return "exists"
        if not _drop_entry(link):
            return "busy"
    os.makedirs(os.path.dirname(link), exist_ok=True)
    errors = []
    for mode, flag in (("junction", "/J"), ("symlink", "/D")):
        result = subprocess.run(
            ["cmd", "/c", "mklink", flag, link, target],
            capture_output=True, creationflags=0x08000000)
        if result.returncode == 0 and os.path.isdir(link):
            return mode
        errors.append(f"mklink {flag}: {_decode_console(result.stderr or result.stdout)}")
        if os.path.lexists(link):
            _drop_entry(link)
    try:
        shutil.copytree(target, link, dirs_exist_ok=True, ignore=ignore)
        try:
            with open(os.path.join(link, _COPY_MARK), "w", encoding="utf-8") as handle:
                handle.write(target)
        except OSError:
            pass
        return "copy"
    except OSError as error:
        errors.append(f"copytree: {error}")
    raise OSError("; ".join(errors) or "unknown error")


LOADER_TEMPLATE = '''"""Shadow runtime entry point (generated)."""

import os
import runpy
import sys

APP_DIR = {app_dir!r}


def main():
    os.makedirs(APP_DIR, exist_ok=True)
    sys.path.insert(0, APP_DIR)
    if os.path.normcase(os.getcwd()) != os.path.normcase(APP_DIR):
        try:
            os.chdir(APP_DIR)
        except OSError:
            pass
    # 入口是 stealthfw 自己的 stealth_main.py，不是应用的 main.py：
    # ok 框架保持原样，隐蔽化完全由本包提供。
    target = os.path.join(APP_DIR, "stealth_main.py")
    sys.argv[0] = target
    runpy.run_path(target, run_name="__main__")


if __name__ == "__main__":
    main()
'''


def build(app_dir: str | None = None, force: bool = False) -> dict:
    """Create or refresh the shadow runtime.  Returns the layout dict."""
    layout = paths(app_dir)
    runtime = layout["runtime_dir"]
    if not os.path.isdir(runtime):
        raise OSError(f"runtime directory not found: {runtime}")
    os.makedirs(layout["root"], exist_ok=True)
    try:
        with open(os.path.join(layout["root"], _OWNER_FILE), "w", encoding="utf-8") as handle:
            handle.write(SHADOW_OWNER + "\n")
    except OSError as error:
        logger.debug("cannot write shadow owner: %s", error)

    report = {}
    # pythonw.exe keeps the app console-less, exactly like the shipped launcher.
    console_free = os.path.join(runtime, "pythonw.exe")
    console = os.path.join(runtime, "python.exe")
    source_exe = console_free if os.path.isfile(console_free) else console
    if not os.path.isfile(source_exe):
        raise OSError("no python executable in the runtime directory")
    report["exe"] = _link_or_copy(source_exe, layout["exe"], force)
    for name in _RUNTIME_FILES:
        source = os.path.join(runtime, name)
        if os.path.isfile(source):
            report[name] = _link_or_copy(source, os.path.join(layout["root"], name), force)
    report["Lib"] = _junction(layout["lib_link"], os.path.join(runtime, "Lib"), force)
    # Extension modules (_ctypes, _socket, ...) live in DLLs, and Python only
    # puts "<prefix>\\DLLs" on sys.path when it exists - so it has to exist in the
    # shadow too.  Scripts/tcl are linked for the same reason: a console script
    # or tkinter import must keep working.
    for extra in ("DLLs", "Scripts", "tcl"):
        source_dir = os.path.join(runtime, extra)
        if os.path.isdir(source_dir):
            report[extra] = _junction(os.path.join(layout["root"], extra), source_dir, force)
    report["app"] = _junction(layout["app_link"], layout["app_dir"], force,
                              ignore=shutil.ignore_patterns(*_COPY_SKIP))

    with open(layout["loader"], "w", encoding="utf-8") as handle:
        handle.write(LOADER_TEMPLATE.format(app_dir=layout["app_dir"]))
    report["loader"] = "written"
    report["app_json"] = _stage_app_json(layout)
    _write_state(layout)
    return report


def _stage_app_json(layout: dict) -> str:
    """Keep an innocuous stand-in for the launcher preferences in the shadow.

    ``PYAPPIFY_APP_JSON_PATH`` is rewritten in the PEB (not in ``os.environ``) by
    :mod:`stealthfw.identity`, so a scanner following the value finds a valid
    file that names nothing.
    """
    source = os.path.join(os.path.dirname(layout["app_dir"]), "app.json")
    if not os.path.isfile(source):
        return "missing"
    target = os.path.join(layout["root"], "app.json")
    try:
        import json
        with open(source, "r", encoding="utf-8") as handle:
            document = json.load(handle)
        # Strip the product identity, keep the fields the app actually reads.
        safe = {
            "name": naming.get("exe_name", "runtime").rsplit(".", 1)[0],
            "current_version": document.get("current_version"),
            "app_starting_version": document.get("app_starting_version"),
            "current_profile": document.get("current_profile"),
            "update_method": document.get("update_method", "MANUAL_UPDATE"),
            "auto_start": bool(document.get("auto_start", False)),
            "installed": True,
            "running": False,
            "profiles": [],
            "available_versions": [],
            "update_note": [],
        }
        with open(target, "w", encoding="utf-8") as handle:
            json.dump(safe, handle, indent=2)
        return "staged"
    except (OSError, ValueError) as error:
        return f"failed: {error}"


def _launcher_env(layout: dict) -> str:
    """把启动器需要的变量写进生成的启动脚本。

    原生启动方式（``启动 coco-ww.bat``）用的是 ``pythonw.exe -X utf8``，所以这里
    用 ``PYTHONUTF8=1`` 把同样的 UTF-8 模式带给影子运行时：coco-ww 读写日志、
    配置和模板路径都按 UTF-8 处理，缺了这个开关会退回 ANSI（GBK）。

    ``PYAPPIFY_*`` 只在安装目录里真的有 ``app.json``（PyAppify 打包的 ok-ww）时
    才写：coco-ww 用的是自己的在线更新后端，没有 app.json，硬塞一个版本号会让
    关于页显示错误的版本。
    """
    lines = ['set "PYTHONUTF8=1"\r\n']
    # 无论有没有 app.json，都关掉启动器的静默升级：本项目是手动维护的 fork，
    # 上游更新会冲掉隐蔽层。coco-ww 扁平结构没有 app.json，早期版本在这里
    # 直接 return，导致 PYAPPIFY_UPGRADEABLE 没写进启动器（自检显示 unset）。
    lines.append('set "PYAPPIFY_UPGRADEABLE=0"\r\n')
    app_json = os.path.join(os.path.dirname(layout["app_dir"]), "app.json")
    if not os.path.isfile(app_json):
        return "".join(lines)
    version, profile = "", ""
    try:
        import json
        with open(app_json, "r", encoding="utf-8") as handle:
            document = json.load(handle)
        version = document.get("current_version") or ""
        profile = document.get("current_profile") or ""
    except (OSError, ValueError):
        pass
    if version:
        lines.append(f'set "PYAPPIFY_APP_VERSION={version}"\r\n')
        lines.append(f'set "PYAPPIFY_APP_STARTING_VERSION={version}"\r\n')
    if profile:
        lines.append(f'set "PYAPPIFY_APP_PROFILE={profile}"\r\n')
    lines.append(f'set "PYAPPIFY_APP_JSON_PATH={app_json}"\r\n')
    return "".join(lines)


def _write_state(layout: dict) -> None:
    """生成诊断用状态文件 + 可直接双击的启动器。

    ``stealth_shadow.txt``：三行明文（宿主 exe / 加载器 / 应用目录），供工具与自检读取。
    ``stealth_launch.cmd``：``run.ps1`` 和自己双击都用它启动——批处理里不出现安装路径。
    """
    try:
        with open(layout["state"], "w", encoding="utf-8", newline="\n") as handle:
            handle.write(layout["exe"] + "\n")
            handle.write(layout["loader"] + "\n")
            handle.write(layout["app_link"] + "\n")
    except OSError as error:
        logger.debug("cannot write %s: %s", layout["state"], error)

    launcher = os.path.join(layout["app_dir"], _LAUNCH_FILE)
    script = (
        "@echo off\r\n"
        "chcp 65001 >nul\r\n"
        'set "PYTHONHOME="\r\n'
        'set "PYTHONPATH="\r\n'
        'set "PYTHONSTARTUP="\r\n'
        'set "PYTHONUSERBASE="\r\n'
        'set "PYTHONEXECUTABLE="\r\n'
        'set "VIRTUAL_ENV="\r\n'
        'set "CONDA_PREFIX="\r\n'
        'set "CONDA_DEFAULT_ENV="\r\n'
        'set "PYTHONIOENCODING=utf-8"\r\n'
        'set "PYTHONUNBUFFERED=1"\r\n'
        'set "PYTHONNOUSERSITE=1"\r\n'
        + _launcher_env(layout) +
        f'cd /d "{layout["app_link"]}"\r\n'
        f'start "" "{layout["exe"]}" "{layout["loader"]}" %*\r\n'
    )
    try:
        with open(launcher, "w", encoding="utf-8", newline="") as handle:
            handle.write(script)
    except OSError as error:
        logger.debug("cannot write %s: %s", launcher, error)


def is_ready(app_dir: str | None = None) -> bool:
    """影子是否可用，且确实指向当前这份安装。

    只检查 isdir 不够：整包改名/搬家后旧 junction 可能连着另一个存在的目录，
    那样启动器会一声不响拉起旧副本。这里连目标路径一起核对。
    """
    try:
        layout = paths(app_dir)
    except Exception:
        return False
    return (os.path.isfile(layout["exe"]) and os.path.isfile(layout["loader"])
            and _serves(layout["lib_link"], os.path.join(layout["runtime_dir"], "Lib"))
            and _serves(layout["app_link"], layout["app_dir"])
            and os.path.isdir(os.path.join(layout["root"], "DLLs")))


_ORPHAN_MARKERS = ("startup.py", "app.json", "python312.dll")
_LINK_DIRS = ("app", "Lib", "DLLs", "Scripts", "tcl")
_OWNER_FILE = "owner.txt"
SHADOW_OWNER = "coco-ww-GB"
# 只用于“加 owner.txt 之前”的老目录，是冻结值，**不要随主线升级改掉**：
# 新目录从 v2.0.2.9 起都带 owner.txt，以后升到 v3/v4 仍靠 owner 认领；
# 老 v2.0.2 目录还要靠这条。改成新版本号会让老目录重新变成“无主”。
LEGACY_PREFIXES = ("v2.0.2.",)


def _looks_like_shadow(path: str) -> bool:
    """结构上像不像影子：宿主脚本 + 应用联接 + 运行时文件。"""
    return all(os.path.exists(os.path.join(path, name)) for name in _ORPHAN_MARKERS)


def _app_target(path: str) -> str | None:
    """影子 app 联接指向的安装路径；断链也能读出来，不是联接则返回 None。"""
    app = os.path.join(path, "app")
    if not os.path.lexists(app):
        return None
    if _is_reparse(app) or os.path.islink(app):
        return os.path.realpath(app)
    try:
        with open(os.path.join(app, _COPY_MARK), "r", encoding="utf-8") as handle:
            return handle.read().strip()
    except OSError:
        return None


def _legacy_version(path: str) -> str:
    """老影子 app.json 里记录的上一个版本，用来辨认项目（coco v2.x / OKWW v3.x）。"""
    try:
        with open(os.path.join(path, "app.json"), "r", encoding="utf-8-sig") as handle:
            return str(json.load(handle).get("current_version") or "")
    except (OSError, ValueError):
        return ""


def _owner(path: str) -> str:
    """影子建的时候写入的项目标识；老影子没有这个文件。"""
    try:
        with open(os.path.join(path, _OWNER_FILE), "r", encoding="utf-8") as handle:
            return handle.read().strip()
    except OSError:
        return ""


def _belongs_to_us(path: str, target: str | None, current_app: str | None) -> bool:
    """避免跨项目误删：优先看 owner；老影子按指向路径里的项目名判断。"""
    owner = _owner(path)
    if owner:
        return owner == SHADOW_OWNER
    if current_app and target:
        if os.path.normcase(os.path.realpath(target)) == os.path.normcase(os.path.realpath(current_app)):
            return True
    if SHADOW_OWNER.lower() in (target or "").lower():
        return True
    version = _legacy_version(path)
    return bool(version) and any(version.startswith(prefix) for prefix in LEGACY_PREFIXES)


def _remove_shadow(path: str) -> bool:
    """只删影子目录本身，不跟随 junction（_drop_entry 用 rmdir 删链接）。

    先删文件再摘联接：宿主 exe 还在运行时第一步就会失败并原样退出。
    """
    try:
        for entry in os.scandir(path):
            if entry.is_file(follow_symlinks=False):
                os.unlink(entry.path)
        for name in _LINK_DIRS:
            entry = os.path.join(path, name)
            if os.path.lexists(entry):
                _drop_entry(entry)
        for entry in os.scandir(path):
            if entry.is_dir(follow_symlinks=False):
                _drop_entry(entry.path)
        os.rmdir(path)
        return True
    except OSError as error:
        logger.debug("cannot remove shadow %s: %s", path, error)
        return False


def cleanup_orphans(current_root: str | None = None, current_app: str | None = None,
                    parents=None, dry_run: bool = False, force: bool = False) -> list[str]:
    """清理两类旧影子，且只动确定属于本项目的。

    1. 孤儿：app 联接指向的安装已不存在；
    2. 同名安装的旧替身：app 指向当前安装，但不是当前 seed 那个（覆盖安装后常见）。

    指向其他仍在安装的影子一律跳过；owner.txt 不是本项目的跳过，避免与 OKWW-GB 互删。
    """
    from stealthfw import naming

    keep = ""
    if current_root:
        keep = os.path.normcase(os.path.realpath(current_root))
    current = ""
    if current_app:
        current = os.path.normcase(os.path.realpath(current_app))
    removed: list[str] = []
    for parent in (parents or naming.shadow_parents()):
        if not os.path.isdir(parent):
            continue
        for entry in os.scandir(parent):
            if not entry.is_dir(follow_symlinks=False):
                continue
            path = entry.path
            if keep and os.path.normcase(os.path.realpath(path)) == keep:
                continue
            if not _looks_like_shadow(path):
                continue
            target = _app_target(path)
            owned = _belongs_to_us(path, target, current_app)
            if target is None:
                # 复制型/老格式影子读不出目标。能确认是本项目、又不是当前影子时也删：
                # 正在运行的会因 exe 被占用而失败退出；旧包下次启动会重建。
                if not owned:
                    continue
            else:
                orphan = not os.path.isdir(target)
                duplicate = bool(current) and \
                    os.path.normcase(os.path.realpath(target)) == current
                if not (orphan or duplicate):
                    continue
                if not force and not owned:
                    continue
            if dry_run:
                removed.append(path)
                continue
            if _remove_shadow(path):
                removed.append(path)
    return removed

def cleanup_others(current_root: str, dry_run: bool = False, parents=None) -> list[str]:
    """删除除当前影子外、属于本项目的所有影子（旧包还在也删）。

    只给手动命令用：旧包下次启动会按自己的 seed 重建；正在运行的影子会因文件被占用跳过。
    """
    from stealthfw import naming

    keep = os.path.normcase(os.path.realpath(current_root))
    removed: list[str] = []
    for parent in (parents or naming.shadow_parents()):
        if not os.path.isdir(parent):
            continue
        for entry in os.scandir(parent):
            if not entry.is_dir(follow_symlinks=False):
                continue
            path = entry.path
            if os.path.normcase(os.path.realpath(path)) == keep:
                continue
            if not _looks_like_shadow(path):
                continue
            if not _belongs_to_us(path, _app_target(path), None):
                continue
            if dry_run:
                removed.append(path)
                continue
            if _remove_shadow(path):
                removed.append(path)
    return removed


def launch(app_dir: str | None = None, extra_args: list[str] | None = None) -> list[str]:
    layout = paths(app_dir)
    return [layout["exe"], layout["loader"], *(extra_args or [])]


def state_lines(app_dir: str | None = None) -> list[str]:
    layout = paths(app_dir)
    return [layout["exe"], layout["loader"], layout["app_link"]]
