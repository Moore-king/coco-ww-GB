# 发行包里有什么

由 `tools/build_share_zip.py` 生成：`dist/coco-ww-GB_v<版本>_share.zip`。

## 收录

- 根目录源码与资源：`main.py`、`config.py`、`ok/`、`src/`、`i18n/`、`assets/`、
  `icons/`、`pyappify/`、`configs/`（仅 git 跟踪的默认配置与内置配队）、
  `tests/`、`docs/角色操作笔记.md`、`requirements.txt`
- `python/` 整个 CPython 3.12 运行时（约 590 MB，压缩后仍占大头）
- 隐蔽层：`stealthfw/`、`stealth_main.py`、`stealth_run.ps1`、`stealth.json`、
  `启动 coco-ww (隐蔽模式).bat`
- 调试脚本 `main_debug.py`（只是脚本，不是可双击的启动器；包里根目录唯一的 bat 是隐蔽模式那个）
- `启动 coco-ww.bat` 与 `调试启动(带控制台).bat` **不进包**（源码仓库保留），防止误点绕过隐蔽层或暴露调试控制台
- 文档：`README.md`、`CHANGELOG.md`、`NOTICE.md`、`LICENSE.txt`、`首次使用.txt`

## 剔除

| 内容 | 原因 |
|---|---|
| `logs/`、`cache/`、`screenshots/`、`__pycache__/`、`*.pyc` | 运行产物 |
| `stealth_shadow.txt`、`stealth_launch.cmd`、`stealth_build.log` | 本机生成，对方首次启动自动重建 |
| `stealth.json` 的 `seed` | 让对方派生自己的一套中性名与影子目录 |
| `configs/` 里本机状态（`main_window.json`、`devices.json`、`_ok.json`、
  `tasks_page.json`、`log_window.json`、`Notification.json`、`EndgameTab.json`、
  `custom_team_variants/` 等） | 别人的窗口位置、设备、队伍存档，无意义 |
| `configs/鸣潮动作数据汇总.xlsx`、`team_backup/` | 本机做轴参考与备份，不公开 |
| `.git/`、`.github/`、`.workbuddy/`、`dist/`、`tools/` | 开发用，不随包分发 |
| `python/**/__pycache__`、`*.pyc` | 运行时编译缓存 |

## 包内改动（相对本机目录）

1. `stealth.json` 去掉 `seed`；
2. `configs/Basic Options.json` 把「Create Start Menu Shortcut / Create Desktop
   Shortcut」改成 `false`（入口统一走启动 bat）；
3. 不包含任何本机日志、影子状态、界面窗口位置。

## 自检口径

解压后第一次双击启动 bat，应看到 12 项预检全绿（提权运行时）。发行包本身可用
`zipfile.testzip()` 与 `.sha256` 双重校验。
