# 任务与配置速查

路径相对于仓库根目录。表中列出主要变量，完整字段见 [配置模板](../.env.example) 和对应脚本。每个服务只添加一个任务；同一服务的多个账号在该任务对应的一个环境变量里配置。JSON 变量请将整个对象或数组作为单个值粘贴到面板，去掉外层单引号，保留内部双引号。空值仅用于示意，请勿把整份模板作为全局配置导入。

## 社区与网盘

| 入口 | 主要变量 | 说明 |
| --- | --- | --- |
| [绿联云](../checkin/ugnas_checkin.py) | `UGNAS_COOKIE` | 多账号用换行或 `&&` 分隔 |
| [百度网盘](../checkin/baiduwangpan.py) | `BAIDU_COOKIE`、`BAIDU_TASK_SIGN_SALT` | 多个 Cookie 放在同一变量内，每行一个账号 |
| [百度贴吧](../QinglongScripts/Tieba.py) | `TIEBA_COOKIE` | 多个 Cookie 放在同一变量内，每行一个账号；签名参数见模板 |

## AI 与开发工具

| 入口 | 主要变量 | 说明 |
| --- | --- | --- |
| [ChatGLM](../checkin/chatglm.py) | `CHATGLM_TOKEN`、`CHATGLM_REFRESH_TOKEN`、`CHECKIN_CHATGLM_SIGN_SECRET` | 刷新缓存保存在本机 |
| [ima](../checkin/ima.py) | `IMA_UID`、`IMA_GUID`、`IMA_REFRESH_TOKEN` | 账号类型见脚本 |
| [百度搭子 DuMate](../checkin/dumate.js) | `CHECKIN_DUMATE` | 一个 JSON 数组，每个账号一个对象，可用 `name` 标注账号 |
| [MiniMax](../checkin/minimax_cn.js) | `CHECKIN_MINIMAX_CN` | JSON |
| [Qoder](../checkin/qoder.js) | `CHECKIN_QODER` | 一个 JSON 数组，每个账号一个对象，可用 `name` 标注账号 |
| [TeleAgent](../checkin/teleagent_cn.js) | `CHECKIN_TELEAGENT_CN` | JSON |
| [Trae](../checkin/trae_cn.js) | `CHECKIN_TRAE_CN` | JSON，设备密钥仅保存在个人环境 |
| WorkBuddy [国际版](../checkin/workbuddy_ai.js) · [国内版](../checkin/workbuddy_cn.js) | `CHECKIN_WORKBUDDY_AI`、`CHECKIN_WORKBUDDY_CN` | 按站点选择 JSON |
| [WorkBuddy 综合任务](../checkin/workbuddy_daily.py) | `WORKBUDDY_REFRESH_TOKEN` | 每行一个账号。先确认任务范围与额度，避免和上面两个入口重复 |
| [魔搭](../custom/modelscope_daily.py) | `MODELSCOPE_CN_TOKENS`、`MODELSCOPE_INTL_TOKENS` | 每行一个账号。建议首次使用 `--no-tasks` 关闭额外任务 |

## 内容与福利

| 入口 | 主要变量 | 说明 |
| --- | --- | --- |
| [QQ 音乐](../checkin/qqmusic_checkin.py) | `QQMUSIC_CK` | 小程序任务另填 `QQMUSIC_MINA_APPID`，多账号换行，模块由 `QQMUSIC_MODULES` 控制 |
| [哔哩哔哩](../QinglongScripts/Bilibili.py) | `BILIBILI_COOKIE` | `BILIBILI_COIN_NUM=0` 关闭投币 |
| [Epic 限免信息](../QinglongScripts/EpicFreeGames.py) | `EPIC_LOCALE`、`EPIC_COUNTRY` 可选 | 图片处理依赖 Pillow |
| [什么值得买组合任务](../checkin/smzdm/smzdm_all.js) | `SMZDM_COOKIE`、`SMZDM_SK` 及模板中对应的签名参数 | 顺序执行[签到](../checkin/smzdm/smzdm_checkin.js)、[抽奖](../checkin/smzdm/smzdm_lottery.js)、[每日任务](../checkin/smzdm/smzdm_task.js)，也可以只选单项 |

什么值得买使用 CommonJS。保留整个目录，在仓库根目录按需执行以下命令。

```sh
npm install --no-save --package-lock=false got@11 tough-cookie crypto-js tunnel
```

## 辅助文件与汇总

[每日汇总](../custom/daily_summary.py) 使用[呆呆面板](daidai.md)自动注入的 `DAIDAI_API_BASE` 和 `DAIDAI_TOKEN`。若设为 10:50，定时表达式为 `50 10 * * *`。

以下文件由同目录脚本调用，无需添加定时任务。

- [青龙通知](../QinglongScripts/notifier.py) 与 [工具](../QinglongScripts/utils.py)
- [自定义通知](../custom/notifier.py) 与 [工具](../custom/utils.py)
- 什么值得买的 [bot](../checkin/smzdm/bot.js)、[env](../checkin/smzdm/env.js)、[任务库](../checkin/smzdm/library_task.js) 和 [通知](../checkin/smzdm/sendNotify.js)

## 排查顺序

1. 找不到文件时，先看面板实际拉取目录，检查大小写和相对路径。
2. 提示缺变量时，核对变量作用范围、编号和 JSON 格式。不要打印完整环境变量。
3. 遇到登录过期时，用自己的账号重新登录，并更新面板里的相应凭据。
4. 遇到限流时暂停重试，检查组合任务、单项任务与多个定时计划是否重复。

## 多账号配置

百度网盘和贴吧使用单个环境变量承载多个账号 Cookie，每行一个 Cookie。DuMate 和 Qoder 使用 JSON 数组，字段结构可直接参考[配置模板](../.env.example)。每个服务只建立一个定时任务，脚本会依次处理数组中的账号，并在日志里显示账号名称或序号。

例如，DuMate 的配置形状如下；请在面板中替换为自己的账号值：

```json
[
  {"name":"主账号","cookie":"","csrf":"","pcVersion":"1.0.104","brand":"DuMate","brandVersion":"1.0.104","deviceVersion":"Windows 10"},
  {"name":"备用账号","cookie":"","csrf":"","pcVersion":"1.0.104","brand":"DuMate","brandVersion":"1.0.104","deviceVersion":"Windows 10"}
]
```

从旧版升级时，DuMate 仍会读取 `CHECKIN_DUMATE_2` / `_3`，Qoder 仍会读取 `CHECKIN_QODER_2` / `_3`；后续可把这些账号迁移到新的数组变量。
