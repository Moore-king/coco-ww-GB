2026-12-24 停更（维护者决定）：coco-ww-GB 不再发布新版本，之后 coco 的战斗/打本能力作为
OKWW-GB 的插件 ok_coco_battle 持续适配更新。本轮只改文档（README/首次使用/NOTICE/CHANGELOG/
KNOWN-ISSUES/PACKAGE 顶部加停更公告与替代方案），代码、版本号（最后版本 v2.0.6.03）、
打包与更新索引一概不动；本仓库转为历史版本存档，问题反馈转 OKWW-GB / ok_coco_battle。

2026-12-20 v2.0.4.00（上游同步 coco-ww v2.0.3→v2.0.4）：维护者用自动更新把上游目录升到
v2.0.4（tag 当日刚发、官方说明未出）。全量 diff（LF 归一、排除用户数据/自有层）：变更 33/
新增 8/上游删除 2(.gitattributes/ISSUE_TEMPLATE 不跟删)。采纳 32 文件；config.py 手动合并
(上游关于页重构+qq_group 等采纳, download 保留指本项目)；4 条宿主补丁上游全部未动
(theirs sha1==base 实证)直接重打。**两个存量缺口补登记**：config.py(关于页 download 自有
改动从未登记)与 pyappify/__init__.py(REPO 指本项目, v2.0.2.16 改的未登记)——上游 v2.0.4
改了同文件，REPO 曾被采纳覆盖，特征行排查脚本抓回后恢复+补登记，登记表现 6 条目；po 的
patched_sha1 与 git 实际态漂移(7724af3f→1c25ff08)一并修正。test.yml 保留我们的(master+
check_version 步骤)，.gitignore 合并上游 /.venv/ /uv.lock。版本 bump v2.0.4.00(修订位归零)。
2026-12-17 v2.0.3.05：拟人化全覆盖（微等待 0~10% 新增）+ 短/中档幅度放宽（25%/30%）+ human_delay 32ms + 按下时长 25ms（自 OKWW v3.8.31.06 同款移植）
2026-12-17 v2.0.3.04：任务衔接等待三档化（>=5s 超长档 0~35%，自 OKWW v3.8.31.05 同款移植）+ human_delay 上限 16->24ms
2026-12-17 v2.0.3.03：输入特征拟人化三件套（坐标散布/分布拟人化/按下时长方差/短等待抖动，自 OKWW v3.8.31.03 同款移植）+ 修复 export 模式 fallback 无限递归（win32gui.PostMessage 被 patch 后 fallback 再调它）

2026-12-17 v2.0.3.02：任务等待随机化（stealthfw 层，自 OKWW v3.8.31.01 同款移植）+ tools/stealth_selfcheck 轻量自检（18 项）+ check_release_ready dist 保留 4 版检查
## v2.0.3.01 自动启动游戏门禁 + 死设置清理（2026-12-16，与 okwwgb 同步）

- 门禁: ok/core/start_controller.py 新增 _may_launch_game, 开关关闭且游戏未运行时
  _do_start 不代启, 提示手动启动; 任务内 start_device 重启路径不受影响。
- 默认值: ok/util/GlobalConfig.py Auto Start Game When App Starts False->True。
- 死设置: stealthfw/adapters.py 新增 cleanup_launcher_settings, 挂在 adapters.apply
  (install 阶段, 先于 config.py 导入——预创建 ConfigOption 快照坑, 见 OKWW 手册 §10);
  KILL_LAUNCHER_AFTER_START 标记 hidden。pyappify 为精简版, 启动器组/快捷方式开关
  天然不出现, 无需额外处理。
- i18n zh_CN po/mo: 开关标签语义 + 新提示语(自写 mo 编译器重建 704 条, 回读校验 PASS)。
- 登记表: tools/host_patches/ 新建(基线 coco-ww v2.0.3 git 2a1d70e), 4 条目 sha 核对。
- 验证: 真实顺序复现(apply -> config 导入 -> 注册)全 PASS。

