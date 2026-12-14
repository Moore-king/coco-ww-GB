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
            handle.write(SHADOW_OWNER_HEX + "\n")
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
    # 宿主 exe 中性化（v2.0.2.21，移植自 OKWW-GB v3.8.30.22，用户拍板）：拷贝替换
    # 硬链接 + 版本资源换成系统 conhost 身份，任务管理器不再显示 "Python"。要放在
    # exe 暂存之后：repair --force 重建时会重新链接回 pythonw，这里每次都补回中性
    # 化拷贝。
    try:
        from stealthfw.verres import neutralize_host
        report["exe_neutral"] = neutralize_host(layout["exe"], source_exe)
    except Exception as error:
        report["exe_neutral"] = f"failed({type(error).__name__}: {error})"
        logger.debug("exe neutralize failed", exc_info=True)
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


# 影子识别的结构特征。**绝不能依赖具体文件名**：
#   · 加载器名按 seed 随机六选一（boot/entry/session/launch/startup/host.py）；
#   · app.json 只有 _stage_app_json 找到源文件时才写。本项目 app_dir 就是仓库根，
#     dirname(app_dir)/app.json 永远不存在 —— 所以本项目的影子**从来没有** app.json。
# v2.0.2.12 之前这里写死 ("startup.py", "app.json", "python312.dll") 三者全在才算影子，
# 于是本项目的 cleanup_* 从第一版起就一个影子都认不出来，"自动清理没效果"就是从这来的。
# 现在改成与 seed 无关的结构判断：解释器核心 + app 入口 + 任一标识/加载器文件。
_RUNTIME_MARKER = "python312.dll"
_IDENTITY_MARKERS = ("owner.txt", "app.json")
_LINK_DIRS = ("app", "Lib", "DLLs", "Scripts", "tcl")
_OWNER_FILE = "owner.txt"
SHADOW_OWNER = "coco-ww-GB"
# owner.txt 明文改成 hex 编码（v2.0.2.22，移植自 OKWW-GB v3.8.30.23）：翻目录的人
# 不再一眼读出归属项目。必须是**项目级确定性值**（不是 per-install 随机）——它是
# repair 防跨项目互删的锚点：同项目新旧影子都认得，OKWW 的影子是另一个 hex、
# 互不误删。_owner() 同时接受旧明文（历史影子）与新 hex 两种格式。
SHADOW_OWNER_HEX = SHADOW_OWNER.encode("utf-8").hex()
# 只用于“加 owner.txt 之前”的老目录，是冻结值，**不要随主线升级改掉**：
# 新目录从 v2.0.2.9 起都带 owner.txt，以后升到 v3/v4 仍靠 owner 认领；
# 老 v2.0.2 目录还要靠这条。改成新版本号会让老目录重新变成“无主”。
LEGACY_PREFIXES = ("v2.0.2.",)
# 老影子（没有 owner.txt）只能靠它指向的安装路径认领。两个项目的提示词**故意不重叠**：
# "coco-ww" / "cocoww" 都不是 "OKWW-GB" / "ok-ww" / "mcww" 的子串，反过来也不会命中。
LEGACY_PATH_HINTS = ("coco-ww", "cocoww", "coco_ww")


def _looks_like_shadow(path: str) -> bool:
    """结构上像不像影子：解释器核心 + app 入口 + 至少一个标识/加载器文件。

    %LOCALAPPDATA% 下的 Programs 等目录里常有别的软件（aDrive、Electron 应用…），
    它们不会有 python312.dll + app 这种组合，所以不会误判。
    """
    if not os.path.isfile(os.path.join(path, _RUNTIME_MARKER)):
        return False
    if not os.path.lexists(os.path.join(path, "app")):
        return False
    if any(os.path.exists(os.path.join(path, name)) for name in _IDENTITY_MARKERS):
        return True
    # 没有 owner.txt / app.json 的老影子：只要顶层有加载器 .py 就算。
    try:
        return any(entry.name.lower().endswith(".py") and entry.is_file(follow_symlinks=False)
                   for entry in os.scandir(path))
    except OSError:
        return False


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
    """老影子记录的版本：先看影子自带的 app.json，再看它指向的那份安装。

    本项目的影子永远没有 app.json（_stage_app_json 找不到源文件），只看影子自己的话
    老影子一个都认不出来，所以要去它指向的安装里找。
    """
    candidates = [os.path.join(path, "app.json")]
    target = _app_target(path)
    if target:
        candidates.append(os.path.join(target, "app.json"))
        candidates.append(os.path.join(os.path.dirname(target), "app.json"))
    for candidate in candidates:
        try:
            with open(candidate, "r", encoding="utf-8-sig") as handle:
                version = str(json.load(handle).get("current_version") or "")
        except (OSError, ValueError):
            continue
        if version:
            return version
    return ""


