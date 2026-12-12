# coco-ww-GB 更新日志

coco-ww-GB = coco-ww 上游原版 + stealthfw 隐蔽层 + 本项目的集成修复。

## 版本号规则

```
coco-ww-GB 版本 = <coco-ww 上游版本>.<两位修订位>
```

- 上游发新版（例如 v2.0.2）→ 本项目同步升级，版本号变成 **v2.0.2.00**，修订位归零；
- 上游版本不变、本项目又改了东西（修 bug、调开关、改文档）→ 修订位 +1，变成 `v2.0.2.01`、`v2.0.2.02`……上限 `.99`；
- 修订位**固定两位、不补第三位**：tag 和文件列表都按字符串排序，单位数时 `.9` 会排到 `.10`
  前面，看起来像版本乱序；两位之后 `.09` 在 `.10` 前面，字符串序与数值序一致；
- 到 `.99` 就不允许再往上加，必须升上游版本（规则实现在 `tools/version_rule.py`，CI 会校验写法）；
- 修订位**只在本项目内**有意义，不表示任何上游改动。

当前版本：**v2.0.2.14**（上游基线 coco-ww v2.0.2，2026-12-12）

---

## v2.0.2.14 — 2026-12-12

**修好“清旧运行目录从来没生效过”**，并把版本号改成固定两位修订位（`.00`～`.99`）。

- 之前的 v2.0.2.8～.13 声称能自动清旧目录，但识别条件写死成“`startup.py` + `app.json` +
  `python312.dll` 三者同时存在”，而加载器名按 seed 是六选一的、coco 的目录里**从来没有
  `app.json`**——结果**任何情况下都认不出影子目录，一个也删不掉**。现已改成与 seed 无关的结构判断。
- 每次双击启动器：删掉除当前外所有本项目旧目录，旧包还在也删；旧版本下次启动会重建。
- 只清 coco 的；OKWW-GB 不动；**正在运行的目录会跳过**，并在输出里如实列成
  `cleanup_skipped_running` / `cleanup_failed`，不再假装清干净了。
- 老包改过名也能认：没有 `owner.txt` 时按路径特征 + 版本线判断；两者都对不上、且它
  指向的安装已经不存在时，再按影子结构指纹认领，确保最早期版本的残留目录在换成新包后
  第一次启动就被清掉。
- 版本号规则：上游发新版 → `.00` 归零；本项目改动 → 递增 `.01`、`.02`……上限 `.99`。
  规则只有一份（`tools/version_rule.py`），`tools/check_version.py` 会卡住非两位修订位的写法。
- 发版纪律：发布脚本要求原样输入 tag 才发，且拒绝非两位修订位的 tag。
- 文档统一：删除“只删孤儿/旧包保留”等过时说法，修掉 CHANGELOG / DEVLOG 里自相矛盾的版本号。

> v2.0.2.8～.13 的“清理旧目录”实际无效，这几个版本只有文档与开关调整，没有真实清理能力。

---

## v2.0.2.13 — 2026-12-12

把“清旧运行目录”改成启动器默认行为：每次双击启动器，建好当前目录后，删掉除当前外
所有本项目旧目录（旧包还在也删；旧版本下次启动会重建）。只清 coco 自己的，OKWW-GB 不动；
正在运行的跳过。覆盖安装、解压新目录都生效。

---

## v2.0.2.12 — 2026-12-12

修复自动清理对“复制型影子”的漏判。旧运行目录的 `app` 在部分机器上是真实复制而非联接，
之前读不出目标就跳过，即使归属明确、安装已删除也不清。

现在：目标读不出时，只要能确认是本项目（归属标识或版本线），且不是当前目录，就删除；
正在运行的会因文件占用跳过。自动清理仍只在启动时执行。

---

## v2.0.2.11 — 2026-12-12

新增“手动清掉除当前外所有旧运行目录”的命令。游戏功能未改。

自动清理只删孤儿/旧替身；旧版本目录还在时它们的影子是活的，会被保留。现在可显式清：

```
cd <包根目录>
python\python.exe -m stealthfw cleanup --purge-others --dry-run
python\python.exe -m stealthfw cleanup --purge-others
```

只处理本项目；当前和 OKWW-GB 的影子不动；运行中的跳过；旧包下次启动会重建自己的影子。

---

## v2.0.2.10 — 2026-12-12

修复“旧包改名后旧运行目录识别不到”的问题。游戏功能未改。

- 旧运行目录没有归属标识时，改按它 `app.json` 里的版本线辨认（本项目 v2.x，OKWW-GB v3.x）。
- 仍辨认不出就保留；手动清理新增“强制清理孤儿”选项，只删孤儿，不动仍在安装的目录。