## v2.0.3.00 同步上游 coco-ww v2.0.3（2026-12-15）

- 对照点：GB 提交 762867d（"同步上游 coco-ww v2.0.2 原版 18 文件"）的 src/ 即
  上游 v2.0.2 精确快照。以它为 baseline 与原版 v2.0.3 精确 diff，得出上游改动
  22 文件 + 新增 4 文件（damage_profile/matrix_cards/matrix_model/gamelog）。
- 冲突检查：这 22 个文件在 GB 的 762867d 之后**均未被本项目改过**，按 §12 可直接覆盖；
  反向确认 pyappify/__init__.py、tools/release_*、workflows 等是 GB 适配，保留不动。
- 4 个双方都改的文件：config.py（改版本号 v2.0.3.0 → 复核修正为 v2.0.3.00，修订位两位，保留 GB 的 download 链接，
  不引入上游群卡片，github 保留 ok-oldking）；README.md/.gitignore/configs/_ok.json
  保留 GB 版（上游改动对 GB 不适用 / 属用户数据）。
- 同步测试：13 个上游测试；剔除 test_about_tab.py（断言上游群号/github）+ 
  test_pyproject.py（需 GB 没有的 pyproject.toml）——它们测的是 GB 刻意不采用的配置。
- 验证：全量 unittest 870 项全绿（首次 878 项中 5 失败均来自上述 2 个专属测试，
  剔除后干净）。功能文件与上游 v2.0.3 逐字节归一一致。

## v2.0.2.24 单启动器 + 每次启动自动换身份（重做 .23 双启动器方案）（2026-12-15）

- 按维护者要求：发行包有且只有一个启动器「启动 coco-ww (隐蔽模式).bat」，删除
  .23 的「换seed启动器.bat」；seed_rotator.py 改为被主启动器调用的模块（rotate()）。
- 每次双击唯一启动器：提权后先调 rotate()（关上次宿主→cleanup_others 清扫旧影子
  →写新 32hex seed），再把参数透传 stealth_run.ps1；repair 用新 seed 重建影子+启动。
  -Restore/-Purge 不换 seed。CMD 纯 ASCII+CRLF，%CD% 传路径（避开 %~dp0 尾反斜杠坑）。
- 修正过时文案：coco 自动更新其实没关（zip 安装保留更新卡片+启动检查；仅 git 检出
  开发机禁用）。同步改 首次使用.txt / README(已对) / publish_release.py 模板 /
  KNOWN-ISSUES.md / 发行说明。
- 本机实测：rotate() 独立测试（seed 换、9 键保留、二次 sweep 空）；测试副本跑
  -NoLaunch 全链路（轮换生效、参数透传、退出码透传）、-Restore 不换 seed。
  UAC 提权弹窗未真点（非交互 shell 拦截，如实标注）。
- 老用户残留清理：coco 更新清单不含旧 bat，.23 升级上来的用户本地会留旧的
  「换seed启动器.bat」；rotate() 开头加 _remove_legacy_launcher() 按特征串只删
  确认为旧启动器的同名文件（不匹配的用户文件不碰），实测删除+不误删均通过。

## v2.0.2.23 换seed启动器（一次启动 = 一套全新身份）（2026-12-15）

- 包根新增「换seed启动器.bat」+ seed_rotator.py（移植自 OKWW-GB v3.8.30.24，
  路径按 coco 布局适配：app 目录 = 安装根，stealth.json/stealth_shadow.txt 在根）。
- 流程：psutil 按 exe 完整路径精确杀上次宿主 → stealthfw.cleanup_others 清扫
  全部位置池旧影子（结构识别不依赖 seed、owner hex 锚点与 OKWW-GB 互不误删、
  junction 安全、in-use 保护）→ 新 32hex seed 写 stealth.json → 调隐蔽模式启动器，
  repair 二次清扫兜底。stealthfw 不可用降级定点删除。--no-launch 测试参数。
- 本机实测：--no-launch 真实轮换（旧影子 a664cf76 删除、seed 更换、9 键保留）
  → 二次 sweep 空（幂等）；bat 纯 ASCII + 严格 CRLF。

