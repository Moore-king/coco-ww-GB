<div align="center">
  <img src="docs/banner.png" width="100%" alt="coco-ww-GB"/>
  <p>
    <img alt="platform" src="https://img.shields.io/badge/platform-Windows-blue">
    <img alt="license" src="https://img.shields.io/badge/license-AGPL--3.0-green">
    <img alt="upstream" src="https://img.shields.io/badge/upstream-coco--ww%20v2.0.2-orange">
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

## 这是什么

本仓库不是从零写的工具，而是 [wk321425/coco-ww](https://github.com/wk321425/coco-ww) 的**本地维护分支**。

- 游戏逻辑、角色代码、队伍工坊、跑轴记录**与上游 v2.0.2 一致**（`config.py` 只改了版本号和下载链接）；
- 额外加一层 `stealthfw` 隐蔽处理，让程序在进程、窗口、输入、日志、磁盘痕迹上不像原版；
- 加了一个启动器，负责提权、核对影子运行时、跑 12 项预检，再从影子宿主拉起主程序；
- **关闭了在线更新**：这是 fork，上游更新会把隐蔽层覆盖掉，只走手动整包。

上游 coco-ww 是基于 [ok-ww](https://github.com/ok-oldking/ok-wuthering-waves) v3.8.0 裁剪的鸣潮自动战斗程序，框架是 [ok-script](https://ok-script.com)。它只做「自动战斗」和「刷 4C 声骸」；队伍工坊读 [coco-ww-char-code](https://github.com/wk321425/coco-ww-char-code)，**不需要装任何工坊插件**。

## 能做什么

- **自动战斗**：战斗页开关一开，识别到战斗就按轴切人放技能；也可以走到怪面前按 F 由程序接手。
- **刷 4C 声骸**：自动传送、开打、领奖励、重复。
- **队伍工坊**：在线浏览/导入社区配队，按角色改轴，同一支队伍可存多份代码。
- **跑轴记录与复盘**：记录每局的切人、按键、读屏时间线，卡住或打慢了能回看。
- **自动打本**：填角色和命座，给深塔/矩阵/海墟推荐配队并一键编队。

这些功能全部来自上游 coco-ww，本仓库只负责隐蔽层和打包；功能建议请到上游反馈。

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
| 启动方式 | `pythonw.exe main.py` | `启动 coco-ww (隐蔽模式).bat`（自动提权 + 预检） |
| 进程 / 窗口 / 输入 | 原样 | 影子运行时、中性进程名、标题伪装、syscall 输入 |
| 日志 | `logs/ok-script.log` | 随机文件名 + 逐行脱敏（产品名、用户目录、安装路径） |
| 在线更新 | 软件内增量更新 | **关闭**：「关于」页不再有检查/降级入口 |
| 安装包 | 只有 v2.0.0 发过整包 | 每个版本手动发整包 + `.sha256` |

## 隐蔽层做了什么

- **影子运行时**：在 `%LOCALAPPDATA%` 下由 seed 派生随机目录，用目录联接启动；整包改名/搬家后启动器自动改指。
- **进程身份**：清理命令行、环境变量、当前目录，隐藏 python 模块链表，线程名中性化。
- **窗口**：伪装标题；窗口巡检默认**关闭**（它会反复改窗口样式，导致主窗 3~5 秒后被关掉）。
- **输入**：PostMessage 走自建 syscall 存根，绕用户态钩子。
- **采集**：抓帧顺序按 WGC → WGC_HDR → BitBlt 重排，加微小抖动。
- **痕迹**：日志脱敏、关闭 OpenVINO 遥测、不自动写桌面/开始菜单快捷方式、退出时 DeleteDC 超时兜底。

**做不到的**（用户态改不了，别当万能）：内核镜像加载回调、内存字符串、服务端行为统计、磁盘上的模板与目录结构。隐蔽层只降低被扫描到的概率，**不保证不封号**。

## 下载与安装

1. 到本仓库 [Releases](https://github.com/Moore-king/coco-ww-GB/releases) 下载最新 `coco-ww-GB_vX.Y.Z_share.zip`（自带 Python 3.12，不用另装）。
2. 解压到**纯英文路径**（如 `D:\coco-ww-GB`），不要放中文目录或 OneDrive。
3. 双击 `启动 coco-ww (隐蔽模式).bat`，UAC 点「是」。
4. 首次约 10~20 秒：建/核对影子运行时 → 12 项预检 → 拉起主窗口。黑窗口跑完会自己关，属正常。
5. 详细步骤、常见问题、卸载方法见包内 **`首次使用.txt`**。

> 发行包根目录**只保留这一个启动器**；「原版启动」「调试启动」两个 bat 只在源码仓库保留，避免误点绕过隐蔽层。

## 启动器参数

| 参数 | 作用 |
|---|---|
| `-SkipCheck` | 跳过 12 项预检，启动快几秒 |
| `-Yes` | 预检有红项也照常启动 |
| `-NoLaunch` | 只部署/预检，不启动 |
| `-Restore` | 摘掉影子链接，回原版启动方式 |
| `-Restore -Purge` | 连 `stealthfw/` 与 `stealth.json` 一起删除 |

原版启动方式（不加载隐蔽层）：

```powershell
启动 coco-ww (隐蔽模式).bat -Restore
python\pythonw.exe -X utf8 main.py
```

## 更新策略

- 启动**不联网**检查更新；「关于」页不再有「应用更新」卡片（没有版本列表、没有检查/降级按钮）。
- 原因：上游的增量更新会覆盖 `config.py` 等文件，把 fork 和隐蔽层冲掉。
- 换新版：退出程序 → 下载新整包 → 解压到新目录 → 把旧包 `configs\` 拷过去 → 双击新包启动器。

## 还原 / 卸载

- 临时回原版：`启动 coco-ww (隐蔽模式).bat -Restore`，再跑 `python\pythonw.exe -X utf8 main.py`。
- 彻底卸载：退出程序（含托盘）→ 删除整个文件夹 → 再删 `%LOCALAPPDATA%` 下由 seed 派生的影子目录（`stealth_shadow.txt` 第一行写着路径）。
- 影子目录只是几个目录联接 + 宿主程序，不占空间；不删也不影响，但换路径重装时建议删一次。

## 常见问题

- **黑窗口一闪就没**：跑完 12 项后自动关，属正常；若预检失败，窗口会停住并打印原因。
- **主窗口自己消失 / 关不掉**：v2.0.2.1 已修（窗口巡检会 3~5 秒后关掉 Qt 主窗）。旧包请换新。
- **标题叫 Desk Assistant、日志叫 runtime-xxxx.log**：伪装名，正常。想换一套：删 `stealth.json` 里的 `seed` 再启动。
- **杀软删文件**：把整个文件夹加进排除项。隐蔽层会改进程名、写 `%LOCALAPPDATA%`、建目录联接，容易被误报。
- **游戏里按键没反应**：确认用隐蔽模式 bat 启动（自带提权），游戏窗口不要最小化。

## 仓库结构（本 fork 新增部分）

```
coco-ww-GB/
├── 启动 coco-ww (隐蔽模式).bat   # 发行包唯一入口
├── 启动 coco-ww.bat              # 原版入口（仅源码）
├── 调试启动(带控制台).bat        # 排查用（仅源码）
├── stealthfw/                    # 隐蔽层
├── stealth_main.py               # 隐蔽层入口
├── stealth_run.ps1               # 启动编排
├── stealth.json                  # 隐蔽层开关（本机 seed 不入库）
├── tools/build_share_zip.py      # 打包
├── tools/publish_release.py      # 发布 Release
├── 首次使用.txt / NOTICE.md / CHANGELOG.md
└── docs/                         # 开发记录、打包清单、已知问题
```

游戏代码在 `ok/`（框架）、`src/`（业务）、`configs/`（配置与内置配队），与上游一致。

## 构建发行包

```powershell
python tools\build_share_zip.py     # → dist\coco-ww-GB_v<版本>_share.zip
certutil -hashfile dist\coco-ww-GB_v<版本>_share.zip SHA256 > dist\coco-ww-GB_v<版本>_share.zip.sha256
python tools\publish_release.py --insecure
```

打包以 `git ls-files` 为白名单，另加 `python/` 运行时；剔除日志、缓存、截图、`__pycache__`、本机影子文件；`stealth.json` 去 seed；默认关闭自动快捷方式。

## 版本号规则

```
coco-ww-GB 版本 = <上游 coco-ww 版本>.<修订位>
```

上游发 v2.0.2 → 本仓库 `v2.0.2.0`；上游不动、本仓库修 bug → `.1`、`.2`……修订位只在本仓库有意义。

## 协议与致谢

- 上游：[coco-ww](https://github.com/wk321425/coco-ww)（AGPL-3.0），派生自 [ok-ww](https://github.com/ok-oldking/ok-wuthering-waves)；
- 框架：[ok-script](https://github.com/ok-oldking/ok-script)（Apache-2.0 + Commons Clause 及附加条款，见 `ok/LICENSE.txt`）；
- 隐蔽层：来自 [luisy686/OKWW-GB](https://github.com/luisy686/OKWW-GB)（原作者未声明许可证），本仓库只做移植与运行时补丁；
- 队伍工坊：coco-ww 原版实现，数据仓库 [coco-ww-char-code](https://github.com/wk321425/coco-ww-char-code)；
- 识图模板、角色头像等游戏素材版权归库洛游戏所有。

完整组件来源与修改记录见 **[NOTICE.md](NOTICE.md)**，协议见 **[LICENSE.txt](LICENSE.txt)**。

## 反馈与更新

- **下载**：只在 [Releases](https://github.com/Moore-king/coco-ww-GB/releases) 发布整包；没有自动更新，也没有其他下载渠道。
- **反馈问题**：[提 Issue](https://github.com/Moore-king/coco-ww-GB/issues/new/choose)，请附上：版本号（窗口标题最后一段）、复现步骤、`logs\` 下最新日志；任务报错再加跑轴记录导出的反馈包。
- **更新日志**：[CHANGELOG.md](CHANGELOG.md)，每个版本改了什么、版本号怎么排都在里面。
- **上游动向**：[wk321425/coco-ww](https://github.com/wk321425/coco-ww) 发新版后，本仓库按它的文件清单手动同步，不跟随自动更新。

## 免责声明

本软件是外部辅助工具，只通过模拟键鼠操作与游戏交互，不修改游戏文件。开源、免费，**如果你是花钱买到的，请立即退款**。

根据《鸣潮》公平运营声明，使用宏脚本、自动挂机等第三方工具可能被扣除收益、冻结或永久封禁账号。**使用即表示你已知晓并自担风险（包括封号）**。因使用本软件产生的任何问题，与本项目及开发者无关。
