# 把子系统抽成独立库：机制与业务约定的切分

一个子系统要能被别的项目复用，前提不是「搬到新目录」，而是先回答：
**这东西里面，哪些是通用机制，哪些是这家公司的业务约定？** 混在一起搬过去，新项目要么被旧业务的名词污染，
要么为了去掉它们而重写一遍——两者都等于没抽出来。

## 零、节奏：先给能跑的最小闭环，再谈抽得干不干净

抽库是长任务，但它不是可以无限期「先摸清再动手」的任务。用户会问「已经实现了么」——
一旦出现这句，说明前面的输出全是打算而没有可运行的东西。

正确节奏：

1. **考察与染色合成一轮**：体量 + 业务词分布 + 外部 import 清单，一次性交付「能不能抽、
   要参数化哪几项」的结论，不要每查一项就停下来汇报一次。
2. **先搬完并让新包 import 成功 + 一个写入闭环跑通**，这是「已实现」的最低线；
   在达到这条线之前，不要花轮次去打磨文档、README、反例测试。
3. **然后才做验收强化**（命中断言、反例、README、原仓改造）。

判断自己是不是在拖：连做了多次只读探查却还没有任何新仓文件落地，就该停下来把文件先搬过去。


## 一、值不值得抽：先量耦合再动手

```bash
# 1) 体量：抽出来要维护多少行
cat tools/memory_*.py tools/vec_index.py | wc -l          # → 4k 行量级

# 2) 染色：每个文件里有多少业务词
grep -ic '<业务词1>\|<业务词2>\|<代际标记>' tools/xxx_*.py
```

- **业务词集中在少数几个文件** → 抽得动，耦合点收敛，按下面的清单逐个参数化。
- **业务词均匀散布在几乎每个文件** → 这不是一个子系统，是这个业务本身。别抽，抽出来是个空壳。

## 二、业务耦合只有五类，先枚举再动手

用固定清单扫一遍，比读几千行代码快得多：

| 类别 | 典型形态 | 处理 |
|---|---|---|
| 分类取值 | `SEED_DOMAINS = ("<业务域>", "general", ...)` | 移进配置，代码只负责读写存储，不负责枚举 |
| 领域专属语法 | 代际正则 `\bgen([0-9])\b`、桶名前缀 `_unknown` | 变成可注入的 `era_pattern` / `era_prefix` |
| 身份默认值 | `user_id="default_bot"`、`agent_id="default_bot"` | 见 §四「默认参数陷阱」 |
| 日志名 | `logging.getLogger("my_memory_store")` | 统一走 `logger_prefix` |
| 路径 | `~/.hy_memory/data/...`、写死的别人家目录 | 收进 `data_dir`，由 host 注入 |

扫的命令：

```bash
grep -n 'logger = logging.getLogger' agentcore/**/*.py
grep -n '"default_bot"\|<宿主家目录>/' agentcore/**/*.py
grep -nE 'gen[0-9]' agentcore/**/*.py
```

**判断某个常量该留还是该参数化的唯一标准：换个项目还用得上吗？**
「哪些领域带代际概念」是业务判断（留下，但作为配置项）；「代际正则长什么样」是业务语法（参数化，
因为别的项目可能是 `v1/v2`、其他代际命名）；「SQLite 要开 WAL」是机制（固定实现）。

## 三、配置对象：进程级安装 + 读取时求值

```python
@dataclass
class Config:
    data_dir: Path = field(default_factory=_default_data_dir)
    default_user: str = "default_user"     # 中性默认值，不出现任何具体企业的名字
    default_agent: str = "default_agent"
    logger_prefix: str = "agentcore.memory"
    seed_domains: Sequence[str] = ("general", "system", "middleware", "ai", "ops")
    era_domains: Sequence[str] = ()        # 空 = 这个部署里没有代际维度
    era_pattern: str = r"\bR(\d+)(?:\.\d+)?\b"

_ACTIVE = Config()
def get_config() -> Config: return _ACTIVE
def configure(cfg: Config) -> Config:
    global _ACTIVE; _ACTIVE = cfg; return _ACTIVE
```