## v2.0.2.16 恢复软件内自动更新，源指向本项目（2026-12-13）

- 更新器沿用上游自研后端（逐文件 sha256 下载），REPO 改指 Moore-king/coco-ww-GB，
  新增 CNB git/raw 镜像源（实测直连可用；AtomGit 无匿名 raw，不作文件源）。
- adapters 更新补丁按 is_local_checkout() 分流：git 开发机三处全断，zip 安装保留卡片。
- **用户数据保护补漏**：stealth.json（seed）加入 USER_DATA_FILES——原逻辑只护 configs/，
  清单里带默认 stealth.json 会把用户 seed 覆盖掉（与 OKWW 同款 bug，实测确认过机制）。
- 发版流程：release_manifest.py 出清单附件 + release_index.py 推 update-index 分支
  （GitHub+CNB），sync_mirrors.py 推三处源码。

## v2.0.2.18 选源下拉 + AtomGit raw 源（2026-12-13）

- pyappify/__init__ 新增 get_update_sources / set_update_source（netloc 写
  update-settings.json，_source_ordered 重排下载与索引 URL），补 AtomGit raw
  （raw.atomgit.com/{repo}/raw/{ref}/{path}——此前探测路径错误误判不可用）；
- adapters patch_source_selector：UpdateCard 尾部挂「更新源」下拉（同名镜像合并展示）。

## v2.0.2.17 文档修正版（2026-12-13）

- README「更新策略」等过时表述更正为已恢复在线更新的现状；补两种手动方法；
- QQ 群 1132126687 进 README 与 首次使用；AtomGit 地址随用户名统一改 Moore-king。

## v2.0.2.15 文档与文案修正（2026-12-12）

- 功能与 v2.0.2.14 零差异：只修 cleanup 帮助语义、启动器空间提示、版本号排序说明。
- 用户授权对“功能零差异”的修正破例重发一次 Release，版本按规则递增。

## v2.0.2.14 修好影子清理 + 两位修订位（2026-12-12）

- **清理此前是空转的**：v2.0.2.8～.13 的 `_looks_like_shadow` 要求 `startup.py` + `app.json` +
  `python312.dll` 三者同时存在才算影子，而加载器名按 seed 六选一
  （boot/entry/session/launch/startup/host.py），coco 的影子目录**从来没有 app.json**
  （`_stage_app_json` 找不到源文件），于是**任何 seed 下都认不出影子，删 0 个**。
  用已发布的 HEAD 代码跑合成影子实测确认。现在改成与 seed 无关的结构判断
  （`python312.dll` + `app` 入口 + owner.txt/app.json/顶层 .py）。
- 补上最后一个真实漏洞：最早期目录没有 owner.txt、本项目目录从来没有 app.json，安装目录一改名
  上面所有线索全断。新增 `_has_shadow_signature()`（解释器核心 + app 入口 + 宿主 exe +
  六选一加载器 .py），仅当 target 指向的安装已不存在（孤儿）时兜底认领；有明确外部版本号的一律
  保留，绝不误删 OKWW-GB 正在用的目录。
- 归属判定补 `LEGACY_PATH_HINTS`（coco-ww / cocoww / coco_ww），老包改名也认得出来；
  新增 `_is_in_use()`：正在运行的影子跳过并如实报在 `cleanup_skipped_running`。
- 版本号规则：上游 v2.0.2 → `.00`，本项目改动递增 `.01`…`.99`；避免字符串排序时 `.10` 排到 `.9` 前面。
  唯一实现在 `tools/version_rule.py`，`tools/check_version.py` 会校验。
- 发版纪律：`tools/publish_release.py` 要求原样输入 tag 才发，且拒绝非两位修订位的 tag。
- 文档清理过时表述，修掉 CHANGELOG / DEVLOG / README 里互相矛盾的版本号。

## v2.0.2.13 启动即清光旧目录（2026-12-12）

