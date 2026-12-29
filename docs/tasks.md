# 任务与配置速查

路径相对于仓库根目录。表中列出主要变量，完整字段见 [配置模板](../.env.example) 和对应脚本。表格中的多个独立变量要分别添加。JSON 变量请将整个对象作为单个值粘贴到面板，去掉外层单引号，保留内部双引号。空值仅用于示意，请勿把整份模板作为全局配置导入。

## 社区与网盘

| 入口 | 主要变量 | 说明 |
| --- | --- | --- |
| [绿联云](../checkin/ugnas_checkin.py) | `UGNAS_COOKIE` | 多账号用换行或 `&&` 分隔 |
| [百度网盘 1](../checkin/baiduwangpan_1.py) · [2](../checkin/baiduwangpan_2.py) | `BAIDU_COOKIE_1` 或 `BAIDU_COOKIE_2` | 同时提供对应编号的 `CHECKIN_BAIDUWANGPAN_1_TASK_SIGN_SALT` 或 `CHECKIN_BAIDUWANGPAN_2_TASK_SIGN_SALT` |
| [贴吧](../QinglongScripts/Tieba.py) · [独立账号](../custom/Tieba_account1.py) | `TIEBA_COOKIE` 或 `TIEBA_COOKIE_1` | 另见模板内三个 `CHECKIN_TIEBA_` 参数，保留同目录辅助模块 |

## AI 与开发工具

| 入口 | 主要变量 | 说明 |
| --- | --- | --- |
| [ChatGLM](../checkin/chatglm.py) | `CHATGLM_TOKEN`、`CHATGLM_REFRESH_TOKEN`、`CHECKIN_CHATGLM_SIGN_SECRET` | 刷新缓存保存在本机 |
| [ima](../checkin/ima.py) | `IMA_UID`、`IMA_GUID`、`IMA_REFRESH_TOKEN` | 账号类型见脚本 |
| [搭子](../checkin/dumate.js) · [2](../checkin/dumate_2.js) · [3](../checkin/dumate_3.js) | `CHECKIN_DUMATE`、`CHECKIN_DUMATE_2`、`CHECKIN_DUMATE_3` | 每个入口对应一个 JSON 对象 |
| [MiniMax](../checkin/minimax_cn.js) | `CHECKIN_MINIMAX_CN` | JSON |
| [Qoder 2](../checkin/qoder_2.js) · [3](../checkin/qoder_3.js) | `CHECKIN_QODER_2`、`CHECKIN_QODER_3` | 分别配置 JSON |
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