---

## v2.0.2.9 — 2026-12-12

补齐影子清理的两个盲区：原地覆盖安装、与 OKWW-GB 共存。游戏功能未改。

- **原地覆盖**：覆盖后路径没变，旧影子不是孤儿。现在把“`app` 指向当前目录、但不是当前 seed”
  的旧替身也纳入清理；删除前先删宿主文件，正在运行则原样退出，不留半残。
- **双项目共存**：影子目录新增 `owner.txt` 记录所属项目。清理只处理自己的；老影子按指向
  路径里的项目名判断，判断不了就跳过，宁可留着也不误删。

---

## v2.0.2.8 — 2026-12-12

处理“换包后旧运行目录永久残留”的问题。游戏逻辑、隐蔽层各层开关未改。

**行为变化**

- 启动器每次启动、在核对/修复当前影子之后，会**自动清理孤儿影子**：只删除结构完整
  （`startup.py`、`app.json`、`python312.dll`）且 `app` 联接指向的安装**已经不存在**的目录。
- 指向仍在安装的影子**一律不动**：旧包没删、或两个版本并存时，各自的影子继续有效。
- 新增手动命令：`python -m stealthfw cleanup`（加 `--dry-run` 只列出不删）。

**为什么不做“自动抢旧影子”**

新包 `stealth.json` 去 seed，本来会生成新影子。可以偷旧安装的 seed 复用同一影子，但两个
版本可能同时在用，抢链接会让先启动的那个指向错目录。因此默认各用各的，旧安装删掉后由清理
收走；想沿用原名/原影子，复制旧 `stealth.json` 即可。

---

## v2.0.2.7 — 2026-12-12

整理仓库与发行包的边界，并加发布前自检。代码与游戏逻辑未改。

**发行包**

- 去掉 `tests/`、`main_debug.py`，以及开发文档（DEVLOG / PACKAGE / KNOWN-ISSUES / release-notes）；
  包里只留运行必需、启动器、面向用户的文档（README / 首次使用 / NOTICE / CHANGELOG / LICENSE）。
- 根目录仍然只有 `启动 coco-ww (隐蔽模式).bat` 一个入口；`stealth.json` 去 seed，
  默认不建桌面/开始菜单快捷方式。

**仓库**

- 新增 `tools/check_release_ready.py`：发布前逐条检查工作区、版本一致性、仓库误跟踪、
  包内文件、seed、校验值、发布说明用词，任何一条不过就非 0 退出。
- 删除上游的 `.github/workflows/release.yml`（它会在 `main` 分支按 `config.py` 版本自动发
  Release，与本 fork 的手动整包流程冲突）；保留 `test.yml` 作为 PR 测试。
- `docs/PACKAGE.md` 改为「仓库收录 / 发行包收录」两套清单，明确哪些文件只进仓库、哪些进包。

---

## v2.0.2.6 — 2026-12-12

彻底关闭「应用更新」入口，重写 README，发布页改用独立的公开说明。游戏逻辑未改。

**修复**

- **「关于」页仍能检测更新**：v2.0.2.5 只挡了启动时的自动检查，进入「关于」页时
  `AboutTab` 仍会创建更新卡片并联网拉版本列表，界面上还有「检查更新 / 降级」。
  本版把三处一起断：启动检查置空、`UpdateCard.check_for_updates` 置空、
  `pyappify.get_version_list` 设为 `None`（AboutTab 因此不再创建整块更新卡片）。
  现在启动和进页面都不联网，也没有任何升级/降级入口。
- **README 直接沿用上游文案**：已按本分支实际情况重写（与上游的区别、隐蔽层边界、
  启动参数、更新策略、还原/卸载、构建方式），不再抄上游的功能介绍。
- **发布页暴露内部排查细节**：`publish_release.py` 改为优先读
  `docs/release-notes/<tag>.md`；面向用户的说明与开发记录分开，CHANGELOG 里的内部
  核对内容移到 `docs/DEVLOG.md`。

**没改**：游戏逻辑、角色代码、工坊、内置配队、隐蔽层各层。

---

## v2.0.2.5 — 2026-12-12

发行包收敛启动入口，防止误点。**源码仓库仍保留全部启动器**，只改打包口径。

**改了什么**

- `tools/build_share_zip.py` 增加剔除项：`启动 coco-ww.bat`（原版入口，会绕过隐蔽层）与
  `调试启动(带控制台).bat`（会暴露调试控制台）。**发行包根目录只留**
  `启动 coco-ww (隐蔽模式).bat` 一个入口。
