# 已知问题与限制

> **项目状态（2026-12-24）**：coco-ww-GB 已停更，下面列出的限制不再修复。
> 后续请使用 OKWW-GB + [ok_coco_battle](https://github.com/Moore-king/ok_coco_battle) 插件。

## 隐蔽层的边界（不是 bug，是原理限制）

客户端伪装只能去掉**黑名单式**的稳定特征（进程名/路径/命令行/环境/窗口类名/日志名/
输入调用链/磁盘痕迹）。下面这些**用户态改不了**：

1. **内核镜像加载回调**：进程被映射的瞬间驱动就看到镜像；摘模块链表是"事后"动作。
2. **内核钩子 vs 用户态钩子**：syscall 存根只绕 user-mode 钩子；win32k 侧记录照样成立，
   "消息没有 RIT 硬件来源"这个事实无法伪造。
3. **内存字符串**：堆里有模板路径、任务类名、窗口匹配规则，内存扫描不需要钩子。
4. **行为 / 服务端统计**：固定路线、毫秒级反应、每天十几小时、同账号同节奏。
5. **磁盘**：安装目录名、几千张模板、日志内容（已脱敏但结构仍在）。

结论：隐蔽层降低"被扫描到"的概率，**不保证账号安全**。

## 本项目已知限制

- **自动更新（v2.0.2.16 起恢复，指向本项目源）**：zip 安装版保留「关于」页更新
  卡片 + 启动约 8 秒自动检查，更新源在 GitHub / CNB / AtomGit 间切换，只替换程序
  文件，不碰 stealth.json / configs。仅 **git 源码检出（开发机）**会三处全断——
  更新器会把工作树切到别的提交，对开发是破坏性的，属有意设计。旧版（≤v2.0.2.5）
  的「检查更新 / 降级」按钮会拉到上游 wk321425 版本清单，**不要点**。
- **窗口级伪装减少**：`integrate.window_sweep` 关闭后，主窗口不再被反复设成
  `WS_EX_TOOLWINDOW` / `WDA_EXCLUDEFROMCAPTURE`。代价是窗口会正常出现在任务栏和
  Alt+Tab、可被普通截图拍到；换来的是窗口能正常关闭/最小化/不消失。
  想要更强隐蔽又不怕窗口出问题：把 `window_sweep` 改回 `true`，但已知会导致
  Qt 主窗口 3~5 秒后被关掉，**不建议**。
- **长路径/中文路径**：`python/` 深目录 + 中文用户名可能触发 260 字符限制或 mklink
  失败；建议纯英文、较短路径。整包搬家后启动器会自动改指，但仍建议少搬。
- **杀软误报**：隐蔽层会改进程名/写 `%LOCALAPPDATA%`/建目录联接，Defender 或第三方
  杀软可能拦截或删除文件。把整个文件夹加排除项。
- **工坊网络**：工坊从 GitHub/jsDelivr 拉队伍，网络不通时会超时重试（日志有 WARNING），
  不影响本地功能。
- **OpenVINO 遥测**：已置空 `_send_func`；若以后升级 openvino-telemetry 改了内部结构，
  该补丁会返回 `n/a(...)`，不影响程序运行，但退出卡死的兜底会失效（`dc_cleanup` 仍在）。
- **DeleteDC 兜底**：只在清理路径生效，超时 0.5 秒；极端情况下会泄漏一个 DC，
  进程即将退出，无实际影响。

## 与 OKWW-GB 的差异

- **工坊不同源**：本项目用 coco-ww 原版工坊（`src/char/Workshop.py`，数据仓库
  `wk321425/coco-ww-char-code`），**没有** OKWW 那套 `ok-team-workshop` 插件。
  因此 OKWW 的 `guard_workshop_reload` / `safe_team_delete` 两个工坊护栏在这里不适用。
- **扁平结构**：没有 `data/apps/ok-ww/working` 部署层，不需要 `sync_framework`。
- **无 `app.json`**：关更新靠 `patch_update_check` + `PYAPPIFY_UPGRADEABLE=0`，
  而不是改 `app.json` 的 `update_method`。
