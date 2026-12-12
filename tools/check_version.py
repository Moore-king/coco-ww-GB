"""版本号一致性检查（CI 与本地都能跑）。

    python tools/check_version.py

检查四件事，任何一条不过就 exit 1：

1. ``config.py`` 的 ``version`` 写法符合 ``tools/version_rule.py``：
   ``v<上游三段>.<两位修订位>``，修订位必须是两位（``.14`` 合法，``.9`` 不合法）；
2. ``CHANGELOG.md`` 顶部“当前版本”与代码里的版本一致，且存在同名小节；
3. ``docs/release-notes/<版本>.md`` 存在（``check_release_ready.py`` 也要求它）；
4. ``README.md`` / ``docs/DEVLOG.md`` 里写的“当前集成版本”与代码一致（没写就跳过）。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import version_rule  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config.py"
CHANGELOG = ROOT / "CHANGELOG.md"
README = ROOT / "README.md"
DEVLOG = ROOT / "docs" / "DEVLOG.md"
RELEASE_NOTES = ROOT / "docs" / "release-notes"

problems: list[str] = []


def read_config_version() -> str:
    text = CONFIG.read_text(encoding="utf-8")
    match = re.search(r'^version\s*=\s*"([^"]+)"', text, re.M)
    if match is None:
        raise SystemExit(f"在 {CONFIG} 里找不到 version = \"...\"")
    return match.group(1)


def main() -> int:
    version = read_config_version()
    print(f"config.py : {version}")

    if not version_rule.is_valid(version):
        problems.append(f"config.py 的版本号格式不合法：{version!r}")
    elif not version_rule.is_two_digit_revision(version):
        problems.append(
            f"config.py 的修订位必须固定两位：{version!r} 应写成 {version_rule.normalize(version)}")

    changelog = CHANGELOG.read_text(encoding="utf-8")
    current = re.search(r"当前版本：\*\*(\S+?)\*\*", changelog)
    if current is None:
        problems.append("CHANGELOG.md 顶部找不到「当前版本：**vX**」")
    elif current.group(1) != version:
        problems.append(f"CHANGELOG.md 的当前版本 {current.group(1)} 与 config.py 的 {version} 不一致")
    if f"## {version} " not in changelog and f"## {version}\n" not in changelog:
        problems.append(f"CHANGELOG.md 里没有 {version} 的小节")

    note = RELEASE_NOTES / f"{version}.md"
    if not note.is_file():
        problems.append(f"缺少发行说明 {note.relative_to(ROOT)}（check_release_ready.py 也会要求）")

    for path, pattern, label in (
        (README, r"当前集成版本[：:]\s*\*\*(\S+?)\*\*", "README.md"),
        (DEVLOG, r"当前集成版本[：:]\s*\*\*(\S+?)\*\*", "docs/DEVLOG.md"),
    ):
        if not path.is_file():
            continue
        mentioned = re.search(pattern, path.read_text(encoding="utf-8"))
        if mentioned is not None and mentioned.group(1) != version:
            problems.append(f"{label} 的当前集成版本 {mentioned.group(1)} 与 config.py 的 {version} 不一致")

    if problems:
        print("\n版本号检查未通过：")
        for item in problems:
            print(f"  - {item}")
        return 1
    print("\n版本号检查通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