- cmd_repair 从 cleanup_orphans 改为 cleanup_others：除当前外本项目全删。
- 旧包还在也删；旧版本下次启动重建；运行中跳过；OKWW 影子不动。
- 测试 current/old(live)/orphan/OKWW 四类，只留 current + OKWW。

## v2.0.2.12 复制型影子漏判（2026-12-12）

- 复现：app 为真实目录时 _app_target 返回 None，orphan/duplicate 都 false → 跳过。
- 修复：target 未知但 owned（owner/版本线）且非当前 → 删；运行中由文件占用保护。
- 测试同 OKWW：copy owner/老版本删，coco/OKWW 互不误删，活联接保留。

## v2.0.2.11 显式清理其他影子（2026-12-12）

- 旧版本目录都在时影子是活的，自动清理保留；新增 cleanup --purge-others 删本项目除当前外全部。
- owner/版本线认领；运行中跳过；测试 current/old/OKWW 三套只删 old。

## v2.0.2.10 老目录按版本线认领（2026-12-12）

- 旧目录无 owner.txt 且路径被改名时识别失败：改按 app.json 的 current_version 版本线
  （coco v2.x / OKWW v3.x）判断；仍认不出保留。
- 手动 cleanup 增加 --force-orphans（只删孤儿）。
- 测试：v3 老目录 coco 保留，v2 老目录 coco 删除。
- 未来版本：LEGACY_PREFIXES 冻结为 ("v2.0.2.",)，主线升级时**不改**；新目录靠 owner.txt。
  验证：v3+owner 孤儿删；v3 无 owner（异常）保留；OKWW v3.8 老目录保留。

## v2.0.2.9 覆盖安装与双项目共存（2026-12-12）

- 覆盖安装路径不变，旧影子不是孤儿：新增 duplicate 判定（app 目标==当前安装且 root≠当前）。
- 影子写 owner.txt；清理只处理 owner 匹配，老影子按目标路径含项目名判断，判断不了跳过。
- 删除顺序改为先删文件再摘联接，宿主在运行时失败即退出。
- 测试：覆盖替身/本项目孤儿/OKWW 影子（带 owner 与老影子）/活影子，只删前两类。

## v2.0.2.8 影子回收（2026-12-12）

- 问题：包内 `stealth.json` 去 seed，换包必生成新影子；旧影子指向的安装删掉后永久残留。
- 方案：不做“自动抢旧影子”（两个版本可能同时在用），改为启动时清理**孤儿**：
  `shadow.cleanup_orphans` 只删结构完整且 `app` 联接目标缺失的；`cmd_repair` 每次调用。
- 新增 `python -m stealthfw cleanup [--dry-run]`；测试：合成孤儿/活/当前三种影子，只删孤儿。
- 文档：README/首次使用写清自动清理规则、复制 stealth.json 复用、手动命令。

# coco-ww-GB 开发记录

本文件是**开发记录**（技术细节、踩过的坑、每个开关的含义），不随发行包分发。
面向使用者的说明在 `首次使用.txt`；版本历史在 `CHANGELOG.md`。

当前集成版本 v2.0.6.03

---

## 启动流程（当前）

双击 `启动 coco-ww (隐蔽模式).bat`
  ├─ 自动提权（游戏以管理员运行，注入按键必须是管理员）
  ├─ 定位安装目录（根目录的 main.py / python / stealthfw 三件套）
  ├─ `python -m stealthfw repair`：核对影子运行时，链接指错/断链当场改指
  ├─ 检测面预检 12 项（selfcheck，唯一 `elevated` 在未提权时为红，属预期）
  └─ 从影子宿主 `ShellHost.exe` 加载 `stealth_main.py` 启动

参数：`-SkipCheck` 跳过预检；`-Yes` 有暴露项也启动；`-NoLaunch` 只部署+预检；
`-Restore` 摘掉影子链接、回原版启动；`-Restore -Purge` 连隐蔽层代码一起删。

## 目录结构（扁平）