def _owner(path: str) -> str:
    """影子建的时候写入的项目标识；老影子没有这个文件。

    返回值归一化为明文（hex 格式解码），调用方继续拿它和 SHADOW_OWNER 比较。
    """
    try:
        with open(os.path.join(path, _OWNER_FILE), "r", encoding="utf-8") as handle:
            raw = handle.read().strip()
    except OSError:
        return ""
    if raw == SHADOW_OWNER_HEX:
        return SHADOW_OWNER
    return raw


# 两个项目共用同一套 stealthfw：加载器按 seed 从固定六选一池里取。
# 在 shadow_parents() 限定的那几个 LOCALAPPDATA 目录里，同时具备
# python312.dll + app 入口 + 宿主 exe + 池内加载器 .py 的目录，只可能是
# 本框架建的影子，无关软件不会碰巧长成这样。用它兜底认领"标识引入之前"的老影子。
_LOADER_POOL = {name.lower() for name in (
    "boot", "entry", "session", "launch", "startup", "host")}


def _has_shadow_signature(path: str) -> bool:
    """结构指纹确认：不依赖 owner / 版本 / 路径，专治标识引入前的老影子。"""
    if not os.path.isfile(os.path.join(path, _RUNTIME_MARKER)):
        return False
    if not os.path.lexists(os.path.join(path, "app")):
        return False
    try:
        names = [entry.name for entry in os.scandir(path)]
    except OSError:
        return False
    exe = any(name.lower().endswith(".exe") for name in names)
    loader = any(name.lower().endswith(".py") and name[:-3].lower() in _LOADER_POOL
                 for name in names)
    return exe and loader


def _belongs_to_us(path: str, target: str | None, current_app: str | None) -> bool:
    """避免跨项目误删：先看 owner，再看目标路径/版本线，最后看结构指纹。"""
    owner = _owner(path)
    if owner:
        return owner == SHADOW_OWNER
    if current_app and target:
        if os.path.normcase(os.path.realpath(target)) == os.path.normcase(os.path.realpath(current_app)):
            return True
    lowered = (target or "").lower()
    if SHADOW_OWNER.lower() in lowered:
        return True
    if any(hint in lowered for hint in LEGACY_PATH_HINTS):
        return True
    version = _legacy_version(path)
    if version:
        # 有明确版本号但对不上本项目版本线 → 是别的项目的影子，保留。
        return any(version.startswith(prefix) for prefix in LEGACY_PREFIXES)
    # v3.8.28.2 / v2.0.2.9 之前建的影子没有 owner.txt；coco 还从来没有 app.json。
    # 安装目录被改名时上面线索都会失效。最后一道保险只用于**指向已消失安装**的孤儿：
    # 没有活着的安装依赖它，删掉绝不会误伤另一项目正在用的影子；正在运行的另有
    # _is_in_use 兜底。覆盖安装（目标就是当前安装）已由上面的 current_app 分支认领。
    if target and not os.path.isdir(target):
        return _has_shadow_signature(path)
    return False


