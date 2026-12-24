<div align="center">

> ⚠️ **本项目已停更（2026-12-24）**
> coco-ww-GB 不再发布新版本，**不接受 PR，也不会查看 Issue / PR**。coco 的战斗 / 打本能力已改为
> [OKWW-GB](https://github.com/Moore-king/OKWW-GB) 的插件
> [ok_coco_battle](https://github.com/Moore-king/ok_coco_battle) 持续适配更新，
> 请移步使用。已发布版本仍可下载，但不再维护。

> 💬 **交流 QQ 群：1132126687** —— 问题反馈、更新公告、使用交流，欢迎加入
  <img src="docs/banner.png" width="100%" alt="coco-ww-GB"/>
  <p>
    <img alt="platform" src="https://img.shields.io/badge/platform-Windows-blue">
    <img alt="license" src="https://img.shields.io/badge/license-AGPL--3.0-green">
    <img alt="upstream" src="https://img.shields.io/badge/upstream-coco--ww%20v2.0.3-orange">
    <img alt="release" src="https://img.shields.io/github/v/release/Moore-king/coco-ww-GB?label=release">
    <img alt="downloads" src="https://img.shields.io/github/downloads/Moore-king/coco-ww-GB/total?label=downloads">
    <img alt="issues" src="https://img.shields.io/github/issues/Moore-king/coco-ww-GB">
  </p>
  <p>
    <a href="https://github.com/Moore-king/coco-ww-GB/releases/latest"><b>下载最新版</b></a>
    &nbsp;·&nbsp;
    <a href="https://github.com/Moore-king/coco-ww-GB/issues">反馈问题</a>
    &nbsp;·&nbsp;
    <a href="CHANGELOG.md">更新日志</a>
    &nbsp;·&nbsp;
    <a href="首次使用.txt">首次使用</a>
  </p>
</div>

## 停更说明与替代方案

coco-ww-GB 已于 **2026-12-24** 停止更新（最后一个版本为 v2.0.6.03），不再发布新包、
不再修复问题、不再同步上游，也不接受 PR、不查看 Issue/PR。原「自动战斗 / 刷 4C 声骸 / 自动打本（深塔·矩阵·海墟）/ 跑轴复盘」
能力已迁到 **OKWW-GB 的插件 ok_coco_battle**，由它继续适配 OKWW-GB 宿主并持续更新：

- [OKWW-GB](https://github.com/Moore-king/OKWW-GB)：鸣潮 ok-ww 便携整合包（宿主，持续更新）；
- [ok_coco_battle](https://github.com/Moore-king/ok_coco_battle)：把 coco 的战斗引擎与
  打本体系以插件形式接入 OKWW-GB，宿主文件零改动。

请改用 **OKWW-GB + ok_coco_battle 插件**：OKWW-GB 发行包已内置该插件，在「插件管理」
页启用即可（队伍数据包与安装说明见 ok_coco_battle 仓库 README）。本仓库仅作历史版本存档。

## 这是什么

本仓库不是从零写的工具，而是 [wk321425/coco-ww](https://github.com/wk321425/coco-ww) 的**本地维护分支**（已停更，见上方说明）。

**鸣潮自动化工具 coco-ww 的便携整合包**：自带 Python 运行时、队伍工坊，以及一层让程序不像 coco-ww 的运行时处理。解压到英文目录、双击一个 bat 就能用，不写注册表，不依赖你电脑上已装的 coco-ww。

- 游戏逻辑、角色代码、队伍工坊、跑轴记录**与上游 v2.0.3 一致**（`config.py` 只改了版本号和下载链接）；
- 运行时处理：进程名、窗口、输入与磁盘痕迹做了适配，开关和实现见 [NOTICE.md](NOTICE.md)；
- 做成便携整合包：自带运行时，解压到英文目录、双击一个 bat 就能用，不写注册表；
- 加了一个启动器，负责提权、核对运行环境、跑 12 项预检，再拉起主程序；
- **软件内一键更新（v2.0.2.16 起）**：更新源指向本项目仓库与 CNB 镜像，隐蔽层、
  工坊补丁都在清单里，不会被上游内容冲掉；手动整包保留为兜底。

上游 coco-ww 是基于 [ok-ww](https://github.com/ok-oldking/ok-wuthering-waves) v3.8.0 裁剪的鸣潮自动战斗程序，框架是 [ok-script](https://ok-script.com)。它只做「自动战斗」和「刷 4C 声骸」；队伍工坊读 [coco-ww-char-code](https://github.com/wk321425/coco-ww-char-code)，**不需要装任何工坊插件**。

## 能做什么

- **自动战斗**：战斗页开关一开，识别到战斗就按轴切人放技能；也可以走到怪面前按 F 由程序接手。
- **刷 4C 声骸**：自动传送、开打、领奖励、重复。
- **队伍工坊**：在线浏览/导入社区配队，按角色改轴，同一支队伍可存多份代码。
- **跑轴记录与复盘**：记录每局的切人、按键、读屏时间线，卡住或打慢了能回看。
- **自动打本**：填角色和命座，给深塔/矩阵/海墟推荐配队并一键编队。

这些功能全部来自上游 coco-ww，本仓库只负责整合、打包和启动器；功能建议请到上游反馈。

## 运行环境

- Windows 10 / 11，64 位；
- 游戏 16:9 分辨率，最低 1280×720，建议 1920×1080 或 2560×1440；
- 游戏和本程序都要**以管理员身份运行**（否则发不出按键）；
- 安装路径用**纯英文、无空格**，不要放 OneDrive；
- 发行包自带 Python 3.12，不用另外装。

## 与上游的区别

| 项目 | 上游 coco-ww | 本仓库 |
|---|---|---|
| 游戏逻辑 / 角色代码 / 工坊 | 原版 | 逐字一致，未修改 |
| 形态 | 需要自己准备运行环境 | 便携目录，自带运行时，解压即用 |
| 运行时特征 | 原样 | 进程名、窗口、输入、痕迹做了适配 |
| 启动方式 | `pythonw.exe main.py` | 一个 bat 完成提权与环境检查后启动 |
| 在线更新 | 软件内增量更新（源=上游） | **已恢复（源=本项目+CNB）**：源指向本仓库，不会覆盖本地适配 |
| 安装包 | 只有 v2.0.0 发过整包 | 每个版本发整包 + `.sha256` |

## 本分支额外做了什么

- **便携化**：自带 Python 运行时，解压即用；不写注册表、不装服务，删目录即可卸载。
- **运行时处理**：进程名、窗口标题、输入方式、磁盘痕迹做了适配；开关和逐项说明在 [NOTICE.md](NOTICE.md)，开发记录在 `docs/DEVLOG.md`。
- **启动器**：自动提权、核对运行环境、跑 12 项预检，再从独立的运行目录拉起主程序；整包改名或搬家后会自动修正路径。
- **软件内一键更新（v2.0.2.16 起）**：关于页检查更新 → 逐文件 sha256 校验下载 →
  程序退出后自动换文件并重启；`stealth.json`（seed）与 `configs/` 不参与更新。
- **发行包**：每个版本发完整 zip + `.sha256`，不依赖任何在线更新服务。

> 这些处理只降低被自动化扫描命中的概率，**不改变“使用第三方工具可能被封号”的事实**，也不承诺任何账号安全。

## 下载与安装

1. 到本仓库 [Releases](https://github.com/Moore-king/coco-ww-GB/releases) 下载最新 `coco-ww-GB_vX.Y.Z_share.zip`（自带 Python 3.12，不用另装）。
2. 解压到**纯英文路径**（如 `D:\coco-ww-GB`），不要放中文目录或 OneDrive。
3. 双击 `启动 coco-ww (隐蔽模式).bat`，UAC 点「是」。
4. 首次约 10~20 秒：核对运行环境 → 12 项预检 → 拉起主窗口。黑窗口跑完会自己关，属正常。
5. 详细步骤、常见问题、卸载方法见包内 **`首次使用.txt`**。

> 发行包根目录**只保留这一个启动器**；「原版启动」「调试启动」两个 bat 只在源码仓库保留，避免误点绕过启动器。

## 启动器参数

| 参数 | 作用 |
|---|---|
| `-SkipCheck` | 跳过 12 项预检，启动快几秒 |
| `-Yes` | 预检有红项也照常启动 |
| `-NoLaunch` | 只部署/预检，不启动 |
| `-Restore` | 清理运行环境，回原版启动方式 |
| `-Restore -Purge` | 连本地运行时适配文件一起删除 |

原版启动方式（不经过启动器）：

```powershell
启动 coco-ww (隐蔽模式).bat -Restore
python\pythonw.exe -X utf8 main.py
```

## 更新策略

> 本项目已停更（2026-12-24）：以下更新机制只存在于最后发布的 v2.0.6.03 及之前版本，
> 不会再有新版本可更，请改用 OKWW-GB + ok_coco_battle 插件。

- **软件内一键更新（v2.0.2.16 起默认）**：「关于」页检查更新 → 逐文件 sha256 校验
  下载 → 程序退出后自动换文件并重启；下载在 GitHub / CNB / AtomGit 间自动切换。
- 手动更新两种方法（自动更新不可用时）：**原地覆盖**——退出程序，新版解压覆盖到
  原目录（`stealth.json`、`configs\` 不在更新包里，不会被覆盖），双击启动器；
  或**新目录**——解压到新目录，把旧包 `configs\` 拷过去，双击新包启动器。
- **每次双击启动器，都会自动删掉“除当前外所有本项目旧运行目录”**——旧包还在也删，旧版本下次启动会重建；只清 coco 自己的，OKWW-GB 的不动，正在运行的会跳过。
- 和 OKWW-GB 共存：两个项目可以同时装，较新的影子目录有 `owner.txt` 标识，清理只动自己的，不会互删；
  最早期没有标识的，按指向路径与版本线认领，都认不出但已指向不存在安装的再按目录结构认领，
  仍不会动另一项目正在使用的目录。
- 想沿用原来的名字：把旧包 `stealth.json` 复制到新包同位置。手动清理（一般用不到）：`cleanup --purge-others --dry-run`，确认后去掉 `--dry-run`；只清本项目。
- 清理结果会如实列出 `skipped_running`（正在运行、被占用而跳过）和 `failed`（删不掉）——这两类不算清理成功，别把「没报错」当成「清干净了」。
以后升到 v3/v4 也不受影响：新目录带 `owner.txt`，靠它认领；版本线只用于“加 owner 之前”的老 v2.0.2 目录，
是冻结值。连版本线都没有的早期目录，只要它指向的安装已经不存在，就按目录结构认领并清掉；
有明确外部版本号的（例如 OKWW-GB 的）一律保留，不误删。

## 还原 / 卸载

- 临时回原版：`启动 coco-ww (隐蔽模式).bat -Restore`，再跑 `python\pythonw.exe -X utf8 main.py`。
- 彻底卸载：退出程序（含托盘）→ 删除整个文件夹 → 再删程序在 `%LOCALAPPDATA%` 下建的运行目录（根目录下有一个记录路径的文本文件，第一行就是完整路径）。
- 这个运行目录只是几个目录联接 + 宿主程序，不占空间；每次启动器启动都会清掉除当前外所有本项目旧目录，不用手动删。

## 常见问题

- **黑窗口一闪就没**：跑完 12 项后自动关，属正常；若预检失败，窗口会停住并打印原因。
- **主窗口自己消失 / 关不掉**：v2.0.2.1 已修（窗口巡检会 3~5 秒后关掉 Qt 主窗）。旧包请换新。
- **杀软删文件**：把整个文件夹加进排除项。程序会在用户目录写运行数据、建目录联接，容易被误报。
- **游戏里按键没反应**：确认用启动器 bat 启动（自带提权），游戏窗口不要最小化。
- **换新版后旧运行目录要不要删**：不用，每次启动都会自动清掉除当前外所有本项目旧目录。

## 仓库结构（本 fork 新增部分）

```
coco-ww-GB/
├── 启动 coco-ww (隐蔽模式).bat   # 发行包唯一入口
├── 启动 coco-ww.bat              # 原版入口（仅源码）
├── 调试启动(带控制台).bat        # 排查用（仅源码）
├── tools/build_share_zip.py      # 打包
├── tools/publish_release.py      # 发布 Release
├── 首次使用.txt / NOTICE.md / CHANGELOG.md
└── docs/                         # 开发记录、打包清单、已知问题
```

游戏代码在 `ok/`（框架）、`src/`（业务）、`configs/`（配置与内置配队），与上游一致。

## 构建发行包

```powershell
python\python.exe tools\build_share_zip.py      # 必须用内置运行时
python\python.exe tools\check_release_ready.py  # 发布前自检：版本/仓库/包/校验/发行说明/dist 保留
python\python.exe tools\publish_release.py      # 发布正文取 docs\release-notes\<tag>.md
```

发版说明写在 `docs\release-notes\<版本>.md`（面向用户的干净措辞，不含内部实现细节）；
`check_release_ready.py` 会对发行说明与 dist 保留策略做硬检查。

打包以 `git ls-files` 为白名单，另加 `python/` 运行时；剔除日志、缓存、截图、`__pycache__`、本机运行状态文件；默认关闭自动快捷方式。

## 版本号规则

```
coco-ww-GB 版本 = <上游 coco-ww 版本>.<两位修订位>
```

上游发 v2.0.2 → 本仓库 `v2.0.2.00`；上游不动、本仓库修 bug → `.01`、`.02`……上限 `.99`。
修订位固定两位，避免网页按字符串排序时 `.10` 排到 `.9` 上面；只在本仓库有意义。
到 `.99` 不允许再加第三位，必须升上游版本。规则实现在 `tools/version_rule.py`。

当前：**v2.0.6.03**（上游基线 coco-ww v2.0.6，2026-12-21 同步）。完整历史见 [CHANGELOG.md](CHANGELOG.md)。

## 协议与致谢

- 上游：[coco-ww](https://github.com/wk321425/coco-ww)（AGPL-3.0），派生自 [ok-ww](https://github.com/ok-oldking/ok-wuthering-waves)；
- 框架：[ok-script](https://github.com/ok-oldking/ok-script)（Apache-2.0 + Commons Clause 及附加条款，见 `ok/LICENSE.txt`）；
- 运行层处理：参考 [luisy686/OKWW-GB](https://github.com/luisy686/OKWW-GB)，本仓库只做移植与运行时补丁；
- 队伍工坊：coco-ww 原版实现，数据仓库 [coco-ww-char-code](https://github.com/wk321425/coco-ww-char-code)；
- 识图模板、角色头像等游戏素材版权归库洛游戏所有。

完整组件来源与修改记录见 **[NOTICE.md](NOTICE.md)**，协议见 **[LICENSE.txt](LICENSE.txt)**。

## 反馈与更新

- **下载**：整包只在 [Releases](https://github.com/Moore-king/coco-ww-GB/releases) 发布，没有其他下载渠道；软件内有自动更新（见上文「更新策略」，从本项目仓库 / CNB / AtomGit 拉）。**项目已停更，不再有新版本。**
- **反馈问题**：本仓库 **不查看 Issue/PR、不接受 PR**；请到 [OKWW-GB](https://github.com/Moore-king/OKWW-GB/issues) 或 [ok_coco_battle](https://github.com/Moore-king/ok_coco_battle/issues) 反馈。
- **更新日志**：[CHANGELOG.md](CHANGELOG.md)，每个版本改了什么、版本号怎么排都在里面。
- **上游动向**：本仓库不再同步上游；引擎侧跟随 [wk321425/coco-ww](https://github.com/wk321425/coco-ww) 的更新转由 ok_coco_battle 插件承接。

## 免责声明

本软件是外部辅助工具，只通过模拟键鼠操作与游戏交互，不修改游戏文件。开源、免费，**如果你是花钱买到的，请立即退款**。

根据《鸣潮》公平运营声明，使用宏脚本、自动挂机等第三方工具可能被扣除收益、冻结或永久封禁账号。**使用即表示你已知晓并自担风险（包括封号）**。因使用本软件产生的任何问题，与本项目及开发者无关。
