# caixuf_skills

个人技能仓：把「什么时候该做什么」写成机器可校验的技能资产，让 agent 在正确的时机只加载正确的一小块上下文。

这不是一堆 prompt 的堆放，而是一套带路由、门禁、安装、评测、角色接线与记忆分层的技能操作系统。仓库自身的写作约定写在 docs/conventions.md，给 agent 的行为契约写在 AGENTS.md。

## 五层架构

| 层 | 位置 | 作用 | 何时加载 |
|---|---|---|---|
| 路由层 | skills/_entry/skill-router/SKILL.md | 唯一的意图分流入口，一个请求只分到一个技能 | 接到任务的第一秒 |
| 技能资产层 | skills/<分类>/<技能>/SKILL.md 与 skill.yaml | 每个技能一节的定位、触发条件、判定规则、边界，skill.yaml 声明多运行时接线 | 命中该技能之后 |
| 资源层 | skills/<分类>/<技能>/references/ 与 scripts/ | 清单、判据、模板、确定性脚本 | 执行到那一步才读或才跑 |
| 角色接线层 | roles/ | 角色职责、边界与技能挂载关系 | 派工与安装时 |
| 记忆层 | docs/handover/ 与 git 提交 | 跨 Agent 的结论与证据 | 任务结束或被打断时 |

三层渐进披露贯穿其中：第 1 层 name 与 description 在启动时预载，只用来判断该不该触发；第 2 层 SKILL.md 正文在触发之后加载；第 3 层 references 与 scripts 到真正执行到那一步才按需读取或运行。

## 安装与校验

```
python3 scripts/validate_skills.py                 # 结构 + 路由 + 引用门禁
bash scripts/install-skills.sh [--dry-run]         # 先 validate 再拍平复制安装
python3 scripts/eval_trigger.py --runs 3 --split train
python3 scripts/eval_trigger.py --runs 3 --split validation
python3 roles/sync_roles.py --hermes-dir ~/.hermes --frontdesk-profile default   # 角色接线（只出计划）
```

validate 是安装与角色同步的前置门禁：目录结构不对、决策树漏技能、详细参考与实际文件对不上、description 超长、skill.yaml 与 SKILL.md 对不上，都在这一步失败，所以先跑 validate 再安装。

一份源多运行时：每个技能目录有一份 SKILL.md 正文加一份 skill.yaml 清单。skill.yaml 声明该技能在 hermes、claude-code、codex、opencode 四个运行时上的启用状态与调用方式，正文只维护一份，运行时差异只写进 skill.yaml，不复制正文。

角色同步前先准备本机 override：把 `roles/local.example.json` 复制成 `roles/` 下的 `local.json`（不进版本库），至少填 `team_id`。`roles_spec.json` 里只留 `${HOME}` / `${PROFILE}` 可移植模板，机器身份与偏离默认布局的路径都可以在 `roles/local.json`、环境变量 `SUPERAGENT_ROLES_<FIELD>` 或命令行参数里覆盖，优先级依次升高。

## 目录结构

```
caixuf_skills/
├── README.md              # 本文件：仓库定位与场景边界表
├── AGENTS.md              # 给 agent 的入口契约与记忆分层
├── docs/
│   ├── conventions.md     # 目录、frontmatter、正文骨架、脚本纪律与踩坑表
│   └── handover/          # L0 记忆层：交接说明与交接模板
├── evals/                 # 触发评测集与评测脚本
├── roles/                 # 角色真相源 roles_spec.json、本机 override local.json 与接线脚本
├── scripts/               # 校验、安装、评测脚本
├── skills/
│   ├── _entry/skill-router/   # 路由层
│   ├── design/                # 设计师
│   ├── engineering/           # 程序员（含调试、架构、实现、子代理分工、改动审查、状态真实性工程核）
│   ├── feishu/                # 飞书机器人（lark-cli 操作）
│   ├── growth/                # 运营
│   └── office/                # 文员
└── vendor/                # 上游 lark-cli 技能只读快照（不路由、不安装）
```

## 场景边界表

路由以 skills/_entry/skill-router/SKILL.md 的决策树为准，本表只回答「同一件事由谁主写」，两者不要各写一份判定规则。

