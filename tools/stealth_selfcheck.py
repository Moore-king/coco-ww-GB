"""coco-ww-GB 隐蔽层自检（轻量版，自 OKWW-GB 同名工具移植，2026-12-17）。

**必须用仓库内置运行时跑**（层检查要 import psutil/PySide6 等内置运行时才有的
库，系统 python 会大面积假 FAIL）：

    python\\python.exe tools\\stealth_selfcheck.py

两组检查：
  A 配置    stealth.json 可解析、开关齐全、seed 就位（只显长度，不回显内容）；
  E 层状态  adapters.apply 真实执行，逐层断言无 failed + 确定性层精确状态
            （与 OKWW-GB v3.8.31.01 的 E 组同源思想）。

不含 OKWW-GB 版的 B/C/D 组（影子宿主/影子就绪依赖部署形态差异，coco 侧如需
可按 okwwgb 版补齐）。退出码：0 = 全过；1 = 有 FAIL。SKIP 不影响退出码。
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT
STEALTH_JSON = APP / "stealth.json"

PRODUCT_STRINGS = ("coco-ww", "cocoww", "wuthering", "wuwa", "鸣潮", "ok-ww")

sys.path.insert(0, str(APP))

RESULTS: list[tuple[str, bool, str]] = []


def check(group: str, ok: bool, detail: str = "") -> bool:
    mark = "PASS" if ok else "FAIL"
    print(f"  [{mark}] {group}{(' — ' + detail) if detail else ''}")
    RESULTS.append((group, bool(ok), detail))
    return ok


def skip(group: str, detail: str = "") -> None:
    print(f"  [SKIP] {group}{(' — ' + detail) if detail else ''}")
    RESULTS.append((group, True, f"skipped: {detail}"))


# ---------------------------------------------------------------- A 配置
def check_config() -> dict | None:
    print("[A] 配置静态检查")
    try:
        data = json.loads(STEALTH_JSON.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        check("config.parse", False, f"{e}")
        return None
    check("config.parse", True, str(STEALTH_JSON))
    seed = data.get("seed")
    check("config.seed",
          isinstance(seed, str) and bool(re.fullmatch(r"[0-9a-f]{32}", seed)),
          f"32 位 hex seed {'就位' if seed else '缺失'}（内容不回显）")
    check("config.enabled", data.get("enabled") is True, "enabled=true")
    identity = data.get("identity") or {}
    check("config.identity_keys",
          all(k in identity for k in ("unlink_modules", "scrub_command_line",
                                      "neutral_thread_names")),
          "identity 关键开关齐全")
    return data


# ---------------------------------------------------------------- E 层状态
# 关键层必须无 failed；确定性层断言精确状态。window_title/window_icon 在无 Qt
# 环境返回 no-qt 属正常（宿主内才有 Qt），只查 failed。
# 层清单 = coco adapters.apply 注册表（2026-12-17，task_wait_jitter 移植后 17 层）。
LAYER_EXPECT = {
    # name -> 接受的 detail 前缀集合（None = 只要求非 failed 且非 off）
    "input": None,
    "logger": None,
    "mutex_owner": None,
    "settings_cleanup": None,
    "analytics": None,
    "legacy_input": None,
    "capture_jitter": {"wrapped", "already"},
    "task_wait_jitter": {"wrapped", "already"},
    # window_sweep 允许 off：维护者 stealth.json 显式 false（有意关闭），非缺陷
    "window_sweep": {"wrapped", "already", "off"},
    "update_check": None,
    "dc_cleanup": None,
    "telemetry": None,
}


def check_layers() -> None:
    print("[E] 补丁层生效状态（adapters.apply 真实执行，宿主环境）")
    try:
        from stealthfw import _state, adapters
        from stealthfw import load_settings
    except Exception as e:
        check("layers.import", False, f"{type(e).__name__}: {e}")
        return
    try:
        _state.settings = load_settings(str(APP))
        _state.enabled = True
    except Exception as e:
        check("layers.settings", False, f"{type(e).__name__}: {e}")
        return
    try:
        adapters.apply()
    except Exception as e:
        check("layers.apply", False, f"{type(e).__name__}: {e}")
        return
    steps = {}
    for name, detail in adapters.applied():
        steps[name] = detail  # 后次覆盖前次（幂等重跑取最终态）
    failed = [n for n, d in steps.items() if d.startswith("failed(")]
    check("layers.no_failures", not failed,
          "全部层无 failed" if not failed else f"failed 层: {failed}")

    for name, accepted in LAYER_EXPECT.items():
        detail = steps.get(name)
        if detail is None:
            check(f"layer.{name}", False, "apply 输出里没有这一层（登记表遗漏？）")
        elif accepted is not None:
            check(f"layer.{name}", any(detail.startswith(a) for a in accepted),
                  f"detail={detail}")
        else:
            check(f"layer.{name}", not detail.startswith("failed(") and detail != "off",
                  f"detail={detail}")

    # 确定性层：settings_cleanup 必须是 launcher-options-off（死设置清理生效）
    check("layer.settings_cleanup_value",
          steps.get("settings_cleanup") == "launcher-options-off",
          f"detail={steps.get('settings_cleanup')}")


def main() -> int:
    check_config()
    check_layers()

    fails = [r for r in RESULTS if not r[1]]
    print(f"\n合计 {len(RESULTS)} 项：PASS {len(RESULTS) - len(fails)} / FAIL {len(fails)}"
          f"（SKIP 不计入失败）")
    if fails:
        for name, _ok, detail in fails:
            print(f"  失败项: {name} — {detail}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
