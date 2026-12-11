# coco-ww-GB 更新日志

coco-ww-GB = coco-ww 上游原版 + stealthfw 隐蔽层 + 本项目的集成修复。

## 版本号规则

```
coco-ww-GB 版本 = <coco-ww 上游版本>.<修订位>
```

- 上游发新版（例如 v2.0.2）→ 本项目同步升级，版本号变成 **v2.0.2.0**，修订位归零；
- 上游版本不变、本项目又改了东西（修 bug、调开关、改文档）→ 修订位 +1，变成 `v2.0.2.1`、`v2.0.2.2`……
- 修订位**只在本项目内**有意义，不表示任何上游改动。

当前版本：**v2.0.2.1**（上游基线 coco-ww v2.0.2，2026-12-11）

---

## v2.0.2.1 — 2026-12-11

修复隐蔽层的窗口巡检导致主窗口自己消失、关不掉、最小化异常。

**问题**：`stealth.json` 里 `integrate.window_sweep` 为 `true`，后台线程每 5 秒反复改写本程序窗口的样式（工具窗口 / 排除捕获 / 标题），会让 Qt 主窗口在 3~5 秒后被关掉、无法正常关闭或最小化。OKWW-GB 的开发日志里已记录过同样的坑并关闭了这个开关，coco-ww-GB 从旧版移植时漏掉了这条修复。

**改动**：把 `integrate.window_sweep` 改为 `false`，与 OKWW-GB 一致。隐蔽层的其他部分（进程身份 / 输入 / 采集 / 痕迹 / 影子运行时）全部保持开启，窗口标题伪装通过 `config.gui_title` 注入仍然生效；只是不再由后台线程反复改样式。

**验证**：隐蔽层自检 11/12，唯一红项 `elevated` 因未提权运行，属预期。

---

## v2.0.2.0 — 2026-12-11

同步上游 coco-ww v2.0.0 → v2.0.2 的全部原版改动，隐蔽层与本地配置未动。

**同步了什么（上游原版，逐条来自官方更新说明）**

- **v2.0.2** 导出队伍写清楚场景、号位、样本、共效：三张角色卡带头像，卡片顺序即 1/2/3 号位，每人填命座、武器、精炼、共效，场景选矩阵/深塔/海墟/刷4C/通用；工坊列表加场景列与场景筛选，鼠标悬停显示配置卡片。
- **v2.0.1** 角色代码页「上传队伍」改为直接打开工坊 README 里的上传教程（先 Fork 再提 PR）。
- **v2.0.1** 自动打本配队改为标准队优先、主C命座高的优先；矩阵按疲劳度排 1/2 队；补单测。
- **v2.0.1** MCP 接口被占用或系统保留时自动换下一个端口，不再启动闪退。

**同步的文件（18 个，全部来自上游更新清单）**

`config.py`、`ok/core/mcp_server.py`、`src/char/CustomCharLoader.py`、`src/char/TeamDetails.py`（新增）、`src/endgame/axis_catalog.py`、`src/endgame/characters.py`、`src/endgame/matrix_run.py`、`src/endgame/planner.py`、`src/gui/CharacterCodeTab.py`、`src/gui/EndgameTab.py`、`src/gui/team_details_i18n.py`（新增）、`src/task/MatrixTask.py`，以及 6 个对应单测（含新增 `test_mcp_port_conflict.py`、`test_team_details.py`）。

**保留未动**：`stealthfw/` 隐蔽层、`stealth_run.ps1` 等启动脚本、`stealth.json`、`README.md`、本地 `configs/`（含工坊自定义配队）、`.gitignore`、`.gitattributes`。

**版本号**：上游 `config.py` 写 `v2.0.2`，本项目按命名规则改为 `v2.0.2.0`（其余代码逐字一致）。

**验证**：18 个文件编译检查通过；与原版目录逐文件比对，除版本号与 GB 独有启动脚本外无差异。
