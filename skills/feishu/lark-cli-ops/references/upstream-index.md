# 上游手册索引

完整命令手册在 `vendor/lark-cli/`，是上游官方 Skills 的只读快照，来源与脱敏说明见 `vendor/lark-cli/PROVENANCE.md`。本仓只收录机器人相关的五个技能。

## 什么时候读哪一份

| 需求 | 先读 |
|---|---|
| 身份、授权、输出契约、高风险门禁 | `vendor/lark-cli/lark-shared/SKILL.md` 及其 references |
| 发消息、回消息、卡片、会话、群成员、上传下载、加急、表情 | `vendor/lark-cli/lark-im/SKILL.md`，再按它指向的 reference 读 |
| 卡片怎么写、怎么更新、按钮回调怎么回 | `vendor/lark-cli/lark-im/references/card/lark-im-card-create.md`、`vendor/lark-cli/lark-im/references/card/lark-im-card-style.md`、`vendor/lark-cli/lark-im/references/lark-im-card-action-reply.md` |
| 人名与 open_id、搜索机器人 | `vendor/lark-cli/lark-contact/SKILL.md` |
| 事件订阅、jq 写法、退出码 | `vendor/lark-cli/lark-event/SKILL.md` 与 `vendor/lark-cli/lark-event/references/lark-event-im.md` |
| CLI 没封装的能力 | `vendor/lark-cli/lark-openapi-explorer/SKILL.md` |

## 与 CLI 内嵌文档的关系

- 快照配套 CLI 1.0.100。实际 CLI 版本不同或命令行为有出入时以 CLI 为准：`lark-cli skills read <skill>`、`lark-cli skills read <skill>/references/<file>.md`、`lark-cli skills list [<skill>]`、`lark-cli <domain> --help`、`lark-cli schema <service>.<resource>.<method>`。
- CLI 不内嵌 assets 与 scripts 之类资源，这类文件仍以快照里的副本为准。
- 每条命令的 `--help` 顶部会标风险等级，typed 命令还可以用 schema 看 risk 字段。

## 未收录的能力

文档、表格、多维表格、日历、审批、会议、云盘、邮件、OKR、考勤、妙搭等 20 个 lark-* 技能没有收录进本仓。需要时两条路：

1. 用 `lark-cli <domain> --help` 与 `lark-cli schema <service>.<resource>.<method>` 直接查 CLI。
2. 按 `vendor/lark-cli/lark-openapi-explorer/SKILL.md` 的流程从官方文档库挖接口，再用 `lark-cli api <METHOD> <path>` 裸调；路径必须来自文档，不要猜。

要长期沉淀某个域的能力，就把它按本仓约定写成本技能 references 目录下的一个 mode 文件（文件名用 mode 前缀），不要新开并列技能。
