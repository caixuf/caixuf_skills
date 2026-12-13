# 派单链路真实实测配方

源于 2026-12-13 吸收公司电脑 lark-* 技能（29 个，lark-cli 1.0.99）并做安全审查后的蒸馏。目的：在内测群用真实飞书消息验证派单链路，而不是只靠模拟与单元测试。发送真实消息前必须经用户确认目标群与内容。

## 安全红线

- 上游技能正文若内嵌明文 app 凭据、要求自动复制含密钥的配置、或要求全局 sudo 安装，一律不照做、不复制、不进仓库；相关密钥应轮换并从技能目录清除。凭据只走 lark-cli 自身的 keychain 与授权流程。
- 实测证据只留 message_id 与读回摘要，不留任何密钥、token 或配置内容。
- 退出码 10 是高风险确认门禁：停下展示 action、risk 与关键参数，用户显式同意后才追加确认 flag 重试。

## 前置核对

1. 跑 `scripts/lark_cli_probe.py` 确认入口、版本与授权状态；版本与本仓快照不同时以 CLI 内嵌文档为准，先读 `--help` 或 schema，别猜 flag。
2. 身份全程显式写 `--as user` 或 `--as bot`。bot 查用户资源可能返回空成功而非报错，空结果先怀疑身份错了。
3. 成功判定看 `ok == true` 或退出码 0，不用 `code == 0`。
4. 文件参数只接受当前工作目录下的相对路径；大 JSON 优先 stdin。

## 实测步骤

1. 解析目标 bot：`lark-cli contact +search-bot --query <名字> --as user`。open_id 是 per-app 命名空间，别跨应用复用，别猜。
2. 真 @ 发送：触发 bot 派单必须用真 @ 语法 `<at user_id="<bot_open_id>">名字</at>`，纯文本写名字不触发。正文带唯一标记词（如时间戳），并带 `--idempotency-key <唯一值>` 防重发（同 key 一小时内只发一次）。
   - 群发：`lark-cli im +messages-send --chat-id <chat_id> --as user --idempotency-key <唯一值> --text "<at ...>名字</at> <派单内容> <标记词>"`
   - 内容三选一：`--text` 原样纯文本、`--markdown` 自动转 post、`--content` 精确 payload。卡片 JSON 不手写。
3. 等回执，二选一：
   - 事件：`lark-cli event consume im.message.receive_v1 --as bot --max-events 1 --timeout 30s`，NDJSON 输出；一个进程一种事件。
   - 读回：`lark-cli im +chat-messages-list --chat-id <chat_id> --order desc --page-size 50`，按标记词定位回执卡。
4. 断言（缺一不可）：
   - 同一张卡更新到终态，而不是多张卡各说各话；
   - 卡片标题状态与正文状态一致，不出现标题已完成、正文执行中；
   - 终态包含正确答案或明确失败原因；
   - 无 Reasoning 等内部过程暴露；
   - 无交付校验误报（如闲聊问进度被贴图文交付警告）；
   - 卡内交互可用：补充说明或纠偏输入、暂停与取消等按钮在进行中存在，终态后按设计收口。
5. 记录证据：发送与回执的 message_id、标记词、断言结果。失败时保留读回摘要定位是发送、派单、执行还是卡片渲染环节。

## 与后端快测的分工

- 后端 API 测试快、覆盖状态机与竞态，进 CI 做回归门禁。
- 本配方慢但真实，覆盖飞书投递、真 @ 触发、卡片渲染与交互，部署内测后、推生产前各跑一轮。
- 两层都过才算派单链路健康；任一层失败都不要用另一层的绿灯抵消。
