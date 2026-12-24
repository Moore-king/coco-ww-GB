# NOTICE — coco-ww-GB 的来源、修改与授权

> **维护状态（2026-12-24）**：本项目已停止更新，不再发布新版本。原有的战斗 / 打本能力
> 转由 OKWW-GB 的插件 [ok_coco_battle](https://github.com/Moore-king/ok_coco_battle)
> 持续适配维护；本仓库仅作历史版本存档。

本整合包（下称“本包”）不是独立作品，由下列组件组合而成。分发本包时，请连同本文件与
`LICENSE.txt` 一并保留。

## 一、组成与版权

| 组件 | 来源 | 许可证 | 说明 |
|---|---|---|---|
| coco-ww 本体 | https://github.com/wk321425/coco-ww | AGPL-3.0 | 上游基线 v2.0.2；基于 ok-ww v3.8.0 裁剪 |
| ok-script 框架（`ok/`） | https://github.com/ok-oldking/ok-script | Apache-2.0 + Commons Clause 及附加条款 | 见 `ok/LICENSE.txt` |
| stealth 隐蔽层 | https://github.com/luisy686/OKWW-GB（原作者仓库） | 原作者未声明许可证 | 影子运行时、进程/窗口/输入/痕迹处理 |
| 本项目的集成与修复 | https://github.com/Moore-king/coco-ww-GB | AGPL-3.0 | 仅集成接线、运行时补丁、配置与文档 |

因整体包含 AGPL-3.0 代码，**本包整体按 AGPL-3.0 分发**。`python/` 目录是 CPython 运行时，
按 PSF 许可证分发，不属于本项目的 AGPL 范围。

本项目**未对 coco-ww 的游戏逻辑、角色代码、识别模型、任务流程做任何改动**；所有行为
差异都来自运行时补丁，进程退出即失效。队伍工坊用的是 coco-ww 原版自带实现
（`src/char/Workshop.py`），**未安装**任何第三方工坊插件（例如 `ok-team-workshop`）。

## 二、修改记录（相对上游 coco-ww v2.0.2）

改动时间：2026-12-11。

1. `config.py`
   - `version` 改为 `v2.0.2.NN`（两位修订位，当前值见文件；上游其余内容逐字一致）
   - `links.download` 改为本仓库 Releases（默认下载指向带隐蔽层的发行包，而不是上游原版）
2. `stealth.json`（隐蔽层配置，非上游文件）
   - `integrate.window_sweep` 改为 `false`：窗口巡检会让 Qt 主窗口 3~5 秒后被关掉
   - 新增 `integrate.update_check`：关闭启动时的自动联网更新检查
   - 新增 `integrate.dc_cleanup` / `integrate.telemetry`：退出时的 DeleteDC 超时兜底、关闭 OpenVINO 遥测
   - 新增 `artifacts.disable_shortcuts`：不自动往桌面/开始菜单写快捷方式
3. `stealthfw/adapters.py`（新增运行时补丁，不改上游代码）
   - 关闭 `MainWindow._startup_update_check`（启动不再自动查更新；手动检查仍可用）
   - `bitblt_utils.try_delete_dc` 超时兜底（退出偶发卡死）
   - `openvino_telemetry.backend.backend_ga4._send_func` 置空（断网退出卡死 + 关遥测）
   - 快捷方式补丁在 pyappify 无 `create_shortcut` 时优雅跳过
4. `stealthfw/shadow.py`（新增/修改，非上游文件）
   - `_launcher_env()` 无论有无 `app.json` 都写 `PYAPPIFY_UPGRADEABLE=0`
5. 包根目录新增：`NOTICE.md`、`CHANGELOG.md`、`首次使用.txt`、`启动 coco-ww (隐蔽模式).bat`、
   `stealth_main.py`、`stealth_run.ps1`、`stealth.json`、`stealthfw/`

除上述文件外，其余源码均为上游原件（2026-12-11 用 `diff -qr` 逐文件比对：除 `config.py`
版本号与上述新增文件外无差异）。

## 三、对应源码

- **源码随包提供**：coco-ww 与 `ok/` 框架均为 Python 源文件（`.py`），属 AGPL 定义的首选
  修改形式，可直接阅读与修改；本项目新增部分（隐蔽层补丁、脚本、文档）同样以源码形式随包提供。
- 完整版本历史见 `CHANGELOG.md`；开发记录见仓库 `docs/DEVLOG.md`。
- 公开仓库地址：https://github.com/Moore-king/coco-ww-GB

## 四、免责

本包为非官方整合版，与 coco-ww 作者、ok-ww / ok-script 作者、stealth 层原作者均无隶属关系，
未获其背书。使用自动化工具可能违反游戏服务条款并导致账号处罚，风险自负。本包按“现状”提供，
不附带任何明示或暗示的担保。
