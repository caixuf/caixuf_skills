# 技能仓写作约定

本文件是写技能、改技能、加脚本时的硬约定。改完技能先按这里逐条自检，再跑 scripts/validate_skills.py。

## 1. 目录契约

- 技能目录固定为 skills/<分类>/<技能 id>/。技能 id 必须等于目录名，也必须等于 frontmatter 里的 name。
- 分类目录只有六个：_entry（入口）、design、engineering、growth、office、feishu（飞书机器人操作）。
- vendor/ 是上游工具技能的只读快照：不参与路由、不被安装、不被角色同步；只做整目录刷新与去 emoji，不在里面改内容。
- 每个技能目录固定包含 SKILL.md、skill.yaml 与 references/；scripts/ 可选，只放确定性脚本。skill.yaml 见第 11 节。
- 一个引擎一个技能目录：同族子模式写进 references/mode-*.md，不为每个模式新开并列技能。
- SKILL.md 是唯一正文入口，references 与 scripts 不能绕过 SKILL.md 被直接引用。

## 2. frontmatter 契约

键集合恰好是下面这七项，多一个少一个都会被校验判失败：

name / description / version / author / license / platforms / metadata.hermes.tags

- name：等于所在目录名，只用小写字母、数字与短横线。
- description：必须存在，长度不超过 1024 字符（Agent Skills 官方硬限，超了装不上）。
- version：语义化版本号。
- author、license：全仓统一值，改一处就全仓改。
- platforms：当前只有 linux。
- metadata.hermes.tags：两到五个标签，用来做检索与归类。

## 3. 正文骨架契约

六个二级标题必须齐全、顺序固定、文字照抄：

```
## 技能定位
## 触发条件
## 工作流
## 边界
## 详细参考
## Changelog
```

- 工作流用编号步骤；判定规则留在正文，长清单、长文与源码细节下沉到 references。
- 详细参考必须列出该技能 references 与 scripts 下的每一个文件，路径写成相对技能目录的 backtick 形式，每条后面写清什么时候读或什么时候跑。列表与实际文件双向对齐：列出的必须存在，存在的必须列出。
- Changelog 全文件唯一，只追加不删改，每行格式 `- YYYY-MM-DD：改了什么`。
- SKILL.md 目标不超过 200 行，硬上限 350 行，超过属于技术债。

## 4. description 纪律

description 是第 1 层：agent 在启动时预载它，只用它判断该不该触发。所以它只写用户想要什么和什么时候叫它。

- 写用户意图加中文触发词，不写内部机制，不写实现细节，不写文件路径。
- 近邻技能必须写分流判据：还在问 A 用我，已经知道 B 就改用 C。
- 各技能的触发词不能互相打架，每个技能至少给出三到五个真实说法；近邻技能靠分流判据切分阶段（定位、定界、实现、审查、交付），不靠堆同义词。
- 长度超限时优先删机制描述，不删触发词。

## 5. 一个引擎多模式

同族形态归到一个技能的 references/mode-*.md。

- 新增模式：加一个 references/mode-xxx.md，同时在详细参考里补一行。
- 不允许把同一件事拆成多个技能目录。拆开等于多一份 description、多一组触发词、多一处路由判断，路由树必然变长并开始互相打架。

## 6. Changelog 规则

- 每行一条，格式 `- YYYY-MM-DD：改了什么`，日期用真实改动日期。
- 追加语义化版本号时，同时把 frontmatter 的 version 往上推一位。
- 旧行不删不改。历史是给下一个 Agent 判断「这个技能最近动过什么」用的。

## 7. 增删改名三处同步

技能 id 增删改名必须同时改三处，缺一处会被校验或安装挡住：

1. 决策树：skills/_entry/skill-router/SKILL.md 里的 router-tree 围栏块。
2. 边界表：README.md 的场景边界表，每个技能恰好一行。
3. 安装目录：skills/ 下对应的技能目录（含 skill.yaml），以及角色真相源 roles_spec.json 里该技能挂给哪个角色。

