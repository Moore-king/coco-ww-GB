"""把源码与在线更新索引同步到镜像（CNB / AtomGit），供软件内自动更新使用。

用法
----

    python tools\\sync_mirrors.py                  # 推 master/tag/update-index + 构建并推 update-index
    python tools\\sync_mirrors.py --index-only     # 只构建并推 update-index 分支
    python tools\\sync_mirrors.py --git-only       # 只推源码分支
    python tools\\sync_mirrors.py --dry-run

在线更新器读 update-index 分支的 releases.json 与 manifests/<版本>.json（raw/jsDelivr/CNB）。
GitHub Release（zip + update-manifest.json 附件）由 publish_release.py 负责。

凭据读工作区根 ``.tokens/令牌填这里.txt``（不入库、不打印）。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import ssl
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import release_index  # noqa: E402  上游继承的索引构建逻辑

TOKEN_FILE = ROOT.parent / ".tokens" / "令牌填这里.txt"

REPO = "Moore-king/coco-ww-GB"
REPO_NAME = "coco-ww-GB"
CNB_REPO = "Moore-king/coco-ww-GB"
ATOMGIT_NS = "2501_92161420"
INDEX_BRANCH = "update-index"
MANIFEST_ASSET = "update-manifest.json"

ctx = ssl._create_unverified_context()


def read_tokens() -> dict[str, str]:
    if not TOKEN_FILE.is_file():
        raise SystemExit(f"找不到令牌文件：{TOKEN_FILE}")
    tokens: dict[str, str] = {}
    for line in TOKEN_FILE.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(CNB_TOKEN|CNB_USER|ATOMGIT_TOKEN|ATOMGIT_USER)=(\S+)", line.strip())
        if m:
            tokens[m.group(1)] = m.group(2)
    missing = [k for k in ("CNB_TOKEN", "ATOMGIT_TOKEN") if k not in tokens]
    if missing:
        raise SystemExit(f"令牌文件缺 {missing}")
    return tokens


def github_token() -> str:
    value = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if value:
        return value.strip()
    proc = subprocess.run(["git", "credential", "fill"],
                          input="protocol=https\nhost=github.com\n\n",
                          capture_output=True, text=True, cwd=str(ROOT),
                          env={**os.environ, "GCM_INTERACTIVE": "never", "GIT_TERMINAL_PROMPT": "0"})
    for line in (proc.stdout or "").splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("拿不到 GitHub 凭据（先 git push 一次或设 GITHUB_TOKEN）")


def api_json(url: str, token: str):
    req = urllib.request.Request(url, headers={"User-Agent": "coco-ww-mirror-sync",
                                               "Accept": "application/vnd.github+json",
                                               "Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=60, context=ctx) as resp:
        return json.loads(resp.read())


def git_push(url: str, what: list[str], label: str, cwd: Path | None = None) -> bool:
    proc = subprocess.run(["git", "-c", "http.sslVerify=false", "push", url, *what],
                          capture_output=True, text=True,
                          cwd=str(cwd or ROOT), env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    ok = proc.returncode == 0
    print(f"  [{'OK' if ok else 'FAIL'}] {label}")
    if not ok:
        print("    " + (proc.stderr or proc.stdout).strip()[-400:])
    return ok


def build_index_branch(token: str, branch_dir: Path) -> bool:
    """从 GitHub Release 拉清单附件（本地 dist 里已有当版的直接用），构建并推 update-index。"""
    releases = api_json(f"https://api.github.com/repos/{REPO}/releases?per_page=100", token)
    branch_dir.mkdir(parents=True, exist_ok=True)
    # sync_manifests 的下载器：当版清单已在 dist（刚生成），其余版本从 Release 附件 API 拉
    dist_manifest = ROOT / "dist" / MANIFEST_ASSET
    local_version = None
    if dist_manifest.is_file():
        local_version = json.loads(dist_manifest.read_text(encoding="utf-8")).get("version")
        # 打包刚生成的清单以 zip 实际内容为准，强制覆盖分支目录里的旧文件
        # （sync_manifests 见文件已存在会跳过，否则换过清单的版本永远推不上去）
        if local_version:
            seed = branch_dir / "manifests" / f"{local_version}.json"
            seed.parent.mkdir(parents=True, exist_ok=True)
            seed.write_bytes(dist_manifest.read_bytes())

    def download(tag: str, path: Path):
        if tag == local_version:
            path.write_bytes(dist_manifest.read_bytes())
            return
        rel = next(r for r in releases if r["tag_name"] == tag)
        asset = next(a for a in rel["assets"] if a["name"] == MANIFEST_ASSET)
        req = urllib.request.Request(asset["url"], headers={
            "User-Agent": "coco-ww-mirror-sync", "Authorization": f"Bearer {token}",
            "Accept": "application/octet-stream"})
        with urllib.request.urlopen(req, timeout=120, context=ctx) as resp:
            path.write_bytes(resp.read())

    added = release_index.sync_manifests(releases, branch_dir, download)
    print(f"  清单补齐: {added or '无新增'}")

    # 建/复用 update-index 的本地工作副本，提交 manifests 后拿提交号写 releases.json
    git_dir = branch_dir.parent / "update-index.git"
    if not git_dir.is_dir():
        subprocess.run(["git", "init", "-b", INDEX_BRANCH, str(git_dir)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(git_dir), "remote", "add", "origin",
                        f"https://github.com/{REPO}.git"], check=True, capture_output=True)
        fetch = subprocess.run(["git", "-C", str(git_dir), "fetch", "origin", INDEX_BRANCH],
                               capture_output=True, text=True)
        if fetch.returncode == 0:
            subprocess.run(["git", "-C", str(git_dir), "checkout", "-B", INDEX_BRANCH,
                            f"origin/{INDEX_BRANCH}"], check=True, capture_output=True)
    # 同步 manifests 文件到工作副本
    work = git_dir
    for src in sorted(branch_dir.glob("manifests/*.json")):
        dst = work / "manifests" / src.name
        dst.parent.mkdir(exist_ok=True)
        dst.write_bytes(src.read_bytes())
    subprocess.run(["git", "-C", str(work), "add", "manifests"], check=True, capture_output=True)
    staged = subprocess.run(["git", "-C", str(work), "diff", "--cached", "--name-only"],
                            capture_output=True, text=True).stdout.strip()
    if staged:
        subprocess.run(["git", "-C", str(work), "-c", "user.name=coco-ww-GB-release",
                        "-c", "user.email=release@coco-ww.invalid", "commit", "-m",
                        f"update manifest: {staged}"], check=True, capture_output=True)
    manifest_ref = subprocess.run(["git", "-C", str(work), "rev-parse", "HEAD"],
                                  capture_output=True, text=True).stdout.strip()
    index = release_index.build_index(releases, work, manifest_ref, REPO)
    release_index.write_index(index, work)
    subprocess.run(["git", "-C", str(work), "add", release_index.INDEX_FILE], check=True, capture_output=True)
    if subprocess.run(["git", "-C", str(work), "diff", "--cached", "--name-only"],
                      capture_output=True, text=True).stdout.strip():
        subprocess.run(["git", "-C", str(work), "-c", "user.name=coco-ww-GB-release",
                        "-c", "user.email=release@coco-ww.invalid", "commit", "-m",
                        "update index"], check=True, capture_output=True)
    versions = [r["version"] for r in index["releases"]]
    print(f"  releases.json: {len(versions)} 个版本 {versions[-4:]}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="同步 coco-ww-GB 源码与更新索引到镜像")
    parser.add_argument("--index-only", action="store_true")
    parser.add_argument("--git-only", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    tokens = read_tokens()
    gh = github_token()
    tag = subprocess.run(["git", "describe", "--tags", "--abbrev=0"], capture_output=True,
                         text=True, cwd=str(ROOT)).stdout.strip()
    branch_dir = ROOT / "dist" / "index-branch"
    git_url_cnb = f"https://cnb:{tokens['CNB_TOKEN']}@cnb.cool/{CNB_REPO}.git"
    git_url_ag = (f"https://{tokens['ATOMGIT_USER']}:{tokens['ATOMGIT_TOKEN']}"
                  f"@atomgit.com/{ATOMGIT_NS}/{REPO_NAME}.git")
    push_targets = [("CNB", git_url_cnb), ("AtomGit", git_url_ag)]

    print("计划：")
    if not args.index_only:
        print(f"  - push master 与 {tag} -> CNB / AtomGit")
    if not args.git_only:
        print(f"  - 构建 {INDEX_BRANCH} 分支（releases.json + manifests/）并推 GitHub/CNB/AtomGit")
    if args.dry_run:
        print("--dry-run：没有执行")
        return 0

    rc = 0
    if not args.index_only:
        print("\n== 推送源码 ==")
        for label, url in push_targets:
            # tag 允许强推：开发期 tag 随发版前移，镜像只是本仓库的影子
            if not git_push(url, ["master", f"+refs/tags/{tag}"], label):
                rc = 1
    if not args.git_only:
        print(f"\n== 构建 {INDEX_BRANCH} ==")
        build_index_branch(gh, branch_dir)
        print("== 推送 update-index ==")
        work = branch_dir.parent / "update-index.git"
        for label, url in push_targets:
            if not git_push(url, [f"+HEAD:refs/heads/{INDEX_BRANCH}"], f"{label} update-index", cwd=work):
                rc = 1
        if not git_push(f"https://{gh}@github.com/{REPO}.git",
                        [f"+HEAD:refs/heads/{INDEX_BRANCH}"], "GitHub update-index", cwd=work):
            rc = 1
    print("\n完成" if rc == 0 else "\n有失败项")
    return rc


if __name__ == "__main__":
    sys.exit(main())
