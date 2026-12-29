# 呆呆面板部署指南

[返回首页](../README.md) · [任务与变量](tasks.md) · [面板项目](https://github.com/linzixuanzz/daidai-panel)

## 1. 拉取脚本

在订阅管理中新建 Git 仓库订阅，保存后手动拉取一次。已有订阅直接更新即可。

| 设置 | 建议值 |
| --- | --- |
| 订阅名称 | 每日签到 |
| 仓库地址 | `https://github.com/yuri95162/checkin-scripts.git` |
| 分支 | `main` |
| 目录名（可选） | `checkin-scripts` |

在脚本管理中找到 `ugnas_checkin.py`，记下实际相对路径。保留整个目录结构，避免漏掉同目录依赖。先检查订阅已生成的任务，按需启用，避免重复调度。

## 2. 配置绿联云社区签到

1. 在依赖管理的 Python 分类中安装 `requests`。
2. 新增一条环境变量 `UGNAS_COOKIE`，填入登录后的 Cookie 值，去掉开头的 `Cookie:`。
3. 多个账号放在同一条变量内，用换行或 `&&` 分隔。面板会用单个 `&` 合并同名变量，绿联云脚本无法据此拆分账号。
4. 在定时任务中选择对应脚本，先手动运行并查看日志。成功后再启用定时。

## 3. 设置定时任务

下表假设面板脚本目录下有 `checkin-scripts/`。实际目录名不同时替换该前缀。若直接上传了 `checkin/` 和 `custom/`，去掉前缀即可。

| 任务 | 命令 | 五段 Cron |
| --- | --- | --- |
| 绿联云社区 | `task checkin-scripts/checkin/ugnas_checkin.py` | `40 10 * * *` |
| 每日汇总 | `task checkin-scripts/custom/daily_summary.py` | `50 10 * * *` |

按北京时间运行时将面板时区设为 `Asia/Shanghai`。上例每天 10:40 签到、10:50 汇总。如有更晚的任务，请相应推迟汇总时间。

## 4. 接收汇总

在面板中先配置默认通知渠道并测试推送，再从面板运行[每日汇总](../custom/daily_summary.py)。面板运行时提供 `DAIDAI_API_BASE` 和 `DAIDAI_TOKEN`，不需要填写个人登录令牌或在模板里另设空值。详见[呆呆面板脚本 API](https://github.com/linzixuanzz/daidai-panel/blob/main/docs/script-api.md)。

当前脚本读取第一页最多 200 条任务，按北京时间统计当天最近一次执行状态，跳过停用项和汇总脚本本身。结果包括面板内其他启用任务。任务状态反映脚本退出结果，具体签到奖励请查看对应日志。

## 5. 添加其他服务

从[任务表](tasks.md)选择服务并安装对应依赖，每个服务只建立一个定时任务。同一服务有多个账号时，不要再添加第二、第三个脚本任务：百度网盘和贴吧把 Cookie 分行填入同一个环境变量；DuMate 和 Qoder 把账号对象放进同一个 JSON 数组环境变量。复制[配置模板](../.env.example)的结构后，在面板里填自己的值。请勿把真实凭据提交到仓库。