三条纪律：

1. **默认值必须中性。** `Config()` 无参构造就得是开箱可用的通用引擎；出现具体企业名词就说明还没抽干净。
2. **一切读取都走 `get_config()`，不在模块顶层缓存值。** 顶层 `X = get_config().y` 会在 import 时求值，
   宿主之后 `configure()` 的注入对它无效——这是抽库时最常见的「配置不生效」根因。
3. **全局单例 + 显式 `configure()`**，优于给几百个函数加 cfg 参数。测试用 `reset_config()` 复原。

## 四、默认参数陷阱：签名的 `= "default_bot"` 是冻结值

```python
def write_fact(statement, user_id: str = "default_bot")   #  导入时就固化了

def write_fact(statement, user_id: Optional[str] = None):   # 
    user_id = user_id or get_config().default_user
```

Python 的默认参数在**函数定义时**求值一次，之后再也不变。把它写成配置项的镜像字面量，
等于在模块 import 那一刻就把宿主后来的注入拍死了。凡是「默认值来自配置」的参数，一律 `None` 哨兵 + 函数体内回落。

## 五、搬家的正确姿势：脚本化改写 + 逐文件编译

**不要手工重写几千行**（改写过程会引入大量无声差异）。顺序固定：

1. `cp` 源码到新包目录。
2. **脚本**改 import：`from tools import x` → `from . import x`；`from tools.x import y` → `from .x import y`；
   同时改掉 `except ImportError:` 分支里的**裸模块名兜底**（`from memory_store import ...  # type: ignore`）——
   分支里的旧路径不报错、但走不到，是最隐蔽的残留。
3. **脚本**改 logger 名与路径出处。
4. 逐文件 `python3 -m py_compile` 一遍；然后**全量 import 一次**。

正则批量改写后必须回头 `grep 'from tools\|import tools\|type: ignore'` 复查残留，
不要相信「脚本说改完了」。

**`py_compile` 只查语法，不查名字。** 把 `reinforce_memory(...)` 改成 `synapse.reinforce(...)` 时漏改一处调用、
或删掉 `from .config import` 后忘了另一模块还在用 `logger_name`，`py_compile` **全部通过**——
这类 `NameError` / `UndefinedVariable` 只有真 import 一次或 LSP 静态诊断才报。
所以验证阶梯是 `py_compile` → **全量 `import`** → 跑测试，三步都不能省；
不要拿「编译都过了」当改完的证据，更不要把 LSP 报的 undefined variable 当成误报。

## 六、隐藏的跨仓依赖要一起抽，不能留桩

抽子系统时最容易漏的是**借住在业务仓库里的通用件**。判据：`grep 'from <业务根>'` 找出所有外部 import，
逐个问「它是通用能力还是业务逻辑」。

实例形态：记忆引擎按 `fact_id` 关联一份「突触账本」（置信度/状态/连续失败计数），而这份账本当时长在
业务的 `hy_memory_evolver.py` 里。它本身是通用机制（任何按使用结果调权重的系统都需要），只是恰好和
LLM 反思逻辑放在同一个文件。正确处理：把它抽成独立的 `synapse.py`，只依赖配置；
**不要**在新库里 `try: from 旧业务模块 import ...` —— 那等于让新库反向依赖旧业务，白抽。

抽的时候顺手清掉里面的业务默认值（如 `target: str = "<业务默认值>"` → `target: str = ""`）。

### 非 Python 的二进制依赖：grep 找不到，只能靠真跑暴露

`grep 'from <业务根>'` 只能发现 Python 层的依赖。**同类的第二类隐藏依赖是随仓携带的原生扩展**
（`.so` / 预编译二进制 / 放在 `<业务仓>/tools/vendor/` 下的第三方扩展）。它们不出现在任何 import 语句里，
静态扫描一律漏掉，只有当新库第一次真跑时才会以 `find_extension() → None` 的形态暴露。

处置：

