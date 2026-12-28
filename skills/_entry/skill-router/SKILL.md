---
name: skill-router
description: "统一入口：面对设计、工程、增长、办公、飞书五类的任何任务请求，先用它判断该走哪条叶子技能。用户说「做张海报」「界面太丑打磨一下」「调试一下」「架构怎么分层」「实现这个功能」「拆任务派子代理」「审查这个改动」「改一下代码」「远程连不上了」「清理下工作区」「下个月发什么」「写条文案」「把纪要整理成行动项」「这张表太乱」「给飞书发条消息」「做个桌面客户端」「记忆召回不准」「接小红书运营」，或者只说了目标没指定做法时使用。若已经确定要做哪件具体的事，直接进入对应叶子技能，不再经过本入口。"
version: 1.27.0
author: caixuf
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [路由, 入口, 分流]
---

# skill-router — 唯一路由入口，把用户意图分到五十三条叶子技能

## 技能定位

本仓所有任务请求都从这里进入。它只做一件事：判断用户此刻要的是哪一类工作，然后指向唯一那条叶子技能，并把这次判断回写进技能层。它不做专业执行，不产出交付物，不替叶子技能写内容。

本文件「工作流」小节里的决策树是全仓唯一的路由真相源。README.md 的场景边界表只回答「同一件事由谁主写」，docs 里的说明与聊天历史里的旧结论都不构成路由依据。

## 触发条件

满足任一条即进入：

- 用户提出请求但没有点名具体技能，例如「做张海报」「把这块改好」「下个月发什么」「看看这版排得乱不乱」。
- 用户的请求横跨两类以上工作，需要先切分再分别处理。
- 用户只描述目标没有描述做法，例如「想让这个页更好看」既可能是出图也可能是版式自检。
- 用户要在飞书里发消息、查会话、解析联系人或订阅事件，但没说清用哪条命令。

以下情形不要进入本技能：

- 已经确定要做哪件具体的事，例如「把会议纪要整理成行动项」已经指向唯一技能，直接加载那条叶子技能。
- 已经确定要调用 lark-cli 做某件具体的事，直接加载 lark-cli-ops。
- 纯知识问答、纯概念解释，不需要动用工具体系的问题。

## 工作流

决策树是本仓唯一的路由真相源：

