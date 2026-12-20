"""加密候选包构建：coco-ww-GB 全部自有业务 .py 加密容器（候选形态，不发布）。

形态（与 OKWW-GB tools/build_encrypted_candidate.py 同族，v2.0.4.00 起）：
- 加密 3 棵自有代码树：ok/、src/、stealthfw/ 的全部 .py code objects 经
  AES-GCM 打进**单容器** cocoww.enc（OKENC2 格式）；
- 磁盘明文只剩：每棵树 1 行的 stub __init__.py（无秘密）+ _enc_boot.pyc
  （编译后源码删除，密钥派生碎片化，防 strings 静态提取）；
- 保持明文：config.py（pyappify 运行时文本解析版本号）、main.py / stealth_main.py /
  seed_rotator.py（脚本入口胶水）、pyappify/（更新器自恢复路径不依赖容器）；
  ok_import 不存在（coco 无插件区）；
- update-manifest.json 按加密后 zip 实际内容重建（写 dist/update-manifest.candidate.json，
  不覆盖明文版的 dist/update-manifest.json——那属于最近一次明文构建）。

与 OKWW 版的差异：安装根=zip 顶层（无 ok-ww/data 嵌套）；无 stealth/files 种子
与 restore 目录；无 root_files 机制；清单是 coco 自研逐文件更新器格式。

用法（**必须用包内 python/ 运行时**，marshal/pyc 跨版本不兼容）：
    python/python.exe tools\\build_encrypted_candidate.py
产出：dist/coco-ww-GB_v<版本>_encrypted_candidate.zip（**候选包，不发布**）
"""
import argparse
import hashlib
import json
import marshal
import os
import py_compile
import re
import shutil
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ZIP_TOP = "coco-ww-GB"
ENCRYPT_TREES = ("ok", "src", "stealthfw")
CONTAINER_NAME = "cocoww.enc"
# 模型文件（进容器 blob，运行时 _enc_boot.get_model_blob 解密为 bytes；
# python/Lib 里 onnxocr 的第三方 OCR 模型不碰）
MODEL_DIR = "assets/echo_model"
MODEL_SUFFIX = ".onnx"
MAGIC = b"OKENC2\n\0"
# 密钥派生：碎片逆序重组 + 盐（防 strings 直接提取，不防逆向；各项目盐不同）。
_FRAGS = (b"oken-c2|", b"coco|", b"cand|", b"12-20|", b"v2.0.4")
_SALT = b"OKENC2/coco-ww-GB/2026-12-20/v2.0.4.00"

STUB_SOURCE = "import _enc_boot\n_enc_boot.exec_package(__name__)\n"

