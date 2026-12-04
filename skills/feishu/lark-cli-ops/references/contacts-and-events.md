# 通讯录解析与事件订阅

## 通讯录：先定身份再选命令

user 与 bot 是两条完全独立的路径，命令不通用。

| 想做什么 | user 身份 | bot 身份 |
|---|---|---|
| 按姓名或邮箱搜人拿 open_id | `lark-cli contact +search-user --query "名字" --has-chatted --as user` | 不支持 |
| 按关键词搜当前用户可见的机器人 | `lark-cli contact +search-bot --query "关键词" --as user` | 不支持 |
| 已知 open_id 查资料 | `lark-cli contact +search-user --user-ids <id>` | `lark-cli contact +get-user --user-id <id>` |
| 看自己 | `lark-cli contact +get-user` 或 `+search-user --user-ids me` | 不支持 |
| 查个人状态或签名 | `lark-cli contact user_profiles batch_query` | 不支持 |

- 名字看不出是人还是机器人时：名字带 bot、agent、AI、助手、机器人、智能体、assistant 等特征就先搜机器人；不确定就两边都搜。
- 搜索命中多条且下一步有副作用（发消息、约会议）时，把候选列给用户挑，不要擅自选第一条。
- 已知 open_id 只是要发消息，不必经过通讯录，直接用 IM 命令。
- 跨租户用户（is_cross_tenant 为 true）多数业务字段是空字符串，这是可见性规则，下游做空值兜底。
- ID 类型：`+get-user` 可用 `--user-id-type` 选 open_id、union_id 或 user_id；`+search-user` 返回 open_id；`+search-bot` 只按关键词搜，返回机器人 open_id。
- 41050 或 Permission denied 是可见范围限制，不是命令写错。
- 部门树、按部门列员工、组织架构图不在 CLI 封装范围，走 `lark-cli api` 裸调，路径从官方文档确认。

## 事件：list 到 schema 到 consume

| 命令 | 作用 |
|---|---|
| `lark-cli event list [--json]` | 列出可订阅的 EventKey，`--domain <d>` 收窄到某个域 |
| `lark-cli event schema <EventKey> [--json]` | 看参数与输出字段，是写 jq 的唯一依据 |
| `lark-cli event consume <EventKey> [flags]` | 阻塞消费，事件以 NDJSON 写 stdout |
| `lark-cli event status [--json]` | 看本地总线守护进程状态 |
| `lark-cli event stop [--all]` | 停总线守护进程 |

- 一个进程只吃一个 EventKey；要监听多个 key 就开多个进程，它们共享一个总线守护进程。不要用逗号或通配符。
- 常用 flag：`--param key=value`（可重复）、`--jq <expr>`（空输出会跳过该事件）、`--max-events N`、`--timeout D`（如 30s、2m）、`--output-dir <dir>`（只接受相对路径）、`--as user|bot|auto`。
- 不要用 `--quiet`：它会去掉就绪标记与丢事件告警，agent 会失去完整性信号。
- 父进程要阻塞等 stderr 出现 `[event] ready event_key=<key>` 后再开始读 stdout，不要用 sleep 兜。
- stdin 关闭等于优雅退出：有界运行（`--max-events` 或 `--timeout` 大于 0）忽略 stdin EOF；无界运行要喂一个不会 EOF 的 stdin。
- 退出码：0 表示 limit、timeout 或 signal，属于正常收口；1 是消费前准备阶段的业务失败；2 是参数校验失败；3 是授权失败；4 与 5 是网络或内部失败。最后一行 stderr 会给出 received N event(s) in Xs 与 reason。
- 不要 kill -9：minutes、vc、board 这类 key 在退出时要退订服务端订阅，强杀会漏订阅，重启时报订阅已存在或重复投递。用 SIGTERM 或关 stdin。
- 写 jq 先看 schema 的三处：jq_root_path 决定字段起点（点或 .event）、resolved_output_schema.properties 给字段与类型、description 说明字段是否已被预处理解码。已被解码成纯文本的字段不要再 fromjson，否则每条事件都报错并被静默跳过。
- 投影 schema 时不要把 description 过滤掉，只留字段名会丢掉是否已解码这个关键信息。
- IM 事件目录与 jq 配方见 `vendor/lark-cli/lark-event/references/lark-event-im.md`；卡片按钮回调见 `vendor/lark-cli/lark-im/references/lark-im-card-action-reply.md`。