```router-tree
先看用户要什么：
├─ 要一张图：海报 / 配图 / 封面 / 社交图 → visual-brief-to-image（设计师）
├─ 同一形象反复出图：锁锚点一次一变量、换装换场景不漂移、被拦截换款 → image-iteration（设计师）
├─ 机制/算法/协议交互讲解：可步进可调参、模型单源真相、练习模型判定 → visualize-explainer（设计师）
├─ 已经有图或版面，要查对齐、层级、留白、对比 → layout-review（设计师）
├─ 界面粗糙要打磨：色彩、密度、截图迭代、开源组件、设计规范 → ui-polish-loop（设计师）
├─ 精致感与美术：图标、空状态、动效、质感、量表走查 → visual-craft（设计师）
├─ 界面转场不连续：页面导航、卡片展开、列表重排、共享元素过渡 → frontend-continuity-motion（设计师）
├─ 前端视觉规范：设计 token、配色字体、组件状态、UI 评审清单 → frontend-design-quality（设计师）
├─ 界面表层逐个换专精组件：盘清单、demo 拍板、接真后端，不大爆炸重构 → component-replacement-surgery（程序员）
├─ 程序失败根因未知，要系统化复现、单假设、仪器化追踪、缩小单元 → debug（程序员）
├─ 需求未清先拷问成规格：目标、非目标、验收标准、垂直切片 → spec-driven-development（程序员）
├─ 结构性改动前定模块边界、依赖方向、难逆转选型 → architecture（程序员）
├─ 设计或修改接口契约：字段、错误码、幂等、版本兼容 → api-and-interface-design（程序员）
├─ 需求已知，按现有风格把功能落成代码 → implement（程序员）
├─ 多部分任务拆子代理并行推进，父代理保留决策 → delegate（共享）
├─ 只读五轴审查已有改动，判断能不能合 → change-review（程序员）
├─ 成批产出完工评审：三席独立专家打分、必须改勾销、复评另派 → three-expert-review（共享）
├─ 大型存量仓分批优化：量化盘点、隔离分支逐批提交、门禁分存量与新增 → legacy-repo-optimization（程序员）
├─ 数据面假成功审计：过期冒充新鲜、静默拒绝、发布未查、降级不盖章 → fail-closed-contract-audit（程序员）
├─ 用户面工具审计：全工具真调用查假成功、守卫误伤、静默降级 → user-face-tool-audit（程序员）
├─ 程序化场景建模：拓扑先于细节、真实规范尺寸、标线轨迹对账、不压线量化 → procedural-scene-modeling（程序员）
├─ 合并波与 CI 攒批：设计先行完全并行、攒批合入、红点登记统一修 → merge-wave-ci-batching（程序员）
├─ 运行中插话：排队下一回合与注入当前回合语义、回执三态、未消费重放 → busy-steer-interjection（程序员）
├─ 网页抓取选型：静态与渲染分层、平台工具、登录态与浏览器接缝安全 → web-fetch-routing（程序员）
├─ 技术写作：README 门面、文档体系导航归档与死链门禁 → technical-writing（程序员）
├─ 只读安全审计：越权、注入、密钥、供应链与自动化注入面 → security-hardening-audit（程序员）
├─ 设计存储结构与安全迁移：约束、索引、扩缩容、回填回滚 → database-schema-migration（程序员）
├─ 导出备份与导入恢复：清单全覆盖、原子写回读校验、坏段整包拒绝回滚 → export-backup-integrity（程序员）
├─ 隔离工作区做改动并交付影响面、退出码与回滚证据 → change-with-evidence（程序员）
├─ 远程连不上、CI 变红、工具找不到、跨机器同步 → remote-dev-diagnosis（程序员）
├─ 要盘点残留文件、未跟踪产物、临时目录 → workspace-hygiene（程序员）
├─ 状态说谎：假完成、状态矛盾、非法迁移、无界重试、在线误报 → state-truth（程序员）
├─ 进度怎么给用户看：一事一卡原地更新、展示翻译层、终态对账 → agent-progress-projection（程序员）
├─ IM 卡片可靠性：更新预算守卫、错误码自愈、回调幂等、降级留痕 → im-card-reliability（程序员）
├─ 模型连环模板拒绝：历史去毒、重试换招、拒绝率按档位计数 → model-refusal-loop-recovery（程序员）
├─ 交付验收：模拟绿不算数，要过真实数据、真实入口、真实渠道 → real-data-acceptance（程序员）
├─ 前后端一起严谨测试：真浏览器探索、状态持久化矩阵、契约与渲染洁净度 → fullstack-acceptance-testing（程序员）
├─ 报完成前证据门禁：新鲜验证、读完整输出、阶段不冒充任务完成 → verification-before-completion（程序员）
├─ 对抗验证与经验晋升：盲测、影子双跑、故障注入、候选隔离禁自批 → adversarial-experience-flywheel（程序员）
├─ AI 协作上下文边界：何时拆子 agent、上下文预算、派活验收 → agent-context-boundary-principle（程序员）
├─ 复用优先：写前查重、二处即抽象、单一真相源、子系统抽库 → reuse-first-principle（程序员）
├─ C++ 并发与 DDS：伪共享、内存序、零拷贝、环形缓冲 → cpp-concurrency-dds-principles（程序员）
├─ 多环境发布切版：内测准生产生产逐台确认切版对齐、回滚与健康门禁 → multi-env-release-cutover（程序员）
├─ 跨端桌面客户端与本地模式：壳选型、三模式、本地 runtime 托管与真机验收 → desktop-client-portability（程序员）
├─ Agent 记忆召回评测：真实库命中、负例误注入、生命周期闭环与诚实评分 → agent-memory-recall-eval（程序员）
├─ 要选题清单、内容排期表、发布节奏 → content-calendar（运营）
├─ 要写渠道文案初稿，或要校对一段文案 → copy-review（运营）
├─ 给了 X/Twitter 帖子链接，要读原文、吸收、总结 → x-post-reader（运营）
├─ 社交账号接入自动化：自托管选址、登录态保管、发布确认与限频护栏 → social-account-automation-guardrails（运营）
├─ 要把会议纪要变成负责人、截止、依据 → minutes-to-actions（文员）
├─ 要清洗表格、统一字段名与单位、标注空值 → table-cleanup（文员）
└─ 要动飞书：发消息、发卡片、查会话、解析联系人、订阅事件 → lark-cli-ops（前台）
```

