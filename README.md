# 每日签到脚本集

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB) ![Node](https://img.shields.io/badge/Node.js-22%2B-43853D) [![呆呆面板](https://img.shields.io/badge/呆呆面板-DaiDai-5263DF)](docs/daidai.md) ![青龙](https://img.shields.io/badge/青龙-定时任务-087B75)

为呆呆面板、青龙面板和本地运行整理的签到、积分查询与通知脚本。支持多账号的脚本只需建立一个任务。详见[配置与迁移](docs/tasks.md)和[更新记录](CHANGELOG.md)。

[呆呆面板部署](docs/daidai.md) · [全部任务与变量](docs/tasks.md) · [配置模板](.env.example) · [安全说明](SECURITY.md) · [贡献指南](CONTRIBUTING.md) · [来源与许可](NOTICE.md)

## 从一个任务开始

以绿联云社区为例，先在面板的依赖管理中安装 Python 依赖 `requests`，再添加环境变量 `UGNAS_COOKIE`。填写自己登录后的 Cookie 值，省略 `Cookie:` 前缀。呆呆面板请在同一条变量里填写多个账号，用换行或 `&&` 分隔。

| 面板设置 | 填写内容 |
| --- | --- |
| 任务名称 | 绿联云社区签到 |
| 任务命令 | `task checkin/ugnas_checkin.py` |
| 定时规则 | `40 10 * * *`，按面板时区每天 10:40 运行 |

以上路径以仓库根目录为准。面板订阅若生成了额外目录，请在路径前加上该目录。先手动运行一次，确认显示“签到成功”或“今日已签到”后再启用定时。

## 所有脚本

下面列出仓库中的全部 Python 和 JavaScript 文件。面板中用 `task <脚本路径>` 运行入口；本地 Python 用 `python <脚本路径>`，Node.js 用 `node <脚本路径>`。路径均相对于仓库根目录。通知、工具和什么值得买的内部模块列在最后，不需要单独添加定时任务。

### Python 任务入口

| 脚本 | 用途 |
| --- | --- |
| [checkin/ugnas_checkin.py](checkin/ugnas_checkin.py) | 绿联云社区签到，支持多账号。 |
| [checkin/baiduwangpan.py](checkin/baiduwangpan.py) | 百度网盘签到、成长值与可自动完成的日常任务，支持多账号。 |
| [checkin/chatglm.py](checkin/chatglm.py) | ChatGLM 每日签到与令牌刷新。 |
| [checkin/ima.py](checkin/ima.py) | ima 每日签到。 |
| [checkin/qqmusic_checkin.py](checkin/qqmusic_checkin.py) | QQ 音乐签到及可选日常任务，支持多账号。 |
| [checkin/workbuddy_daily.py](checkin/workbuddy_daily.py) | WorkBuddy 综合签到任务，支持多账号。 |
| [QinglongScripts/Tieba.py](QinglongScripts/Tieba.py) | 百度贴吧关注贴吧签到，支持多账号。 |
| [QinglongScripts/Bilibili.py](QinglongScripts/Bilibili.py) | 哔哩哔哩签到与可选投币。 |
| [QinglongScripts/EpicFreeGames.py](QinglongScripts/EpicFreeGames.py) | 查询并推送 Epic 免费游戏信息。 |
| [custom/modelscope_daily.py](custom/modelscope_daily.py) | 魔搭社区每日任务，支持国内站和国际站账号。 |
| [custom/daily_summary.py](custom/daily_summary.py) | 汇总呆呆面板当天启用任务的运行状态并推送通知。 |

### JavaScript 任务入口

| 脚本 | 用途 |
| --- | --- |
| [checkin/dumate.js](checkin/dumate.js) | 百度搭子 DuMate 签到，支持多个账号。 |
| [checkin/minimax_cn.js](checkin/minimax_cn.js) | MiniMax 国内站每日签到。 |
| [checkin/qoder.js](checkin/qoder.js) | Qoder 每日积分领取，支持多个账号。 |
| [checkin/teleagent_cn.js](checkin/teleagent_cn.js) | TeleAgent 国内站签到。 |
| [checkin/trae_cn.js](checkin/trae_cn.js) | Trae 国内站签到。 |
| [checkin/workbuddy_ai.js](checkin/workbuddy_ai.js) | WorkBuddy 国际站签到。 |
| [checkin/workbuddy_cn.js](checkin/workbuddy_cn.js) | WorkBuddy 国内站签到。 |
| [checkin/smzdm/smzdm_all.js](checkin/smzdm/smzdm_all.js) | 什么值得买组合任务：依次执行签到、抽奖和每日任务。 |
| [checkin/smzdm/smzdm_checkin.js](checkin/smzdm/smzdm_checkin.js) | 什么值得买签到单项任务。 |
| [checkin/smzdm/smzdm_lottery.js](checkin/smzdm/smzdm_lottery.js) | 什么值得买抽奖单项任务。 |
| [checkin/smzdm/smzdm_task.js](checkin/smzdm/smzdm_task.js) | 什么值得买每日任务单项入口。 |

### 辅助脚本与模块

| 脚本 | 用途 |
| --- | --- |
| [QinglongScripts/notifier.py](QinglongScripts/notifier.py) | 青龙任务通知模块，由同目录任务调用。 |
| [QinglongScripts/utils.py](QinglongScripts/utils.py) | 青龙任务通用工具，由同目录任务调用。 |
| [custom/notifier.py](custom/notifier.py) | 自定义任务通知模块。 |
| [custom/utils.py](custom/utils.py) | 自定义任务通用工具。 |
| [checkin/smzdm/bot.js](checkin/smzdm/bot.js) | 什么值得买任务的内部接口模块。 |
| [checkin/smzdm/env.js](checkin/smzdm/env.js) | 什么值得买环境配置读取模块。 |
| [checkin/smzdm/library_task.js](checkin/smzdm/library_task.js) | 什么值得买任务接口与任务处理模块。 |
| [checkin/smzdm/sendNotify.js](checkin/smzdm/sendNotify.js) | 什么值得买系列通知模块。 |

各入口的环境变量、依赖和多账号格式见[任务与配置速查](docs/tasks.md)。

## 本地运行

建议环境为 Python 3.11+ 或 Node.js 22+。只安装所选任务的依赖即可。以下示例假设已在当前终端设置相应环境变量。

```sh
git clone https://github.com/yuri95162/checkin-scripts.git
cd checkin-scripts
python -m pip install -r requirements.txt
python checkin/ugnas_checkin.py
```

大部分独立 JavaScript 脚本只用 Node 内置模块。例如设置好 `CHECKIN_DUMATE` 后执行 `node checkin/dumate.js`。什么值得买系列请在仓库根目录运行 `npm ci --ignore-scripts`。

> [!IMPORTANT]
> WorkBuddy 综合任务与分站脚本可能重叠，什么值得买组合任务包含三个单项。请按需启用，避免同一账号重复执行。部分扩展任务会投币、修改资料、产生互动或消耗额度，运行前请核对脚本选项。

## 使用和维护

脚本不会统一自动加载 `.env`。只在面板或本地环境配置个人凭据，提交问题时请删除敏感信息。各平台接口可能变动，静态检查通过不代表在线签到成功。

原创部分采用 [MIT](LICENSE) 许可。第三方组件和来源待核实的文件详见[授权范围](NOTICE.md)。
