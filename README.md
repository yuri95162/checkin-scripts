# 每日签到脚本集

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB) ![Node](https://img.shields.io/badge/Node.js-22%2B-43853D) [![呆呆面板](https://img.shields.io/badge/呆呆面板-DaiDai-5263DF)](docs/daidai.md) ![青龙](https://img.shields.io/badge/青龙-定时任务-087B75)

为呆呆面板、青龙面板和本地运行整理的签到、积分查询与通知脚本。按服务选择一个入口，独立配置账号和时间。

[呆呆面板部署](docs/daidai.md) · [全部任务与变量](docs/tasks.md) · [配置模板](.env.example) · [安全说明](SECURITY.md) · [贡献指南](CONTRIBUTING.md) · [来源与许可](NOTICE.md)

## 从一个任务开始

以绿联云社区为例，先在面板的依赖管理中安装 Python 依赖 `requests`，再添加环境变量 `UGNAS_COOKIE`。填写自己登录后的 Cookie 值，省略 `Cookie:` 前缀。呆呆面板请在同一条变量里填写多个账号，用换行或 `&&` 分隔。

| 面板设置 | 填写内容 |
| --- | --- |
| 任务名称 | 绿联云社区签到 |
| 任务命令 | `task checkin/ugnas_checkin.py` |
| 定时规则 | `40 10 * * *`，按面板时区每天 10:40 运行 |

以上路径以仓库根目录为准。面板订阅若生成了额外目录，请在路径前加上该目录。先手动运行一次，确认显示“签到成功”或“今日已签到”后再启用定时。

## 按服务查找

| 分类 | 服务 | 入口 |
| --- | --- | --- |
| 云存储与社区 | 绿联云、百度网盘、贴吧 | [查看任务](docs/tasks.md#社区与网盘) |
| AI 与开发工具 | ChatGLM、ima、搭子、MiniMax、Qoder、TeleAgent、Trae、WorkBuddy、魔搭 | [查看任务](docs/tasks.md#ai-与开发工具) |
| 音乐、游戏与内容 | QQ 音乐、哔哩哔哩、Epic 限免、什么值得买 | [查看任务](docs/tasks.md#内容与福利) |
| 通知与汇总 | 每日汇总、通知模块和公共组件 | [查看依赖](docs/tasks.md#辅助文件与汇总) |

## 本地运行

建议环境为 Python 3.11+ 或 Node.js 22+。只安装所选任务的依赖即可。以下示例假设已在当前终端设置相应环境变量。

```sh
git clone https://github.com/yuri95162/checkin-scripts.git
cd checkin-scripts
python -m pip install -r requirements.txt
python checkin/ugnas_checkin.py
```

大部分独立 JavaScript 脚本只用 Node 内置模块。例如设置好 `CHECKIN_DUMATE` 后执行 `node checkin/dumate.js`。什么值得买系列需另装依赖，见任务表。

> [!IMPORTANT]
> 仓库包含 17 个 Python 文件和 18 个 JavaScript 文件，其中有公共模块和组合任务。请按需启用，避免同一账号重复执行。部分扩展任务会投币、修改资料、产生互动或消耗额度，运行前请核对脚本选项。

## 使用和维护

脚本不会统一自动加载 `.env`。只在面板或本地环境配置个人凭据，提交问题时请删除敏感信息。各平台接口可能变动，静态检查通过不代表在线签到成功。

原创部分采用 [MIT](LICENSE) 许可。第三方组件和来源待核实的文件详见[授权范围](NOTICE.md)。
