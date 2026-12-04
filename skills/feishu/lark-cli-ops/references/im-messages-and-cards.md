# IM：消息、卡片与会话

## 资源 id 前缀

- 会话 chat_id 是 `oc_` 开头；消息 message_id 是 `om_` 开头；话题 thread_id 是 `om_` 或 `omt_` 开头；用户与机器人 open_id 是 `ou_` 开头。
- 打开会话或消息优先用 CLI 返回的 chat_app_link、message_app_link、share_link，不要自己拼 AppLink。

## 选命令的顺序

1. 先看有没有 +shortcut：`lark-cli im --help` 会列出 shortcuts，优先用它们。
2. 没有 shortcut 就用 typed 命令，先 `lark-cli schema im.<resource>.<method>` 看参数与 scope。
3. 还没有就用 `lark-cli api <METHOD> <path>` 裸调，路径必须来自官方文档，不要猜。

## 常用操作

| 想做什么 | 入口 | 备注 |
|---|---|---|
| 发消息 | `lark-cli im +messages-send` | 目标可以是 chat_id、user_id 或 open_id；卡片用 `--msg-type interactive` |
| 回消息 | `lark-cli im +messages-reply` | 回在指定 message_id 下 |
| 更新已发卡片 | `lark-cli im messages patch` | 只能改本应用发的卡片，14 天内，内容不超过 30 KB |
| 撤回消息 | `lark-cli im messages delete` | 权限取决于群主、管理员或消息创建者身份；用户撤回单聊消息要求目标用户在 bot 可用范围内 |
| 查会话消息 | `lark-cli im +chat-messages-list` | 默认附带 reactions 与 update_time，`--no-reactions` 关掉 |
| 批量取消息 | `lark-cli im +messages-mget` | 同上 |
| 搜消息 | `lark-cli im +messages-search` | |
| 话题消息 | `lark-cli im +threads-messages-list` | |
| 群成员 | `lark-cli im +chat-members-list` | |
| 上传图片或文件 | `lark-cli im images create`、`lark-cli im files create` | user 身份需要 im:resource scope |
| 下载消息里的附件 | `lark-cli im +messages-resources-download` | 文件夹要先展开再逐个下 |
| 表情回复 | `lark-cli im reactions create`、`delete`、`list`、`batch_query` | 只能删自己加的 |
| 加急 | `lark-cli im messages urgent_app`、`urgent_phone`、`urgent_sms` | 仅 bot 身份，且 bot 必须是该消息发送者并在会话里 |
| 置顶消息 | `lark-cli im pins create`、`delete`、`list` | |
| 已读信息 | `lark-cli im +messages-read-status`、`+message-read-users` | bot 只能查自己 7 天内发的消息 |

发消息、撤回、更新卡片各自需要的 scope 以 `lark-cli im <命令> --help` 与 schema 为准，不要凭印象写。

## 卡片

- 发、回、更新 interactive 卡片前，必须先读上游卡片创建参考：`vendor/lark-cli/lark-im/references/card/lark-im-card-create.md`，样式见同目录的 `vendor/lark-cli/lark-im/references/card/lark-im-card-style.md`。
- 卡片按钮回调（card.action.trigger）的处理见 `vendor/lark-cli/lark-im/references/lark-im-card-action-reply.md`。
- 卡片是本现场的交互形式：能用卡片就不要退化成纯文本。
- 卡片 JSON 建议走 stdin 或相对路径文件，避免超长命令行与转义问题。

## 身份差异与常见误读

- 同一条 API 用 user 与 bot 调用，行为取决于调用者是否是群成员、群主或管理员，以及应用可见范围；一个身份成功、另一个失败是正常的。
- 拉消息时发送者名字来自服务端返回的 sender_name，不需要额外通讯录权限；服务端没给名字时显示 id 且退出码仍为 0，不要当失败。系统消息没有发送者名字，属于正常。
- `--concise` 给紧凑 Markdown 输出，不要和显式 `--format`、`--json` 或非空 `--jq` 同用。
- `--download-resources` 会把附件存到当前目录下的 lark-im-resources 目录，默认关闭。
- 跨租户或可见范围受限会返回空字段或 41050 Permission denied，如实标注，不要补写。

## scope 速查

上游权限表里能直接确认的常用 scope：im:message、im:message:readonly、im:message:get_as_user、im:message:basic、im:message:recall、im:message:update、im:chat:read、im:chat:create、im:chat:update、im:chat.members:read、im:chat.members:write_only、im:resource、im:message.reactions:read、im:message.reactions:write_only、im:message.urgent、im:message.urgent:phone、im:message.urgent:sms、im:message.pins:read、im:message.pins:write_only、im:feed_group_v1:read、im:feed_group_v1:write。完整表见 `vendor/lark-cli/lark-im/SKILL.md` 的权限表。
