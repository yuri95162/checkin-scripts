# 自动签到脚本集 · WorkBuddy 与 AI 日常任务

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB) ![Node](https://img.shields.io/badge/Node.js-22%2B-43853D) ![WorkBuddy](https://img.shields.io/badge/WorkBuddy-日常任务-4A6CF7) ![AI 日常任务](https://img.shields.io/badge/AI-日常任务%20%26%20签到-8B5CF6) ![自动签到](https://img.shields.io/badge/每日签到-自动签到-10B981) [![呆呆面板](https://img.shields.io/badge/呆呆面板-DaiDai-5263DF)](docs/daidai.md) ![青龙](https://img.shields.io/badge/青龙-定时任务-087B75)

一套面向 **WorkBuddy**、AI 工具与常用生活服务的 **每日签到、积分领取与日常任务** 自动化脚本，适配 **呆呆面板**、**青龙面板**，也支持本地定时运行。

- **WorkBuddy 与 AI 场景**：WorkBuddy 综合任务（国际版 / 国内版，支持多账号）、WPS 每日任务、Trae、MiniMax、ChatGLM、TeleAgent、ModelScope 等。
- **常用服务签到**：百度网盘、百度贴吧、百度搭子、QQ 音乐、哔哩哔哩、顺丰速运、雨云、海底捞、永辉生活、什么值得买、绿联云社区等。
- **省心维护**：一个服务只需建立一个定时任务，支持多账号、结果自动推送与失败退出码；提供环境变量模板、订阅部署与每日汇总脚本。

> 正在找 **WorkBuddy 自动签到**、**AI 日常任务脚本**、**每日自动签到**、**青龙面板 / 呆呆面板脚本**？可以先看[任务与配置速查](docs/tasks.md)与[呆呆面板部署](docs/daidai.md)，更新内容见[更新记录](CHANGELOG.md)。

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

| 脚本 | 用途 | 主要变量 |
| --- | --- | --- |
| [checkin/ugnas_checkin.py](checkin/ugnas_checkin.py) | 绿联云社区签到，支持多账号。 | `UGNAS_COOKIE` |
| [checkin/baiduwangpan.py](checkin/baiduwangpan.py) | 百度网盘签到、成长值与可自动完成的日常任务，支持多账号。 | `BAIDU_COOKIE`<br>`BAIDU_TASK_SIGN_SALT` |
| [checkin/chatglm.py](checkin/chatglm.py) | ChatGLM 每日签到与令牌刷新。 | `CHATGLM_TOKEN`<br>`CHATGLM_REFRESH_TOKEN`<br>`CHECKIN_CHATGLM_SIGN_SECRET` |
| [checkin/qqmusic_checkin.py](checkin/qqmusic_checkin.py) | QQ 音乐签到及可选日常任务，支持多账号。 | `QQMUSIC_CK`<br>`QQMUSIC_MINA_APPID` |
| [checkin/workbuddy_daily.py](checkin/workbuddy_daily.py) | WorkBuddy 综合签到任务，支持多账号。 | `WORKBUDDY_REFRESH_TOKEN` |
| [QinglongScripts/Tieba.py](QinglongScripts/Tieba.py) | 百度贴吧关注贴吧签到，支持多账号。 | `TIEBA_COOKIE`<br>`CHECKIN_TIEBA_SIGN_KEY` |
| [QinglongScripts/Bilibili.py](QinglongScripts/Bilibili.py) | 哔哩哔哩签到与可选投币。 | `BILIBILI_COOKIE` |
| [QinglongScripts/EpicFreeGames.py](QinglongScripts/EpicFreeGames.py) | 查询并推送 Epic 免费游戏信息。 | `EPIC_LOCALE`<br>`EPIC_COUNTRY` |
| [custom/modelscope_daily.py](custom/modelscope_daily.py) | 魔搭社区每日任务，支持国内站和国际站账号。 | `MODELSCOPE_CN_TOKENS`<br>`MODELSCOPE_INTL_TOKENS` |
| [checkin/haidilao.py](checkin/haidilao.py) | 海底捞小程序每日签到，支持多账号。 | `HDL` |
| [checkin/yonghui.py](checkin/yonghui.py) | 永辉生活每日任务（积分签到、成长值、果园等），支持多账号。 | `YHSH` |
| [checkin/fuliba.py](checkin/fuliba.py) | 福利吧论坛（万能的福利吧）预注册签到，连续签到转正。 | `FULIBA_COOKIE` |
| [checkin/sf_daily.py](checkin/sf_daily.py) | 顺丰速运积分签到与日常任务。 | `SFSY` |
| [checkin/wps_daily.py](checkin/wps_daily.py) | WPS 每日任务、抽奖与积分统计。 | `WPS_TASK_CK` |
| [checkin/rainyun.py](checkin/rainyun.py) | 雨云每日签到，需 Chrome 与 Xvfb 虚拟显示。 | `RAINYUN_USER`<br>`RAINYUN_PASS` |
| [custom/daily_summary.py](custom/daily_summary.py) | 汇总呆呆面板当天启用任务的运行状态并推送通知。 | `DAIDAI_API_BASE`<br>`DAIDAI_TOKEN` |

### JavaScript 任务入口

| 脚本 | 用途 | 主要变量 |
| --- | --- | --- |
| [checkin/dumate.js](checkin/dumate.js) | 百度搭子 DuMate 签到，支持多个账号。 | `CHECKIN_DUMATE` |
| [checkin/minimax_cn.js](checkin/minimax_cn.js) | MiniMax 国内站每日签到。 | `CHECKIN_MINIMAX_CN` |
| [checkin/teleagent_cn.js](checkin/teleagent_cn.js) | TeleAgent 国内站签到。 | `CHECKIN_TELEAGENT_CN` |
| [checkin/trae_cn.js](checkin/trae_cn.js) | Trae 国内站签到。 | `CHECKIN_TRAE_CN` |
| [checkin/workbuddy_ai.js](checkin/workbuddy_ai.js) | WorkBuddy 国际站签到。 | `CHECKIN_WORKBUDDY_AI` |
| [checkin/workbuddy_cn.js](checkin/workbuddy_cn.js) | WorkBuddy 国内站签到。 | `CHECKIN_WORKBUDDY_CN` |
| [checkin/smzdm/smzdm_all.js](checkin/smzdm/smzdm_all.js) | 什么值得买组合任务：依次执行签到、抽奖和每日任务。 | `SMZDM_COOKIE`<br>`CHECKIN_SMZDM_SIGN_KEY` |
| [checkin/smzdm/smzdm_checkin.js](checkin/smzdm/smzdm_checkin.js) | 什么值得买签到单项任务。 | `SMZDM_COOKIE`<br>`CHECKIN_SMZDM_SIGN_KEY` |
| [checkin/smzdm/smzdm_lottery.js](checkin/smzdm/smzdm_lottery.js) | 什么值得买抽奖单项任务。 | `SMZDM_COOKIE`<br>`CHECKIN_SMZDM_SIGN_KEY` |
| [checkin/smzdm/smzdm_task.js](checkin/smzdm/smzdm_task.js) | 什么值得买每日任务单项入口。 | `SMZDM_COOKIE`<br>`CHECKIN_SMZDM_SIGN_KEY` |

完整参数见[任务表](docs/tasks.md)。什么值得买签到及组合任务还需 `CHECKIN_SMZDM_SK_KEY` 和 `CHECKIN_SMZDM_DEVICE_SALT`。

### 辅助脚本与模块

| 脚本 | 用途 |
| --- | --- |
| [QinglongScripts/notifier.py](QinglongScripts/notifier.py) | 青龙任务通知模块，由同目录任务调用。 |
| [QinglongScripts/utils.py](QinglongScripts/utils.py) | 青龙任务通用工具，由同目录任务调用。 |
| [checkin/private-cache.cjs](checkin/private-cache.cjs) | MiniMax、Trae 写入令牌缓存时使用，需保留同目录文件。 |
| [custom/notifier.py](custom/notifier.py) | 自定义任务通知模块。 |
| [custom/utils.py](custom/utils.py) | 自定义任务通用工具。 |
| [checkin/smzdm/bot.js](checkin/smzdm/bot.js) | 什么值得买任务的内部接口模块。 |
| [checkin/smzdm/env.js](checkin/smzdm/env.js) | 什么值得买环境配置读取模块。 |
| [checkin/smzdm/library_task.js](checkin/smzdm/library_task.js) | 什么值得买任务接口与任务处理模块。 |
| [checkin/smzdm/sendNotify.js](checkin/smzdm/sendNotify.js) | 什么值得买系列通知模块。 |
| [checkin/rainyun_run.py](checkin/rainyun_run.py) | 雨云签到的 Xvfb 包装入口；无 Xvfb 时回退无头模式运行。 |
| [checkin/ensure_browser_deps.py](checkin/ensure_browser_deps.py) | Alpine 容器内自检并补装 Xvfb、Chromium、ChromeDriver，可设为面板启动任务。 |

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

## 验证和升级

保留完整仓库目录。custom 下两个兼容模块依赖 QinglongScripts。订阅更新后在仓库根目录重新安装 Python 和 npm 依赖。运行 `python -m unittest discover -s tests` 和 `node --test tests/cache.test.cjs` 进行离线检查。

[Python 离线测试](tests/test_offline.py) 和 [Node.js 离线测试](tests/cache.test.cjs) 无需添加面板任务。

使用自建证书时，将 REQUESTS_CA_BUNDLE 指向受信任的 CA 文件。缓存目录仅授权运行账号访问，Windows 上需设置目录 ACL。已有缓存请同步收紧权限。