1. 取意图动词：从用户请求里找出最靠前的那个动词，要图、审版式、打磨界面、调试、定架构、实现、拆子代理、审改动、带证据改动、查远程故障、盘点、排期、写文案、读帖子、转纪要、洗表格、动飞书。
2. 对上决策树：按这个动词落到唯一一行，读出对应的叶子技能 id 与角色归属。
3. 确认唯一命中：只有一行命中就直接进入该技能，不要顺带把第二个技能也读了。
4. 处理歧义：多行同时命中时，按 references/routing-rules.md 里的判别问题挑出最接近的一行，最多问一次澄清问题，不反复盘问。
5. 只加载一个技能：按三层渐进披露，先看该技能的 name 与 description 确认方向没选错，再读它的 SKILL.md 正文；正文指向 references 与 scripts 的部分，等到执行到那一步才读或才跑。
6. 交付后回写：把这次实际命中的判据补回对应叶子技能的 SKILL.md 与 Changelog；是否需要写交接文件按 AGENTS.md 的记忆分层判断。

## 边界

- 我不做专业执行。出图、版式自检、界面打磨、调试、架构、实现、子代理分工、改动审查、带证据改动、远程诊断、工作区盘点、选题排期、文案校对、读 X 帖子、社交账号护栏、桌面客户端、记忆召回评测、运行中插话、网页抓取路由、技术写作、数据面假成功审计、用户面工具审计、合并波与持续集成攒批、纪要转行动项、表格清洗、飞书操作，全部由五十三条叶子技能负责。
- 我不做跨技能的产物汇总与编排。复合任务只负责切分，切完每段各自走自己的技能，汇总由调用方在仓库之外决定。
- 我不定义角色职责。设计师、程序员、运营、文员的职责与边界以仓库里的角色真相源 roles_spec.json 为准；决策树里只标中文角色名，用途是交接时说明归属。
- 我不写记忆。跨 Agent 记忆按 AGENTS.md 的分层落到 docs/handover 或 git 提交，本技能不代替那两个落点。
- 我不改仓库目录结构，不安装技能。安装由 scripts/install-skills.sh 完成，结构门禁由 scripts/validate_skills.py 完成。

## 详细参考

- `references/routing-rules.md`：多个候选同时命中时读，含判别问题的提问顺序、复合任务的切分办法与转交话术。
- `references/trigger-lexicon.md`：想快速匹配意图时读，含按意图归类的中文触发词与易混说法对照。

## Changelog