```
coco-ww-GB\
├── 启动 coco-ww (隐蔽模式).bat   ← 唯一入口（自提权）
├── 启动 coco-ww.bat              ← 原版入口（仅源码保留，发行包剔除）
├── 调试启动(带控制台).bat        ← 排查用（仅源码保留，发行包剔除）
├── 首次使用.txt / NOTICE.md / CHANGELOG.md / README.md
├── main.py / config.py / ok / src / i18n / assets / configs ...
├── python\                       ← 自带 CPython 3.12 运行时（不进 git）
├── stealthfw\                    ← 隐蔽层（唯一在跑的代码）
├── stealth_main.py               ← 隐蔽层入口（install → configure → OK.start）
├── stealth_run.ps1               ← 启动编排
├── stealth.json                  ← 隐蔽层开关（本机 seed 用 skip-worktree 保护）
└── tools\                        ← 打包 / 发布 / 压测工具
```

与 OKWW-GB 不同：coco-ww 是**扁平结构**，没有 `data/apps/ok-ww/working` 那一层，
所以不存在「部署源与运行副本两份代码要同步」的问题（`sync_framework` 不需要）。

---

## 2026-12-11 隐蔽层全面适配（照 OKWW-GB 历次踩坑逐条核对）

### 1. 窗口巡检（OKWW 已记录的坑，coco 漏移植）
- 现象：主窗口 3~5 秒后自己消失、关不掉、最小化异常。
- 根因：`stealth.json` 的 `integrate.window_sweep=true`，后台每 5 秒调
  `win_guard.harden_own_windows()` 反复改窗口样式（WS_EX_TOOLWINDOW /
  WDA_EXCLUDEFROMCAPTURE / 标题），干扰 Qt 窗口生命周期。
- OKWW 的 `docs/DEVLOG.md` 早有记录并已关闭该开关；coco 从旧版移植时漏掉。
- 修复：`window_sweep` 改 `false`。窗口标题伪装仍由 `configure()` 注入
  `config.gui_title` 生效；其余隐蔽层不受影响。
- 实测：启动后窗口稳定存在 2 分 20 秒（此前必死），关闭 0.4 秒完成。

### 2. 自动更新（fork 不适合）
- 链路：`MainWindow._start_background_checks()` → `_startup_update_check()` →
  `AboutTab.check_for_updates(automatic=True)` → `UpdateCard` →
  `pyappify.get_version_list()` 联网拉版本。
- 两个问题：
  1. 启动即联网检查，上游增量更新会覆盖 fork（版本号、后续适配文件）；
  2. `shadow._launcher_env()` 只在存在 `app.json` 时才写
     `PYAPPIFY_UPGRADEABLE=0`，而 coco 扁平结构没有 `app.json` → 该变量从未写入
     （自检显示 `update:launcher(unset)`）。
- 修复：
  - `adapters.patch_update_check()` 把 `MainWindow._startup_update_check` 运行时置空
    （手动点「检查更新」仍可用）；
  - `shadow._launcher_env()` 无条件写 `PYAPPIFY_UPGRADEABLE=0`；
  - 新增开关 `integrate.update_check`。
- 注：`pyappify.REPO` 仍是上游 `wk321425/coco-ww`，未改；不动原版代码。

### 3. 补齐 OKWW 验证过、coco 缺失的三个补丁
| 补丁 | 作用 | coco 的实际情况 |
|---|---|---|
| `patch_dc_cleanup` | `bitblt_utils.try_delete_dc` 加 0.5s 超时 | coco 有同款函数，退出时确有阻塞风险 |
| `patch_openvino_telemetry` | 置空 `backend_ga4._send_func` | coco 装了 openvino-telemetry 2025.2.0 |
| shortcut 禁用 | 不自动写桌面/开始菜单 lnk | coco 的 pyappify 是精简版、无 `create_shortcut`，补丁优雅返回 `not-supported`；`disable_shortcuts` 开关保留 |

