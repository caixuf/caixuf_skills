# vendor/lark-cli — 上游 lark-cli 技能只读快照

本目录是飞书官方 lark-cli Skills 的本地只读副本，供 skills/feishu/lark-cli-ops 在执行到具体命令时按需查阅。

## 来源

- 上游仓库：larksuite/cli 官方 Skills，配套 CLI 版本 1.0.100。
- 上游提交：ac22a60a23d66c37d43a7ec6d9e99b99a4320356。
- 本地快照来源：MiniMax Code 的 lark 插件只读快照里的 skills 目录。

## 收录范围

只收录与「操作飞书机器人」直接相关的五个技能：

| 技能 | 文件数 | 收录理由 |
|---|---|---|
| lark-shared | 9 | 身份、授权、输出契约与高风险确认门禁，所有命令的底座 |
| lark-im | 61 | 消息、回复、卡片、会话、群成员、上传下载、加急 |
| lark-contact | 4 | 姓名与 open_id 互查、搜索机器人 |
| lark-event | 9 | 实时事件订阅与 NDJSON 消费 |
| lark-openapi-explorer | 1 | CLI 未封装能力时挖原生 OpenAPI 并用 lark-cli api 裸调 |

未收录其余 20 个 lark-* 技能（文档、表格、多维表格、日历、审批、会议、云盘、妙搭等）。需要时按同样方式补充：整目录复制后删除 emoji 字符。

## 与上游的差异

只做了一类改动：删除全部 emoji 字符（本仓全仓禁止 emoji）。其余内容与上游逐字一致。

| 文件 | 删除的 emoji 字符数 |
|---|---|
| `lark-im/references/card/lark-im-card-create.md` | 2 |
| `lark-im/references/card/lark-im-card-style.md` | 3 |
| `lark-im/references/lark-im-chat-members-list.md` | 2 |
| `lark-im/references/lark-im-messages-reply.md` | 1 |
| `lark-im/references/lark-im-messages-send.md` | 1 |
| `lark-contact/references/lark-contact-search-bot.md` | 3 |
| `lark-contact/references/lark-contact-search-user.md` | 5 |

合计 17 处，涉及 7 个文件。

## 性质与纪律

- 只读参考：不参与路由（不在 router-tree 里）、不被 install-skills 安装、不被 sync_roles 同步。
- 不要在这里改内容。要改就改 skills/feishu/lark-cli-ops 里的正文与 references，这里保持与上游一致，方便下次整体刷新。
- 与 CLI 内嵌文档冲突时以 CLI 为准：lark-cli skills read <skill>、lark-cli skills read <skill>/references/<file>.md、lark-cli <domain> --help、lark-cli schema <service>.<resource>.<method>。

## 刷新方式

1. 从插件快照整目录复制对应技能到本目录。
2. 删除 emoji 字符（用本仓门禁同一条正则）。
3. 跑 scripts/validate_skills.py 确认全仓门禁仍绿。