- 把扩展一并复制进新包的 `vendor/`，并让查找路径**相对包自身**（`Path(__file__).parent / "vendor"`），
  不要写死业务仓的绝对路径。
- 查找顺序保留系统路径兜底，并在 README 里写明「本扩展是可选项，缺失时自动降级到纯 Python 实现」——
  否则下一个使用者会把「没有向量加速」当成 bug。
- 抽库前先问一句：这个子系统有没有**非文本形态**的运行时资产（模型权重、扩展库、模板二进制）？
  有就先 `cp` 过来，不要等它在新环境里报错才发现。

## 七、验收：新包自己能被独立构造和跑通

```python
from agentcore.memory import configure, MemoryConfig, write_fact, recall_facts
configure(MemoryConfig(data_dir=tmp_path))          # 不碰老库
write_fact("..."); recall_facts("...")               # 读写闭环
assert (tmp_path / "coding_memory_cv.db").is_file()  # 真的落了新目录
```

### 验收必须断言「召回命中」，不能只看「写入返回 ok」

这是抽库最容易骗过自己的地方：`write_fact` 返回 `{'ok': True, 'fact_id': ...}`，库文件也确实建了、
事实也确实在里面，但**召回 0 命中**——于是新库看着「跑通了」，实际核心能力是空的。

真实成因是**可选加速层的初始化顺序**：向量虚拟表（`vec_facts`）只在 `upsert` 里 `CREATE IF NOT EXISTS`，
而落向量的函数开的是**独立连接**。如果这条链路上没有一次调用顺带建过表，新连接里就是
`no such table`，异常被 `except: logger.debug(...)` 吞掉，向量静默写不进去；召回退化成纯字面匹配，
中文长句自然全不中。

三条纪律：

1. **可选加速层必须自带幂等初始化，不能依赖调用方的调用顺序。** 每个可能先被执行到的入口
   （包括写向量、建索引、批量导入）都要先 `ensure_table(conn)` 再动手。原仓能用只是「恰好有人先调过」，
   那不是契约。**注意：在入口里补 `ensure_table` 是方向而不是已验证的结论**——这类 bug 的表象与
   真实成因可能差一层（扩展加载成功 ≠ 虚拟表在**当前这条连接**上建成了，而向量写入恰恰开的是
   另一条连接），所以每补一处就必须重跑一次写入+召回，不能改完就声称修好。
2. **验证要用原文里的词，不要用近义改写。** 拿生成语句里出现过的词（`制动踏板`）去召回仍然 0 命中，
   才能证明问题在读取链路而不是在分词或语义匹配能力；用近义词查不中说明不了任何事。
3. **`empty_reason=no_match` 不等于「库里没有」。** 它只说明「按当前检索路径没匹配上」，
   与「没有数据」「索引没建」「扩展没加载」是三件事。看到 `no_match` 要接着查：表在不在、
   索引行数是多少、扩展函数能不能调到——把这三项作为召回类功能的标准自检。

对应的反例断言：写入后**必须**至少有一条查询能命中同一事实，命中不到就算失败，
不允许用「写入成功」交差；同样不允许在召回仍 0 命中时报「已实现」。

外加三类反例测试：

- 不传身份 → 落到 `default_user`，不是老业务名；
- 不传代际 → 进 `unknown_bucket`，不是被默认成「都适用」；
- `era_domains=()` 的部署里，代际标签不被写入（纯通用场景不该冒出代际维度）。

原仓这边**先不动**：新库能独立跑通后，再把原仓改成依赖新库并删掉旧实现——一次只动一侧，
两边同时改就无法判断失败是哪边引起的。

## 八、抽完要回写的三处

1. 新库的 README 写清「机制 vs 注入的约定」这张表，否则下一个使用者会重新把业务写回代码里；
2. 原仓的交接文档记一句「已抽到 <repo>，本仓改为依赖」，避免后来人二次实现；
3. 把这次的耦合清单（哪五类、各自参数化成什么）写进 skill，下次抽别的子系统直接照抄这张表。