- 2026-12-04：初始版本
- 2026-12-04：新增 lark-cli-ops 叶子技能，决策树与边界同步
- 2026-12-12：新增 ui-polish-loop 与 remote-dev-diagnosis 两条叶子技能，决策树同步
- 2026-12-12：新增 debug、architecture、implement、delegate、change-review 五条工程核叶子技能，决策树同步；全仓技能新增 skill.yaml 多运行时清单
- 2026-12-12：新增 state-truth 状态真实性叶子技能，决策树同步，升 1.3.0
- 2026-12-13：同步五条通用叶子技能（frontend-continuity-motion、frontend-design-quality、agent-context-boundary-principle、reuse-first-principle、cpp-concurrency-dds-principles），决策树同步，升 1.4.0
- 2026-12-13：新增 real-data-acceptance 真实数据验收叶子技能，决策树同步，升 1.5.0
- 2026-12-14：新增 adversarial-experience-flywheel 对抗验证与经验飞轮叶子技能，决策树同步，升 1.6.0
- 2026-12-14：新增 fullstack-acceptance-testing 与 verification-before-completion 两条叶子技能，debug 升系统化调试，决策树同步，升 1.7.0
- 2026-12-14：新增 spec-driven-development、api-and-interface-design、security-hardening-audit、database-schema-migration 四条契约质量叶子技能，change-review 升五轴审查，决策树同步，升 1.8.0
- 2026-12-14：新增 multi-env-release-cutover 多环境发布切版叶子技能，决策树同步，升 1.9.0
- 2026-12-15：新增 x-post-reader 免登录读 X 帖子叶子技能，决策树同步，升 1.10.0
- 2026-12-15：新增 desktop-client-portability、agent-memory-recall-eval、social-account-automation-guardrails 三条叶子技能，决策树同步，升 1.11.0
- 2026-12-16：新增 three-expert-review 三专家评审门禁叶子技能，决策树同步，升 1.12.0
- 2026-12-16：新增 legacy-repo-optimization 存量仓分批优化叶子技能，决策树同步，升 1.13.0
- 2026-12-17：新增 busy-steer-interjection、web-fetch-routing、technical-writing 三条叶子技能，决策树同步，升 1.14.0
- 2026-12-18：新增 fail-closed-contract-audit、merge-wave-ci-batching 两条叶子技能，决策树同步，升 1.15.0
- 2026-12-20：六条叶子技能升版沉淀大型前端打磨经验，升 1.16.0
- 2026-12-20：新增 user-face-tool-audit 用户面工具审计叶子技能，delegate/debug/technical-writing/merge-wave-ci-batching 升版沉淀晚间经验，决策树同步，升 1.17.0
- 2026-12-21：七条叶子技能升版沉淀当日经验（有害记忆治理、移动端本地优先、工作区大清理、服务环境与时钟步进、指纹缓存、降级标记假阳性、忙时回执），升 1.18.0
- 2026-12-22：新增 procedural-scene-modeling 程序化场景建模叶子技能（高架中段重做经验：拓扑先于细节、真实尺寸单一真相源、标线轨迹对账、不压线量化），决策树同步，升 1.19.0
- 2026-12-22：八条叶子技能升版沉淀晚间经验（派单密钥落盘、守卫误判语料与沙盒竞态、工具意图账与授权信封、真实输入用例与 mock 先行、外部机制吸收、虚拟机空闲回收、端侧本地模型、匝道语义），升 1.20.0
- 2026-12-23：九条叶子技能升版沉淀晚间经验（防御机制减法与负向用例、自评作废与封顶、CI 取消与门禁顺序、框架与单兵平衡及动态切换、插话三档与克制进度卡、负向覆盖与用例包完整性、供应商预设与假回执后闸、私人镜像保险库与多机自检、密钥引用传播），升 1.21.0
- 2026-12-24：新增 image-iteration 生图迭代叶子技能（锚点锁定一次一变量），八条叶子技能升版沉淀晚间经验（单角色原则、沙盒减法与编码按族补全、假通过探针、并行对账与尖端收敛、执行层挂死与手机通路、未提交分类与分支丢失、主题形象解绑与种子包急停、忙碌状态与回执归属），决策树与计数同步，升 1.22.0
- 2026-12-25：新增 visualize-explainer 交互讲解叶子技能（蒸馏自开源 Visualize，MIT 已安全审查，只学机制：预测先行、simModel 单源真相、练习模型判定、离线单文件导出门禁；不引入上游 153MB 重型管线），升 1.23.0
- 2026-12-25：新增 agent-progress-projection 进度投影叶子技能（事件账本加展示翻译层、一事一卡防双发、终态最后对账），六条叶子技能升版沉淀晚间经验（能力优先机制减法、会话覆盖残留与升级只升不降、两席评审安全不设席、定时器补跑与重启陪验账、占位资产冒充与参数静默失效、交接提示词具体操作版），决策树与计数同步，升 1.24.0
- 2026-12-26：新增 export-backup-integrity 导出备份完整性叶子技能（清单全覆盖、原子写回读校验、导入预览坏段整包拒绝），八条叶子技能升版沉淀当日经验（阶段交付与布局双核心、环绕视频抽帧、仓库退役清理防复活、无线调试被系统更新关、商店侧载更新通路、设计稿完整交付与指挥官审查环、Release 下载回验、状态断言先查证旧账降级），决策树与计数同步，升 1.25.0
- 2026-12-28：新增 im-card-reliability 卡片可靠性与 model-refusal-loop-recovery 拒绝连环恢复两条叶子技能，五条叶子技能升版沉淀当日经验（定时小行不开卡、服务环境与回环绑定、字面量门禁先清、跨工具导入只取画像、设定卡锁脸边界），决策树与计数同步，升 1.26.0
- 2026-12-28：新增 component-replacement-surgery 组件逐个替换叶子技能，四条叶子技能升版沉淀当日经验（期望登记漂移与同尖端门禁、额度耗尽无终态与配置漂移同步、记忆双向共享静默失效与大图谱、样例不等于真产物合并放行不等于达标），决策树与计数同步，升 1.27.0
