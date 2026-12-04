# CLI 定位、授权与输出契约

## 定位可执行入口

- 先跑 `scripts/lark_cli_probe.py`：它按环境变量 LARK_CLI、PATH、用户级 npm 全局 bin、独立二进制目录的顺序找入口，并打印版本与授权摘要。
- 文档里的 `lark-cli` 都可以替换成实际入口的绝对路径。一次终端调用里可以把入口目录加进 PATH，但不要改机器全局 PATH，也不要写 shell profile。
- 本仓配套版本是 1.0.100。实际版本不是 1.0.100 时，命令、flag 与参数以该 CLI 内嵌文档为准：`lark-cli skills read <skill>`、`lark-cli skills read <skill>/references/<file>.md`、`lark-cli skills list [<skill>]`、`lark-cli <domain> --help`、`lark-cli schema <service>.<resource>.<method>`。版本不同本身不是升级或降级的理由。

## 首次配置与授权

- 未配置时 `lark-cli auth status` 会返回 not_configured。用后台方式跑 `lark-cli config init --new`：它会阻塞并输出验证链接。拿到链接后必须用 `lark-cli auth qrcode` 生成二维码，链接在前、二维码在后一起给用户；链接原样转发，不编码、不加标点、不重拼 query。
- 用户身份授权用 split-flow，不要在同一轮里阻塞等待：
  1. `lark-cli auth login --scope "<scope>" --no-wait --json`，或用 `--domain <domain>`（可重复）、`--recommend`；必须带 `--no-wait --json`。
  2. 从输出里取 verification_url 与 device_code，生成二维码，把链接与二维码给用户，并明确说明授权完成后回来告诉我。
  3. 用户确认后，由 agent 自己执行 `lark-cli auth login --device-code <device_code>` 完成登录。
- 不要跨流程缓存 verification_url 或 device_code；每次重新发起授权都重新生成。
- 登录成功但没有 refresh_token 时，把失效时间、原因与处理办法转告用户：需要应用管理员在开发者后台开启刷新 user_access_token 并发布新版本后重新登录；不要到期就静默重新发起授权。
- 看登录态用 `lark-cli auth status --json --verify`；快速看当前生效身份用 `lark-cli whoami`；退出本机登录态用 `lark-cli auth logout --json`。auth logout 只清本机，服务端授权要用户在飞书授权管理页取消。
- 机器读 JSON 时可加环境变量 `LARKSUITE_CLI_NO_UPDATE_NOTIFIER=1 LARKSUITE_CLI_NO_SKILLS_NOTIFIER=1` 减少 _notice 干扰。

## 身份：user 与 bot

| 身份 | 参数 | 凭据 | 能做什么 |
|---|---|---|---|
| 用户 | `--as user` | user_access_token，需要 auth login | 访问该用户自己的日历、云空间、邮箱等个人资源 |
| 应用 | `--as bot` | tenant_access_token，只需 appId 与 appSecret | 应用级操作，只能访问 bot 自己的资源 |

- bot 查用户资源会返回空成功而不是报错，容易被误读成没有数据。
- bot 发消息以应用名义发送，创建的文档归属 bot。
- bot 权限在开发者后台开 scope 就够，禁止对 bot 执行 auth login；把错误里的 console_url 原样给用户去后台开通。
- user 权限要后台 scope 加用户授权两层都满足。
- 显式 `--as` 优先，省略时由 CLI 自动选；需要稳定身份时全程显式写。

## 权限不足怎么读

错误信封里看三个字段：missing_scopes（缺哪些 scope）、console_url（后台配置入口）、hint（建议命令）。bot 身份只能引导去后台开 scope；user 身份按最小权限原则用 `--scope` 重新授权，多次 login 的 scope 会累积。

## 输出契约

- 成功信封写 stdout，退出码 0：ok 为 true，带 identity、data、meta，没有顶层 code 与 msg。
- 错误信封写 stderr，退出码非 0：ok 为 false，error 里有 type、subtype、code、message、hint，可能还有 missing_scopes。
- 判断成功必须用 ok == true 或退出码 0，不要用 code == 0。按 OpenAPI 老格式判断会把所有成功调用误判成失败，封装写入类命令时尤其危险，可能绕过幂等逻辑造成重复创建。
- 解析错误时按 error.type 与 error.subtype 分支，不要正则匹配 message 文本。

## 风险分级与高风险门禁

- 每条命令的 `--help` 顶部标 read、write 或 high-risk-write；typed 命令还可以用 `lark-cli schema <service>.<resource>.<method> --format json` 看 risk 字段。
- 退出码 10 且 stderr 里 error.type 为 confirmation、error.subtype 为 confirmation_required：这是门禁不是错误。停下，把 action、risk 与关键参数给用户看，取得显式同意后，按 hint 把确认 flag（多数是 `--yes`）追加到原始 argv 末尾重试。
- 绝对不做：看到 10 就静默加 flag 重试；把 confirmation_required 当网络或权限错误；用户没同意就重试；用 shell 拼接命令重试（要用 argv 数组传参）。
- 想先让用户 review 危险请求且命令支持 `--dry-run` 时，先 `--dry-run` 打印完整请求（URL、body、params），看完再真执行。

## 文件参数与密钥

- `--file`、`--output`、`--output-dir`、`@file` 只接受当前工作目录下的相对路径，传绝对路径会报 unsafe file path。数据输入优先走 stdin，避免路径与转义问题。
- 禁止把 appSecret、accessToken、refreshToken 打印到终端、写进日志或写进仓库。