| 场景 | 首选 skill | 避免重复写到 |
|---|---|---|
| 任何任务的第一步分流 | `skill-router` | 各叶子技能的触发条件段落 |
| 把自然语言需求转成出图指令并产出图片 | `visual-brief-to-image` | 排版与可读性判定 |
| 生图迭代：锚点锁定、一次一变量、换装三问、拦截换款、定版换场景验证 | `image-iteration` | 单张图的构图指令与排版判定 |
| 交互讲解：机制/算法/协议做成可步进可调参演示，模型单源真相、练习模型判定 | `visualize-explainer` | 静态出图与界面打磨 |
| 版式与可读性自检：对齐、层级、留白、对比 | `layout-review` | 出图前的尺寸与配色建议 |
| 界面打磨：色彩系统、截图批判迭代、开源组件评估、设计规范 | `ui-polish-loop` | 单张成品图的版式问题清单 |
| 美术精致感：图标、空状态、动效、质感、量表走查 | `visual-craft` | 色彩系统与整体打磨流程 |
| 界面连续过渡：导航、卡片展开、列表重排、共享元素与 FLIP | `frontend-continuity-motion` | 静态视觉规范与配色字体 |
| 前端视觉规范：设计 token、组件状态、UI 评审与浏览器验收 | `frontend-design-quality` | 单个转场动效的实现细节 |
| 界面表层逐个替换专精组件：盘清单排序、demo 拍板、确定性映射、性能预算、真后端验收 | `component-replacement-surgery` | 整体色彩密度打磨与视觉规范本身 |
| 程序失败根因未知：系统化复现、单假设、仪器化、缩小单元、防回归 | `debug` | 环境层连通与调度故障 |
| 需求拷问成规格：目标、非目标、验收标准、垂直切片 | `spec-driven-development` | 模块边界选型与落代码实现 |
| 结构性改动前定模块边界与依赖方向 | `architecture` | 边界已定后的落代码 |
| 接口契约设计：字段、错误码、幂等、版本兼容 | `api-and-interface-design` | 已实现接口的真机测试与存储结构 |
| 需求已知按现有风格最小实现并跑真实检查 | `implement` | 根因定位与证据包交付 |
| 多部分任务拆子代理并行，父代理保留决策 | `delegate` | 各叶子技能的专业方法 |
| 只读五轴审查已有改动：正确性、可读性、架构、安全、性能 | `change-review` | 动手修复审查发现的问题 |
| 三专家评审门禁：三席独立打分、必须改勾销、复评另派、自评作废 | `three-expert-review` | 单人 diff 审查与界面打磨本身 |
| 大型存量仓分批优化：量化盘点、隔离分支、门禁归因、硬阻塞停点 | `legacy-repo-optimization` | 三席打分规则本身与单点根因定位 |
| 运行中插话：排队与注入两种语义、回执三态、未消费浮出重放 | `busy-steer-interjection` | 待答问题吞新消息的状态协议与普通接口契约 |
| 网页抓取路由：五层阶梯、登录态 profile、浏览器工具沙箱接缝 | `web-fetch-routing` | 社交账号发布护栏与单条帖子免登录读取 |
| 技术写作：README 门面顺序、文档导航归档、死链孤儿门禁 | `technical-writing` | 渠道文案初稿与纪要行动项 |
| 数据面假成功审计：新鲜度、静默拒绝、发布顺序、索引对账、降级盖章 | `fail-closed-contract-audit` | 任务状态说谎与安全越权审计 |
| 用户面工具审计：全工具真调用、假成功对账、守卫误伤率、降级零容忍 | `user-face-tool-audit` | 数据面假成功与任务状态说谎 |
| 程序化场景建模：拓扑先于细节、真实规范尺寸单一真相源、标线轨迹对账、不压线量化验收 | `procedural-scene-modeling` | 界面组件打磨与图标质感美术 |
| 合并波与 CI 攒批：设计先行并行、攒批合入、红点登记统一修复 | `merge-wave-ci-batching` | 单条红根因定位与多环境切版 |
| 只读安全审计：访问控制、注入、密钥、供应链 | `security-hardening-audit` | 某次改动的 diff 审查与动手加固 |
| 存储结构与安全迁移：约束、索引、扩缩容、回填回滚 | `database-schema-migration` | 接口字段契约与需求口径 |
| 导出备份与导入恢复：清单全覆盖、原子写回读、坏段整包拒绝 | `export-backup-integrity` | 数据库结构迁移与发布切版回滚 |
| 隔离工作区做最小改动并给出可核对证据 | `change-with-evidence` | 残留文件盘点结论 |
| 远程连通、CI、工具与跨机器同步故障诊断 | `remote-dev-diagnosis` | 已定位根因后的代码改动 |
| 盘点残留文件、未跟踪产物与临时目录 | `workspace-hygiene` | 改动点定位与回滚说明 |
| 状态真实性：假完成降级、迁移表、重试上界、空与离线三态 | `state-truth` | 单个程序失败的根因定位 |
| 长任务进度投影：一事一卡、展示翻译层、终态对账 | `agent-progress-projection` | 状态协议本身与卡片平台操作 |
| IM 卡片可靠性：预算守卫、错误码自愈、回调幂等、降级留痕 | `im-card-reliability` | 卡面展示排版与阶段结论写法 |
| 模型拒绝连环恢复：历史去毒、重试换招、按档位计数 | `model-refusal-loop-recovery` | 人设文案改写与审查政策咨询 |
| 真实数据验收：模拟绿与真实证明分开、验收清单、半闭环检查 | `real-data-acceptance` | 状态协议本身的治理规则 |
| 前后端严谨测试：探索式 QA、状态持久化矩阵、契约、渲染洁净度、跨面一致 | `fullstack-acceptance-testing` | 真实数据闭环证明与单个根因定位 |
| 报完成前证据门禁：新鲜验证、完整输出、措辞降级、阶段不冒充完成 | `verification-before-completion` | 实际跑真实链路取证 |
| 对抗验证与经验飞轮：盲测、影子、故障注入、候选隔离禁自批 | `adversarial-experience-flywheel` | 交付前真实链路证明 |
| AI 协作上下文边界：拆子 agent 时机、上下文预算、派活验收 | `agent-context-boundary-principle` | 具体任务的拆分执行与汇总 |
| 复用优先：写前查重、二处即抽象、单一真相源、抽库切分 | `reuse-first-principle` | 模块边界与依赖方向的架构选型 |
| C++ 并发与 DDS：伪共享、内存序、零拷贝、环形缓冲 | `cpp-concurrency-dds-principles` | 通用程序失败根因定位 |
| 多环境发布切版：逐台确认、渠道唯一、回滚先备、切后健康门禁与对账 | `multi-env-release-cutover` | 远程连通故障定位与真实链路验收 |
| 跨端桌面客户端与本地模式：壳选型、三模式、权限分级、真机验收 | `desktop-client-portability` | 界面打磨与多环境切版 |
| Agent 记忆召回评测：真实库命中、负例误注入、生命周期闭环、诚实评分 | `agent-memory-recall-eval` | 通用状态治理与交付验收 |
| 选题清单与内容排期表 | `content-calendar` | 单条文案的字句初稿 |
| 渠道文案初稿与自检校对 | `copy-review` | 整月选题与发布节奏 |
| 免登录读公开 X/Twitter 帖子原文：镜像接口兜底阶梯，只读无凭据 | `x-post-reader` | 文案初稿与选题排期 |
| 社交账号自动化护栏：部署选址、登录态单点、发布确认、限频风控 | `social-account-automation-guardrails` | 选题排期与文案初稿 |
| 会议纪要转行动项：负责人、截止、依据 | `minutes-to-actions` | 表格字段与单位规范 |
| 表格清洗：字段名、单位、空值标注 | `table-cleanup` | 纪要原文摘录与依据标注 |
| 用 lark-cli 操作飞书：发消息与卡片、查会话、解析联系人、订阅事件 | `lark-cli-ops` | 渠道文案初稿与纪要正文 |

第三列写的是「哪些内容不要在两个技能里各写一份」，避免同一段判定出现两个版本而慢慢漂移。

## 增删改名的同步义务

技能 id 增删改名必须同时改三处，缺任何一处都会被校验或安装挡住：

1. 决策树：skills/_entry/skill-router/SKILL.md 里的 router-tree 围栏块。
2. 边界表：上面这张场景表。
3. 安装目录：skills/ 下对应的技能目录（含 skill.yaml），以及角色真相源 roles_spec.json 里该技能挂给哪个角色；评测集 evals/trigger-queries.json 同步增删正反例。

改完之后依次跑 validate、install-skills、eval_trigger，三步都过了再提交。
