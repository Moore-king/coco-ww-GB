# 仓库与发行包的边界

> **项目状态（2026-12-24）**：coco-ww-GB 已停更，本文档仅作历史存档；
> 后续请使用 OKWW-GB + [ok_coco_battle](https://github.com/Moore-king/ok_coco_battle) 插件。

两条产物的用途不同，收录规则也不同。**改完文件先看这张表，再决定它该进哪边。**

## 一、Git 仓库（github.com/Moore-king/coco-ww-GB）

用途：源码、开发记录、发布工具、问题反馈入口。

| 收录 | 说明 |
|---|---|
| `ok/` `src/` `i18n/` `assets/` `icons/` `pyappify/` | 应用源码与资源 |
| `configs/` | 默认配置、内置配队（**不含**本机窗口/设备/存档状态） |
| `stealthfw/` `stealth_main.py` `stealth_run.ps1` `stealth.json` | 启动与运行时处理源码 |
| `tools/` | 打包、发布、压测等开发工具 |
| `tests/` | 单元测试（CI 用） |
| `docs/` | 开发记录、打包清单、已知问题、发布说明 |
| `README.md` `CHANGELOG.md` `NOTICE.md` `LICENSE.txt` `首次使用.txt` | 文档 |
| `.github/ISSUE_TEMPLATE/`、`.github/workflows/test.yml` | 反馈表单、测试 CI |

| 不收录（已在 .gitignore） | 原因 |
|---|---|
| `python/` | 592 MB 运行时，重建用 `requirements.txt` |
| `logs/` `cache/` `screenshots/` | 运行产物 |
| `dist/` | 发行包输出 |
| `stealth_shadow.txt` `stealth_launch.cmd` `stealth_build.log` | 本机生成 |
| `configs/main_window.json` `devices.json` `_ok.json` `tasks_page.json` `log_window.json` `Notification.json` `EndgameTab.json` `custom_team_variants/` | 本机状态与存档 |
| `configs/鸣潮动作数据汇总.xlsx` `team_backup/` | 本机做轴资料与备份 |
| `.workbuddy/` | 会话工作记录，不属于项目 |
| `__pycache__/` `*.pyc` | 编译缓存 |
| `stealth.json` 的 `seed` | 每台机器自己的中性名，用 `skip-worktree` 保护 |

## 二、发行包（`dist/coco-ww-GB_v<版本>_share.zip`）

用途：给使用者直接解压运行。**只放运行必需 + 面向用户的文档。**

| 收录 | 说明 |
|---|---|
| `python/` 整目录 | 自带 CPython 3.12 运行时 |
| `ok/` `src/` `i18n/` `assets/` `icons/` `pyappify/` `config.py` `main.py` | 应用本体 |
| `configs/` 的默认配置与内置配队 | 不含本机状态 |
| `stealthfw/` `stealth_main.py` `stealth_run.ps1` `stealth.json`（去 seed） | 启动与运行时处理 |
| `启动 coco-ww (隐蔽模式).bat` | **根目录唯一的启动器** |
| `README.md` `首次使用.txt` `NOTICE.md` `CHANGELOG.md` `LICENSE.txt` `requirements.txt` | 用户文档 |

| 剔除 | 原因 |
|---|---|
| `启动 coco-ww.bat`、`调试启动(带控制台).bat` | 会绕过启动器 / 暴露调试控制台，源码保留即可 |
| `main_debug.py` `tests/` `tools/` `docs/DEVLOG.md` `docs/PACKAGE.md` `docs/KNOWN-ISSUES.md` `docs/release-notes/` | 开发用，不面向使用者 |
| `.github/` `.git*` `.workbuddy/` `dist/` | 仓库/开发元数据 |
| `logs/` `cache/` `screenshots/` `__pycache__/` `*.pyc` | 运行产物与缓存 |
| `stealth_shadow.txt` `stealth_launch.cmd` `stealth_build.log` | 本机生成，对方首次启动重建 |
| `configs/` 里本机状态（窗口位置、设备、存档、通知等） | 对别人无意义 |
| `stealth.json` 的 `seed` | 让对方派生自己的一套 |
| 桌面/开始菜单快捷方式（`Basic Options.json` 默认关闭） | 统一走启动 bat |

## 三、怎么保证不搞混

```powershell
python tools\build_share_zip.py      # 按上面规则生成包
python tools\check_release_ready.py  # 发布前自检：仓库/包/版本/校验全查
```

`build_share_zip.py` 以 `git ls-files` 为白名单，所以**没被仓库跟踪的文件不会进包**；
再叠加排除表，保证开发文件、本机状态、seed 都不会漏进去。

`check_release_ready.py` 会把以下项目逐条验证，任何一条不过就以非 0 退出：

1. 工作区干净，没有未提交改动；
2. `config.py` 版本、CHANGELOG 当前版本、`docs/release-notes/<版本>.md` 三者一致；
3. 仓库没有误跟踪 `python/`、日志、缓存、`dist/`、本机状态、seed、影子文件；
4. 发行包存在，且与 `.sha256` 内容一致；
5. 包内：有 `python/python.exe`、根目录只有 1 个 bat、有 `首次使用.txt`/`NOTICE.md`/`LICENSE.txt`；
6. 包内**没有** `tests/`、`tools/`、`main_debug.py`、开发文档、`__pycache__`、日志、seed、影子文件；
7. 发布说明不含开发内部词（如 `窗口巡检`、`补装源`、`stealthfw` 等）。