### 4. 影子运行时（OKWW 修了三个 bug 才稳定，coco 已移植并复测）
- `_junction`：`lexists` 判断存在性（断链也算存在）→ 先 `os.rmdir` 摘链接（只删
  链接不删目标）→ mklink → symlink → copytree 逐级降级；
- `_serves`：核对链接**实际指向**当前安装（realpath / 复制标记），避免搬家后
  一声不响拉起旧副本；
- `_decode_console`：mklink 报错按 oem→mbcs→utf-8 解码（中文系统是 GBK）；
- `stealth_run.ps1`：`Invoke-FramePython` 临时把 EAP 调 Continue（PS 5.1 会把子进程
  stderr 当终止错误）；就绪判断用 `[IO.File]::Exists` / `[IO.Directory]::Exists`
  （`Test-Path` 对断链 junction 仍返回 True）。
- 实测：构造指向不存在路径的断链 → `repair` 自动重建为正确 junction；连续两次
  `repair` 全部 `exists`（幂等）；删掉 app 链接 → `repair` 自动重建。

### 5. 日志与脱敏
- `patch_logger` 把日志名改成随机 `runtime-xxxx.log`；`patch_log_page` 把界面
  「日志」页指向同一个文件（否则页面永远空白）。实测补丁返回 `runtime-5188`，
  与实际日志文件名一致。
- `artifact_guard.sanitize` 在 `LogRecord.getMessage` 层把 `coco-ww` 等产品名替换为
  `runtime`，并把用户目录替换成 `<home>`、安装目录替换成 `<app>`。日志里看到的
  `runtime-GB` 是 `coco-ww-GB` 被脱敏后的结果，不是残留旧路径。

### 6. 队伍工坊
- coco-ww 原版自带工坊：`src/char/Workshop.py`（`WORKSHOP_REPO =
  "wk321425/coco-ww-char-code"`）+ `src/gui/CharacterCodeTab.py`；
- **未**安装 `Ryshcyn/ok-team-workshop`（OKWW 用的那套）。`grep -ri Ryshcyn` 为空。

### 7. 自检（12 项）
`pid / image_path / command_line / working_directory / environment / module_list /
shadow_runtime / logger_scrub / anti_cheat_present / elevated / shadow_ready /
stealth_installed`。未提权手动跑时 `elevated` 为红，属预期；正常从 bat 提权启动应为全绿。

---

## 最初版 MCWW v1.5 核对（2026-12-12）

用户提供的最初发行包 `MCWW.v1.5.zip` 里有两份 `stealth.json`：

| 路径 | `window_sweep` |
|---|---|
| `ok-ww/data/apps/ok-ww/working/stealth.json`（实际运行） | `false` |
| `stealth/files/data/apps/ok-ww/working/stealth.json`（补装源） | `true` |

即：最初版的**运行配置已经关了窗口巡检**；漂移的是补装源副本（没同步），
`-Restore`/重装后从补装源复制会把 `true` 带回来。OKWW 后来加 `sync_framework.py`
就是为了卡住这种双份漂移；本项目是扁平结构、只有一份配置，不存在此问题。

## v2.0.2.6 更新入口彻底关闭（2026-12-12）

v2.0.2.5 只挡了 `MainWindow._startup_update_check`，但 `AboutTab.__init__` 在
`pyappify.get_version_list` 可调用时会**主动创建 UpdateCard**，一进「关于」页就联网拉
13 个上游版本，界面还有「检查更新 / 降级」。修复三处一起断：

1. `MainWindow._startup_update_check` 置空（启动不查）；
2. `UpdateCard.check_for_updates` 置空（卡片若存在也不联网）；
3. `pyappify.get_version_list = None`（AboutTab 判断不可调用，不再创建整块）。

实测日志：`AboutTab:runtime.get_version_list is unavailable; update controls are disabled`，
启动后无任何 `runtime update:` / `UpdateCard:...` 记录。

发布页问题：`publish_release.py` 改为优先读 `docs/release-notes/<tag>.md`，CHANGELOG 只留
简要用户向记录；v1.5 补装源核查、误删 bat 等开发细节只写在本文件。