- 源码仓库里这两个 bat 照常保留，方便开发排查；不打进发行包而已。
- `stealth_run.ps1 -Restore` 的提示改为：原版方式用
  `python\pythonw.exe -X utf8 main.py`；回隐蔽模式用那个唯一的 bat。
- 程序「关于」页的下载链接（`config.py` 的 `links.download`）改指本仓库 Releases，
  避免用户点下载拿到没有隐蔽层的上游原版包。
- README / 首次使用 / PACKAGE / DEVLOG 同步改口径（区分“源码保留”与“发行包剔除”）。

**没改**：游戏逻辑、隐蔽层各层、`configs`、`main_debug.py`。

---

## v2.0.2.3 — 2026-12-11

按 OKWW-GB 历次踩坑逐条核对隐蔽层，补齐三个缺失补丁，并做好发布准备。原版代码仍一行未改。

**补齐的补丁（都在 `stealthfw/adapters.py`，可单独关）**

- **`dc_cleanup`**：`bitblt_utils.try_delete_dc` 直接调 `DeleteDC()`，Windows 偶发阻塞会导致退出卡死。改为 daemon 线程 + 0.5 秒超时，卡住就放弃（进程即将退出，泄漏一个 DC 无影响）。
- **`telemetry`**：OpenVINO 的 GA4 遥测把 `urlopen` 丢进线程池且没设超时，断网时退出会一直等。置空 `backend_ga4._send_func`，顺带关掉遥测。
- **`shortcut`**：禁用自动往桌面/开始菜单写 lnk。coco 的 pyappify 是精简版、没有 `create_shortcut`，补丁会优雅返回 `not-supported`；`artifacts.disable_shortcuts` 开关保留备用。

**发布准备**

- 新增 `tools/build_share_zip.py`：以 `git ls-files` 为白名单打包，剔除日志/缓存/截图/`__pycache__`/本机影子文件；`stealth.json` 去 seed，`Basic Options.json` 关闭自动快捷方式。
- 新增 `tools/publish_release.py`：从 CHANGELOG 取发布说明，末尾自动附带「下载与使用 / 关于 `.sha256`」提示。
- 新增 `首次使用.txt`（安装/启动/更新/还原/影子定位）、`NOTICE.md`（组件来源与许可证）、`docs/PACKAGE.md`、`docs/KNOWN-ISSUES.md`、`docs/DEVLOG.md`。
- README：下载链接改指本仓库 Releases，补版本号规则，删掉「启动会弹更新提示」的旧说法，日志路径改为随机文件名。

**实测（v2.0.2.2 → v2.0.2.3 前）**

- 启动后主窗口稳定存在 2 分 20 秒（修复前 3~5 秒即被关掉）；关窗 0.4 秒完成，无卡死；日志无 ERROR/Traceback。
- 断链 junction 构造测试：`repair` 自动重建为正确指向；连续两次 `repair` 幂等。
- 自检 12 项，仅 `elevated` 在未提权时为红（预期）。

---

## v2.0.2.2 — 2026-12-11

关闭自动更新，避免上游更新冲掉隐蔽层与 fork 身份；不影响任何原版功能。

**问题**：coco-ww 走自己的在线更新后端，启动时 `MainWindow._startup_update_check()` 会联网拉版本列表并提示升级。本项目是手动维护的 fork，上游增量更新不带隐蔽层、会覆盖 `stealthfw/` 与本地改动。另外 `shadow.py` 的 `_launcher_env()` 在没有 `app.json` 时（coco-ww 扁平结构就没有）提前 return，导致关更新的 `PYAPPIFY_UPGRADEABLE=0` 一直没写进启动器（自检显示 `launcher(unset)`）。

**改动**（全部在隐蔽层，原版代码一行未动）：

- `adapters.py` 新增 `patch_update_check()`：把 `MainWindow._startup_update_check` 运行时置空，启动不再自动联网查更新；**手动点「检查更新」仍然可用**。`uninstall()` 可撤回。
- `stealth.json` 新增 `integrate.update_check: true` 开关（默认关检查）。
- `shadow.py` 的 `_launcher_env()`：无论有无 `app.json` 都写 `PYAPPIFY_UPGRADEABLE=0`，双保险关掉启动器静默升级。

**验证**：重跑 `stealthfw repair` 后启动器已含 `PYAPPIFY_UPGRADEABLE=0`；adapters 报告 `window_sweep: off`、`update_check: disabled`，其余隐蔽层全部照常启用。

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