另外还要同步：脚本的 skills/ 目录扫描（若存在白名单）、以及本仓的评测集里涉及的技能名。

## 8. 脚本纪律

- 只用 Python 标准库，不依赖第三方包，装机就能跑。
- 必须有可用的 --help；成功运行退出码 0；失败时给可读的错误信息与非零退出码。
- 单文件不超过 600 行，单函数不超过 120 行。
- 路径不写死：不出现宿主绝对路径，一律走 Path.home()、环境变量或命令行参数。
- 只写确定性逻辑：校验、生成、解析、计算。不要把 prompt 写成脚本。
- 脚本只报告与建议，不替用户删除或改写原始文件。

## 9. 角色边界对齐

技能里写的边界不能和角色真相源 roles_spec.json 矛盾。当前约定：

- 设计师：只做视觉与图文产出，不改代码、不部署、不对外发布，缺素材如实说明。
- 程序员：只在隔离工作区改，不擅自合并或推送、不部署，证据不足不编结论，不把密钥写进代码或日志。
- 运营：只产出可直接使用的初稿，不代替主人对外发布、不群发，不承诺效果、不编造数据，外部数据标来源。
- 文员：只做文档整理与清洗，只读优先不改原始文件，缺来源不补写，不对外发布、不外发。

## 10. 踩坑表

| 现象 | 后果 | 正确做法 |
|---|---|---|
| description 写了内部机制或实现细节 | agent 判断不出该不该触发，技能形同摆设 | 只写用户意图与触发词，机制下沉到正文 |
| description 超过 1024 字符 | 装不上，校验直接失败 | 压到上限内，删机制不删触发词 |
| name 与目录名不一致 | 技能装进别的目录，路由与角色都找不到 | name 直接抄目录名 |
| 同族模式拆成多个技能 | 触发词互相打架，决策树越来越长 | 合进一个技能，模式写 references/mode-xxx.md |
| README 边界表与决策树不同步 | 同一个请求被两个技能同时接住 | 以决策树为准，改技能就同步改表 |
| 改完技能忘了重新安装 | 运行时用的还是旧版本，行为与仓库不一致 | 跑 install-skills.sh 重新安装 |
| 正文里写裸位置引用（脚本名.py:行号） | 源码一动引用就腐烂 | 写符号名或函数名 |
| 把项目绝对路径写进技能 | 换台机器就失效，还泄露本机目录结构 | 写仓内相对路径或占位符 |
| SKILL.md 超过长度上限 | 触发后一次性灌进太多上下文 | 拆进 references，正文只留定位、判定与步骤 |
| 详细参考漏列文件 | 双向对齐校验失败 | 加文件就补一行，删文件就删一行 |
| 交接文件不写未核实项 | 下一个 Agent 把猜测当结论继续做 | 未验证的判断必须单独列出 |

## 11. skill.yaml 与一份源多运行时

每个技能目录固定有一份 skill.yaml，是该技能的运行时清单。SKILL.md 正文只维护一份，运行时差异只声明在 skill.yaml 里，不为每个运行时复制或改写正文。

键集合恰好是下面五项：

name / version / category / entry / runtimes

- name、version 必须与 SKILL.md frontmatter 一致；category 等于所在分类目录名；entry 固定为 SKILL.md。
- runtimes 恰好声明四个运行时：hermes、claude-code、codex、opencode。每个运行时有 enabled 布尔值，至少一个为 true。
- hermes 运行时另带 tags，必须与 frontmatter 的 metadata.hermes.tags 一致。
- claude-code 运行时另带 user_invocable 与 slash_command：可直接调用时 slash_command 等于斜杠加技能 id，不可调用时省略 slash_command。
- skill.yaml 不写宿主绝对路径，不写正文内容；改 version 时 SKILL.md 与 skill.yaml 同步改，校验会互查。