## v2.0.2.7 仓库/发行包边界（2026-12-12）

- 包内移除 `tests/`（676 个条目）、`main_debug.py` 与开发文档（DEVLOG/PACKAGE/KNOWN-ISSUES/
  release-notes）。原则：**只放运行必需 + 面向用户文档**。用户文档 = README / 首次使用 /
  NOTICE / CHANGELOG / LICENSE。
- 删除 `.github/workflows/release.yml`：它监听 `main` 分支且在 `workflow_dispatch` 下也能手动
  触发，会给 fork 发只有 `update-manifest.json` 的 Release，与手动整包流程冲突。保留
  `test.yml`（PR 测试）。
- 新增 `tools/check_release_ready.py`，7 组检查（工作区、版本三处一致、仓库误跟踪、包存在与
  校验、包内必需项、包内禁止项、发布说明用词），不过即非 0 退出。
- `docs/PACKAGE.md` 改为两套清单：仓库收录/不收录、发行包收录/剔除，并写明白名单机制。

## v2.0.6.01 旧影子清扫强化对齐 OKWW-GB（2026-12-21，维护者拍板移植）

- `stealthfw/shadow.py` 整段清扫逻辑对齐 OKWW-GB v3.8.37 当天真机修复（两仓同族，
  消灭清扫不对称）：`taskkill /F /T` 树杀等真退出；清扫扫描门 exe/cwd 双命中
  （宿主 exe 住在影子里但 CWD 在别处也能识别）；`_remove_shadow` 身份标记最后删
  （镜像锁中途失败不再留"无名尸"）+ ENOENT=已删=成功；遗留浏览器（playwright
  持久上下文，本项目同样走 `cache\playwright`）与 CWD 占用定点清杀；`.stale-`
  排队目录不再套娃改名；套娃链右到左逐层剥壳认领；挪开前 `_log_holders`；
  清扫结束 logger 汇总总账。
- `seed_rotator.py`：[1/3] 首轮 kill 不掉升级树杀再等 15 秒；[2/3] 接收 moved
  列表逐条展示，末尾新增"汇总：已删 X / 排队 Y（重启自动清）/ 跳过 Z / 失败 W"
  启动日志汇总行。
- 本地端到端验证 T1-T4 全过（套娃剥壳 / 镜像锁下身份标记完好 / 解锁重删 /
  认领删除 + 汇总日志 / 排队不套娃）；加密包构建 + verify PASS；CI 绿。

## 发布流程

```powershell
python tools\check_version.py               # 版本号三处一致 + 两位修订位 + 发行说明存在
python tools\build_share_zip.py            # → dist\coco-ww-GB_v<版本>_share.zip
certutil -hashfile dist\coco-ww-GB_v<版本>_share.zip SHA256 > dist\coco-ww-GB_v<版本>_share.zip.sha256
python tools\check_release_ready.py         # 发版前自检，任何一条 FAIL 都不发
python tools\publish_release.py --insecure  # 发布 Release（自动附下载/校验 tips）
```

**纪律：源码可以随时推 master；发 Release / 打 tag 必须先在本地验证并得到维护者同意。**
开发期间难免有错，把没验证的东西挂到 Releases 上，下载的人拿到的就是坏的。
`publish_release.py` 默认会要求原样输入一次 tag 才继续（自动化才加 `--yes`），
并拒绝修订位不是两位的 tag。

注意：上游 `.github/workflows/release.yml` 只监听 `main` 分支的 `config.py` 变化，本项目
分支是 `master`，因此不会触发其自动发版（它发的是在线更新清单，与本 fork 的手动整包流程
不兼容）。若以后把分支改成 `main`，先禁用这两个 workflow。

打包口径：`git ls-files` 白名单 + `python/` 整目录；剔除 logs/cache/screenshots/
`__pycache__`/`*.pyc`/`stealth_shadow.txt`/`stealth_launch.cmd`；`stealth.json` 去 seed；
`Basic Options.json` 关掉自动快捷方式。详见 `docs/PACKAGE.md`。