# _enc_boot 以 pyc 进包；源码仅存在于本模板。顶层导入（find_spec 内禁止 import，
# 会自我递归——.07 教训）；cryptography 惰性导入放在 _decrypt_blob（boot 时调用）。
ENC_BOOT_SOURCE = '''"""加密容器引导模块（以 _enc_boot.pyc 进包，源码不落盘）。"""
import hashlib
import importlib.util
import json
import marshal
import os
import struct
import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
_container = _here / @@CONTAINER@@
_frags = @@FRAGS@@
_salt = @@SALT@@
_trees = @@TREES@@
_state = None


def _key():
    return hashlib.sha256(_salt + b"".join(f[::-1] for f in _frags)).digest()


def _decrypt_blob(data):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    nonce, body = data[:12], data[12:]
    return AESGCM(_key()).decrypt(nonce, body, None)


class _EncFinder:
    def __init__(self, entries, payload):
        self._entries = entries
        self._payload = payload

    def find_spec(self, fullname, path=None, target=None):
        if fullname in sys.modules:
            return None
        entry = self._entries.get(fullname)
        if entry is None:
            return None
        return importlib.util.spec_from_loader(fullname, _EncLoader(self, entry))


class _EncLoader:
    def __init__(self, finder, entry):
        self._finder = finder
        self._entry = entry

    def is_package(self, fullname):
        # spec_from_loader 依赖它设置 submodule_search_locations/parent——
        # 缺它时包的 __package__ 算成父包, 相对导入(from . import x)解析错位
        entry = self._finder._entries.get(fullname)
        return bool(entry and entry.get("is_pkg"))

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        e = self._entry
        blob = self._finder._payload[e["off"]:e["off"] + e["len"]]
        code = marshal.loads(blob)
        module.__file__ = "<cocoww.enc:%s>" % e["src"]
        module.__spec__.origin = module.__file__
        if e.get("is_pkg"):
            rel_dir = e["src"].rsplit("/", 1)[0] if "/" in e["src"] else e["src"]
            module.__path__ = [str(_here / rel_dir.replace("__init__.py", "").rstrip("/"))]
        exec(code, module.__dict__)


def _ensure():
    global _state
    if _state is not None:
        return _state
    raw = _container.read_bytes()
    assert raw[:8] == @@MAGIC@@, "cocoww.enc 容器头不对"
    (header_len,) = struct.unpack("<I", raw[8:12])
    header = json.loads(_decrypt_blob(raw[12:12 + header_len]))
    # marshal 数据跨 Python 版本不兼容：容器必须由与运行时同版本的 Python 构建
    want = "%d.%d" % sys.version_info[:2]
    if header.get("python") != want:
        raise SystemExit("cocoww.enc 由 Python %s 构建，当前运行时是 %s——marshal 不兼容"
                         % (header.get("python"), want))
    payload = _decrypt_blob(raw[12 + header_len:])
    state = {"entries": header["entries"], "payload": payload,
             "blobs": header.get("blobs") or {}}
    sys.meta_path.insert(0, _EncFinder(header["entries"], payload))
    _state = state
    return state


def get_model_blob(path):
    """模型解密：path 按相对后缀匹配容器 blob，返回明文 bytes（ORT
    InferenceSession / openvino read_model 均支持内存加载）。未加密形态
    （源码/明文包）没有本模块或容器里无 blob → 抛异常，调用方回退原路径。"""
    st = _ensure()
    blobs = st["blobs"]
    if not blobs:
        raise FileNotFoundError("容器内没有模型 blob")
    key = str(path).replace(os.sep, "/")
    for rel, meta in blobs.items():
        if key.endswith(rel):
            return st["payload"][meta["off"]:meta["off"] + meta["len"]]
    raise FileNotFoundError(path)


def exec_package(name):
    """stub __init__ 调用：装 finder + 把真实包 __init__ 的 code 执行到 stub 模块上。"""
    state = _ensure()
    entry = state["entries"].get(name)
    if entry is None:
        raise ImportError("加密容器里没有 %s 的 __init__" % name)
    mod = sys.modules.get(name)
    if mod is None:
        import types
        mod = types.ModuleType(name)
        sys.modules[name] = mod
    e = state["entries"][name]
    blob = state["payload"][e["off"]:e["off"] + e["len"]]
    code = marshal.loads(blob)
    mod.__file__ = "<cocoww.enc:%s>" % e["src"]
    if e.get("is_pkg"):
        rel_dir = e["src"].rsplit("/", 1)[0] if "/" in e["src"] else e["src"]
        mod.__path__ = [str(_here / rel_dir.replace("__init__.py", "").rstrip("/"))]
    exec(code, mod.__dict__)
'''


