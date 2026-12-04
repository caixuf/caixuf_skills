# bot1 现场：两条通道怎么分工

本文件记录本机现场事实，只写标识与分工，不写任何凭据。以下状态是 2026-12-04 的观测结果，状态类结论用之前先复核。

## 现场事实

- 站点 profile 是 `default`，网关单元是 `hermes-gateway-default.service`。
- 网关已连上飞书，当前服务的 profile 列表是 default、clerk、designer、growth_ops、programmer。
- bot1 的飞书会话 id 是 `oc_6ae2ee0814cd9d0aac267749daeceb0f`。它是站点专属标识，换机器或换租户要改；它不是凭据，也不要从它推断其它 id。
- 机器人对外交互走卡片形式，卡片状态账本在站点 state 目录下的 cards 目录里。

## 两条通道

| 通道 | 入口 | 用途 |
|---|---|---|
| 网关通道 | `hermes-gateway-default.service` 里的 Hermes 网关 | 机器人自己收发消息、卡片生命周期、事件订阅 |
| 命令行通道 | `lark-cli` | 人工或 agent 主动查会话、发消息、解析联系人、调试接口 |

- 两条通道各有自己的配置与授权。lark-cli 未配置不代表机器人没连上；机器人发不出消息也不一定要用 lark-cli 修。
- 不要用 lark-cli 去改网关配置、服务单元或站点版本，那些走标准发布流程。
- 不要读写机器人凭据文件，不要把 appSecret 或 token 贴进仓库或日志。
- 要确认机器人是否在线，看网关单元状态与网关状态文件；要用命令主动查飞书，用 lark-cli。

## 部署完成判定

按四层证据依次核对，前一层通过再进入下一层：

1. 单元：`systemctl --user is-active hermes-gateway-default.service` 返回 `active`。
2. 运行态：读 `<hermes 目录>/gateway_state.json`，要求 `gateway_state` 为 `running`、`platforms.feishu.state` 为 `connected`、`platforms.feishu.needs_attention` 为 `false`，且 `served_profiles` 包含预期 profile。
3. 连接日志：`journalctl --user -u hermes-gateway-default.service` 里，最后一次启动后出现 `[Lark] ... connected to wss://`。断连行只有后面又出现新的 connected 行才算恢复。
4. 身份：由站点管理员在受控环境用站点凭据换 tenant_access_token，再调 `GET /open-apis/bot/v3/info`，只比对 `app_name` 与 `open_id`。token、appId、appSecret 不落盘、不出现在输出与仓库里。

四层都过只说明「网关在线且应用身份正确」，不等于「消息往返已验证」。真实收发要另做一次受控测试，并先取得用户对目标会话与内容的明确同意。

## 本次验证（2026-12-04）

- `hermes-gateway-default.service` 为 `active`，本次启动于 14:34:57。
- `gateway_state.json` 显示 `gateway_state=running`、`platforms.feishu.state=connected`、`needs_attention=false`，`served_profiles` 为 default、clerk、designer、growth_ops、programmer。
- 最后一次启动后日志出现 `[Lark] ... connected to wss://`。
- OpenAPI `bot/v3/info` 返回 `app_name=bot1`，与用户指定的 bot1 身份一致。
- `lark-cli` 入口版本为 1.0.100，`auth status` 为 `not_configured`；这只说明命令行通道未授权，不影响网关通道。
- 15:39:30 通过 OpenAPI 向 bot1 的 DM 发送一条自检文本，`im/v1/messages` 返回 code 0，消息已出现在会话最近消息列表中；这是出站验证。
- 13:19:52 到 13:20:14 曾在上一版网关上完成一次真实往返：用户消息进入网关消息表，助手回复生成，delivery obligation 状态为 delivered。该证据属于重启前的进程，不代表当前 PID 已处理过入站。
- 当前网关（14:34:57 启动）尚未处理新的入站消息；bot 自己发出的消息不会触发自己的入站事件，实时入站仍需真实用户发一条消息。

## 卡片交互现状（2026-12-04）

- 当前普通回复走纯文本：`<hermes 目录>/config.yaml` 的 `platforms.feishu.card_replies` 为 `false`，`exec_approval_text` 为 `true`。
- 运行中的宿主适配器是 clean 上游树，不含 `_build_reply_card` / `card_replies`；`apply_feishu_card_replies.py --check` 的三个探针全为 false。
- 卡片生命周期补丁与投递守卫补丁均未在位：`apply_feishu_card_lifecycle.py --check` 与 `apply_card_delivery_guard.py --check` 报 absent/incompatible。
- 根因是版本错位：`feishu_card_lifecycle.patch` 的前像 blob 对应 2026-11-06 的适配器（`59c5ec6`），当前宿主是 2026-11-16 的 `ae2a81cc`（适配器 blob `06d7bb47`）；`git apply --check` 在 clean HEAD 上也失败。
- 旧 install workspace 里的适配器是 11-06 底座加卡片补丁（post-image `232fd52`），但不是当前运行树；复制它等于回退十天上游修复。
- `feishu_card_observation` 在 `card_replies` 不是 true 时返回 `not_requested`，所以标准部署健康检查不会报卡片缺失。
- `HERMES_FEISHU_CARD_V2=1` 只是渲染开关，没有卡片补丁时不起作用。
- 结论：不是标准部署不能做卡片，而是当前卡片补丁落后于宿主版本，且配置开关是关的；两者都要修。

启用前置（待版本确认后执行，不要在当前树上直接试）：

1. 取得与宿主 commit `ae2a81cc` 匹配的卡片生命周期补丁，或先把补丁 rebase 到当前适配器；`git apply --check` 必须干净通过。
2. 在副本上验证 `apply_feishu_card_lifecycle.py --check`、`apply_card_delivery_guard.py --check`、`apply_feishu_card_replies.py --check` 全部在位，再动生产树。
3. 打开 `platforms.feishu.card_replies`，按需关闭 `exec_approval_text`，保留 `streaming.enabled: true` 与 `streaming.transport: edit`。
4. 重启网关后先看 `feishu_card_observation` 是否从 `not_requested` 变成 `configured`，再发一条真实卡片并点一次按钮，确认回调与投递账本。
5. 只通过代码探针不算验收；必须有真实卡片发送与按钮回执。

## 在真实会话里动手之前

1. 先确认目标：用户明确说了发到哪个会话或哪个人才动手；只说发出去时先问。
2. 写入类操作先 `--dry-run`（命令支持时），把请求给用户看过再执行。
3. 一次只发一条；批量或群发要用户显式同意。
4. 发完把命令、目标 id 与返回的 ok 状态回给用户，不夸大成功。

## 本机验证入口

- `scripts/lark_cli_probe.py`：确认 lark-cli 入口、版本与授权状态。
- `python3 roles/sync_roles.py --hermes-dir <hermes 目录> --frontdesk-profile default --verify-config`：确认角色与技能接线，只读。