def _is_in_use(path: str) -> bool:
    """影子里有没有正在跑的进程 / 被别的进程打开的文件。

    探测方式：向宿主 exe 申请**独占的 DELETE 访问**。
    · 被映射成进程映像的 exe 拿不到 DELETE（ERROR_ACCESS_DENIED）；
    · 别的进程只要还握着句柄，独占请求就会失败。
    申请成功就立刻关句柄，**不修改、不删除任何东西**。

    必须先判断再删：否则 _remove_shadow 会把文件删到一半失败，留下半残目录，
    而正在跑的那个实例的工作目录已经没了。

    Python 的 open() 默认共享读写，测不出占用，所以这里直接走 kernel32。
    """
    if os.name != "nt":
        return False
    try:
        import ctypes
        from ctypes import wintypes
    except Exception:  # noqa: BLE001
        return False
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateFileW.restype = wintypes.HANDLE
    kernel32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                     wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD,
                                     wintypes.HANDLE]
    try:
        entries = list(os.scandir(path))
    except OSError:
        return False
    for entry in entries:
        if not entry.name.lower().endswith(".exe"):
            continue
        handle = kernel32.CreateFileW(
            entry.path,
            0x00010000,          # DELETE
            0,                   # 不共享：只要别人握着句柄就失败
            None,
            3,                   # OPEN_EXISTING
            0x02000000,          # FILE_FLAG_BACKUP_SEMANTICS
            None,
        )
        if handle == wintypes.HANDLE(-1).value or handle is None:
            return True
        kernel32.CloseHandle(handle)
    return False


def _remove_shadow(path: str) -> bool:
    """只删影子目录本身，不跟随 junction（_drop_entry 用 rmdir 删链接）。

    先删文件再摘联接：宿主 exe 还在运行时第一步就会失败并原样退出。
    """
    try:
        entries = list(os.scandir(path))
        for entry in entries:
            if entry.is_file(follow_symlinks=False):
                os.unlink(entry.path)
        # 链接目录必须走 _drop_entry（rmdir 优先）：rmtree 会顺着 junction 把目标删掉。
        for entry in entries:
            if os.path.lexists(entry.path) and (entry.is_dir(follow_symlinks=False)
                                                or _is_reparse(entry.path)):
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

    skipped: list[str] = []
    failed: list[str] = []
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
            if _is_in_use(path):
                skipped.append(path)
                continue
            if _remove_shadow(path):
                removed.append(path)
            else:
                failed.append(path)
    if failed:
        logger.warning("shadow cleanup could not remove: %s", failed)
    return removed


def cleanup_others(current_root: str, current_app: str | None = None,
                   dry_run: bool = False, parents=None,
                   skipped: list[str] | None = None,
                   failed: list[str] | None = None) -> list[str]:
    """删除除当前影子外、属于本项目的所有影子（旧包还在也删）。

    启动器每次启动都会跑它：换包（删旧目录解压新包 / 新包直接覆盖）之后双击启动器，
    旧影子一次清光，不需要手动命令。旧包下次启动会按自己的 seed 重建，不影响使用。

    ``current_app`` 传进来是为了让"指向当前安装、但不是当前 seed"的那份旧替身
    也能被认领（老影子没有 owner.txt 时只靠它才能判定归属）。

    正在运行的影子放进 ``skipped``、删不掉的放进 ``failed``，都不算删除成功。
    """
    from stealthfw import naming

    skipped = [] if skipped is None else skipped
    failed = [] if failed is None else failed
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
            if not _belongs_to_us(path, _app_target(path), current_app):
                continue
            if dry_run:
                removed.append(path)
                continue
            if _is_in_use(path):
                skipped.append(path)
                continue
            if _remove_shadow(path):
                removed.append(path)
            else:
                failed.append(path)
    if failed:
        logger.warning("shadow cleanup could not remove: %s", failed)
    return removed


def launch(app_dir: str | None = None, extra_args: list[str] | None = None) -> list[str]:
    layout = paths(app_dir)
    return [layout["exe"], layout["loader"], *(extra_args or [])]


def state_lines(app_dir: str | None = None) -> list[str]:
    layout = paths(app_dir)
    return [layout["exe"], layout["loader"], layout["app_link"]]
