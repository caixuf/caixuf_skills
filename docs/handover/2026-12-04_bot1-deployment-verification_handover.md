# 交接：bot1 部署状态复核

- 日期：2026-12-04
- 技能：lark-cli-ops
- 角色：程序员
- 关联交接：无

## 任务目标

确认本机 bot1 飞书机器人是否已经部署并可接收消息；只做只读复核，不改网关、站点与服务单元。

## 已完成

- [x] 核对网关单元 `hermes-gateway-default.service` 为 active。
- [x] 核对 `<hermes 目录>/gateway_state.json` 的 `gateway_state`、`platforms.feishu.state`、`needs_attention` 与 `served_profiles`。
- [x] 核对最后一次启动后的 `[Lark] ... connected to wss://` 日志。
- [x] 通过 OpenAPI `bot/v3/info` 核对应用身份为 bot1。
- [x] 把部署完成判定与本次证据补进 `skills/feishu/lark-cli-ops/references/bot1-site-runbook.md`。

## 证据

- 命令：`systemctl --user is-active hermes-gateway-default.service` -> 输出 `active`。
- 命令：读 `<hermes 目录>/gateway_state.json` -> `gateway_state=running`、`platforms.feishu.state=connected`、`needs_attention=false`。
- 命令：`journalctl --user -u hermes-gateway-default.service` -> 最后一次启动后出现 `[Lark] ... connected to wss://`。
- 命令：OpenAPI `GET /open-apis/bot/v3/info` -> `app_name=bot1`。
- 命令：`python3 skills/feishu/lark-cli-ops/scripts/lark_cli_probe.py --json` -> 退出码 3，`not_configured`；命令行通道未授权，不影响网关通道。
- 提交：`a5346b4775eb1c525c224761bcafe1fdb194135c`（lark-cli-ops 技能与 bot1 现场记录）。

## 未核实项

- [ ] 真实消息往返：未向 bot1 发送测试消息，也未验证 bot1 回复与卡片回调。
- [ ] 入站事件：未确认用户消息能触发网关回合。
- [ ] `lark-cli` 授权：命令行通道仍未配置，主动查会话与发消息不可用。

## 下一步

1. 用户：确认一个测试会话与一条测试消息，授权后做一次真实往返（前置条件：目标 chat_id 明确）。
2. 运维：需要命令行通道时再配置 `lark-cli`，不要用网关凭据代替 CLI 授权。

## 阻塞

- 阻塞点：真实往返测试需要用户指定目标会话与内容。
- 需要什么：测试会话 id 与可发送的测试文本。
- 临时绕行：只按网关状态与日志判断在线，不宣称消息收发已验证。