def rebuild_manifest(pkg_root: Path):
    """从加密后的 zip 实际内容重建 coco 更新清单（口径同 build_share_zip）。"""
    files = {}
    skip_prefixes = ("python/", ".git/", "cache/", "logs/", "configs/",
                     ".update/", "update-manifest.json")
    for full in sorted(pkg_root.rglob("*")):
        if not full.is_file():
            continue
        rel = full.relative_to(pkg_root).as_posix()
        if rel == "stealth.json" or rel.startswith(skip_prefixes):
            continue
        data = full.read_bytes()
        files[rel] = {"sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                            cwd=str(ROOT)).stdout.strip()
    ver = re.search(r'^version\s*=\s*"([^"]+)"', (pkg_root / "config.py").read_text(encoding="utf-8"),
                    re.MULTILINE)
    return {"format": 1, "version": ver.group(1) if ver else "?", "commit": commit,
            "files": dict(sorted(files.items()))}, len(files)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=None)
    args = ap.parse_args()
    src = Path(args.src) if args.src else max(
        ROOT.glob("dist/coco-ww-GB_v*_share.zip"), key=lambda p: p.stat().st_mtime)
    out = src.with_name(src.stem.replace("_share", "_encrypted_candidate") + ".zip")
    work = ROOT / "dist" / "_enc_cand_tmp"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)

    print("1. 解压", src.name)
    with zipfile.ZipFile(src) as zf:
        zf.extractall(work)   # 绝对路径，cwd 无关（§14.1）
    pkg_root = work / ZIP_TOP

    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    aes_key = hashlib.sha256(_SALT + b"".join(f[::-1] for f in _FRAGS)).digest()

    print("2. 编译 3 棵自有树的全部模块")
    compiled = []
    for tree in ENCRYPT_TREES:
        tdir = pkg_root / tree
        if not tdir.is_dir():
            raise SystemExit(f"加密树不存在: {tdir}")
        rel_set = set()
        for py in sorted(tdir.rglob("*.py")):
            rel = py.relative_to(tdir).as_posix()
            name = tree if rel == "__init__.py" else f"{tree}.{rel[:-3].replace('/', '.')}"
            if name.endswith(".__init__"):
                name = name[:-9]
            code = compile(py.read_text(encoding="utf-8"), f"<cocoww.enc:{tree}/{rel}>", "exec")
            compiled.append((name, f"{tree}/{rel}", rel.endswith("__init__.py"), code))
            rel_set.add(rel)
        synthetic = 0
        seen = {r.rsplit("/", 1)[0] for r in rel_set if "/" in r}
        for d in sorted(seen):
            if f"{d}/__init__.py" not in rel_set:
                name = f"{tree}.{d.replace('/', '.')}"
                code = compile("", f"<cocoww.enc:{tree}/{d}/__init__.py(合成命名空间包)>", "exec")
                compiled.append((name, f"{tree}/{d}/__init__.py", True, code))
                synthetic += 1
        if "__init__.py" not in rel_set:
            code = compile("", f"<cocoww.enc:{tree}/__init__.py(合成树根包)>", "exec")
            compiled.append((tree, f"{tree}/__init__.py", True, code))
            synthetic += 1
        print(f"   {tree}: {sum(1 for c in compiled if c[1].startswith(tree + '/'))} 模块（含 {synthetic} 合成）")

    entries, code_blobs, offset = {}, [], 0
    for name, rel, is_pkg, code in compiled:
        blob = marshal.dumps(code)
        entries[name] = {"off": offset, "len": len(blob), "src": rel, "is_pkg": is_pkg}
        code_blobs.append(blob)
        offset += len(blob)

    print("2b. 模型进容器 blob")
    model_blobs, model_extra = {}, b""
    model_root = pkg_root / MODEL_DIR
    if model_root.is_dir():
        for f in sorted(model_root.rglob("*" + MODEL_SUFFIX)):
            rel = f.relative_to(pkg_root).as_posix()
            data = f.read_bytes()
            model_blobs[rel] = {"off": offset, "len": len(data)}
            model_extra += data
            offset += len(data)
            f.unlink()
            print(f"   模型进容器: {rel} ({len(data)/1024/1024:.1f} MB)")
    payload = b"".join(code_blobs) + model_extra

    print("3. AES-GCM 加密打容器")
    nonce = os.urandom(12)
    enc_payload = nonce + AESGCM(aes_key).encrypt(nonce, payload, None)
    header = json.dumps({"entries": entries,
                         "python": "%d.%d" % sys.version_info[:2],
                         "trees": list(ENCRYPT_TREES),
                         "blobs": model_blobs}, ensure_ascii=False).encode("utf-8")
    nonce2 = os.urandom(12)
    enc_header = nonce2 + AESGCM(aes_key).encrypt(nonce2, header, None)
    container = MAGIC + struct.pack("<I", len(enc_header)) + enc_header + enc_payload
    (pkg_root / CONTAINER_NAME).write_bytes(container)
    print(f"   {CONTAINER_NAME}: {len(container)/1024/1024:.1f} MB，{len(entries)} 模块")

    print("4. 写 stub / _enc_boot.pyc，删树内源码")
    for tree in ENCRYPT_TREES:
        (pkg_root / tree / "__init__.py").write_text(STUB_SOURCE, encoding="utf-8")
        for py in list((pkg_root / tree).rglob("*.py")):
            if py.name != "__init__.py" or py.parent != (pkg_root / tree):
                py.unlink()
        for cache in list((pkg_root / tree).rglob("__pycache__")):
            shutil.rmtree(cache)
    boot_py = pkg_root / "_enc_boot.py"
    boot_source = (ENC_BOOT_SOURCE
                   .replace("@@CONTAINER@@", repr(CONTAINER_NAME))
                   .replace("@@FRAGS@@", repr(_FRAGS))
                   .replace("@@SALT@@", repr(_SALT))
                   .replace("@@TREES@@", repr(list(ENCRYPT_TREES)))
                   .replace("@@MAGIC@@", repr(MAGIC)))
    boot_py.write_text(boot_source, encoding="utf-8")
    py_compile.compile(str(boot_py), cfile=str(pkg_root / "_enc_boot.pyc"), doraise=True)
    boot_py.unlink()
    left = [p.relative_to(pkg_root).as_posix() for p in pkg_root.rglob("*.py")]
    print(f"   包根剩余明文 .py: {len(left)} 个")

    print("5. 重建 update-manifest.json（按加密后实际内容）")
    manifest, n_files = rebuild_manifest(pkg_root)
    cand_manifest = out.parent / "update-manifest.candidate.json"
    cand_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"   {n_files} 条 -> {cand_manifest.name}（明文版 dist/update-manifest.json 未动）")

    print("6. 打候选包", out.name)
    if out.exists():
        out.unlink()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for d in ("logs", "screenshots", "cache"):
            if (pkg_root / d).is_dir():
                zf.write(pkg_root / d, ZIP_TOP + "/" + d + "/")
        for f in sorted(pkg_root.rglob("*")):
            if f.is_file():
                zf.write(f, f.relative_to(work))
    shutil.rmtree(work)
    h = hashlib.sha256(out.read_bytes()).hexdigest()
    out.with_suffix(out.suffix + ".sha256").write_text(f"{h}  {out.name}", encoding="utf-8")
    print(f"完成: {out.name} ({out.stat().st_size/1024/1024:.0f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
