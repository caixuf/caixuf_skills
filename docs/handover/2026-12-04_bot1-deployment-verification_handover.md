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
- [x] 完成一次出站自检：通过 OpenAPI 向 bot1 的 DM 发送测试文本，返回 code 0，消息出现在会话列表。
- [x] 核对重启前的一次真实往返：用户消息进入网关消息表，助手回复生成且 delivery obligation 为 delivered。
- [x] 把部署完成判定与本次证据补进 `skills/feishu/lark-cli-ops/references/bot1-site-runbook.md`。

## 证据

- 命令：`systemctl --user is-active hermes-gateway-default.service` -> 输出 `active`。
- 命令：读 `<hermes 目录>/gateway_state.json` -> `gateway_state=running`、`platforms.feishu.state=connected`、`needs_attention=false`。
- 命令：`journalctl --user -u hermes-gateway-default.service` -> 最后一次启动后出现 `[Lark] ... connected to wss://`。
- 命令：OpenAPI `GET /open-apis/bot/v3/info` -> `app_name=bot1`。
- 命令：OpenAPI `POST /open-apis/im/v1/messages?receive_id_type=chat_id` -> code 0，message_id `om_x100b7e12ade60cb4cef338e6a033f4a`，会话最近消息列表可查到。
- 证据：13:19:52 用户消息（`om_x100b7e1099b740accece95a758e1865`）进入网关消息表，13:20:13 生成助手回复，13:20:14 delivery obligation 状态为 delivered。
- 命令：`python3 skills/feishu/lark-cli-ops/scripts/lark_cli_probe.py --json` -> 退出码 3，`not_configured`；命令行通道未授权，不影响网关通道。
- 提交：`a5346b4775eb1c525c224761bcafe1fdb194135c`（lark-cli-ops 技能与 bot1 现场记录）。

## 卡片修复决策（2026-12-04）

- 现象：普通回复没有卡片；`platforms.feishu.card_replies` 为 false，宿主树没有卡片层。
- 根因：`feishu_card_lifecycle.patch` 前像为 2026-11-06 适配器 `59c5ec6`，当前宿主为 2026-11-16 `ae2a81cc`，补丁无法应用。
- 决策：保留 `~/.hermes` 的会话、记忆、凭据与 SOUL；删除受管根 `~/super_agent/default` 和旧 install workspace，使用 master 提供的、与 `ae2a81cc` 匹配的 bundle/版本重装。
- 备份：用户 home 下 `super_agent-pre-wipe-<timestamp>-full.tar.gz`，权限 600。
- 阻塞：等待 master 给出 bundle 路径、目标 commit 与安装命令；当前仓库固定版本重装会复现无卡片状态。

## 未核实项

- [ ] 当前网关的实时入站：当前 PID 1103494 于 14:34:57 启动后尚未处理新的用户消息；重启前的往返不能替代这次验证。
- [ ] 卡片回调：未验证卡片按钮回调与卡片生命周期。
- [ ] `lark-cli` 授权：命令行通道仍未配置，主动查会话与发消息不可用。

## 下一步

1. 用户：向 master 取与宿主 `ae2a81cc` 匹配的 bundle/版本、目标 commit 与安装命令。
2. 部署：收到制品后按“停服务 -> uninstall（不保留受管根）-> deploy-bundle/install -> 卡片补丁 --check -> 真实卡片与按钮验收”执行。
3. 用户：在飞书里给 bot1 发一条任意文本（如 ping），发完告知，随后核对当前网关是否新增 user 消息并生成回复；此项可与卡片修复并行。

## 阻塞

- 阻塞点：缺少与宿主 `ae2a81cc` 匹配的卡片补丁或完整 bundle。
- 需要什么：master 提供的制品路径、目标 commit、安装命令与卡片回调配置。
- 临时绕行：当前实例继续以纯文本运行；不做破坏性重装，避免无卡片状态复现。
