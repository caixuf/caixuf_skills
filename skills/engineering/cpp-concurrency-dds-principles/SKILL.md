---
name: cpp-concurrency-dds-principles
description: "C++ 并发与 DDS 架构：多线程伪共享、内存序、零拷贝、环形缓冲。用户说「伪共享」「内存序」「DDS 零拷贝」「C++ 多线程竞态」时使用。"
version: 1.0.0
author: caixuf
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [C++, Concurrency, DDS]
---

# C++ 多线程与 DDS 中间件并发架构实战

本技能涵盖自动驾驶中间件与仿真并发设计原则。硬件微架构图、完整可编译 C++11/17/20 代码模板与 SPSC RingBuffer 源码见同目录 [references/cpp-examples-and-dds-details.md](references/cpp-examples-and-dds-details.md)。

## 技能定位

C++ 并发与 DDS 中间件架构原则：伪共享、内存序、零拷贝与环形缓冲，面向中间件与仿真并发设计。

## 触发条件

- 写或审 C++ 多线程、DDS 发布订阅、零拷贝数据通道时。
- 出现伪共享、内存序、竞态或吞吐抖动问题时。

## 工作流

1. 先量硬件约束与共享数据布局，定位伪共享与热点。
2. 按内存序速查选最弱够用的序，写清同步理由。
3. DDS 通道走零拷贝与环形缓冲，避开多容器并发坑。
4. 对照 Best Practices 速查规范逐项自检。

## 边界

- 只给原则与模板，不替具体业务定 QoS 参数；参数须按真实负载实测。
- 内存序放宽必须有测试或推理证据，不凭感觉。

## 一、硬件约束与内存并发要点

- **Cacheline 伪共享（64B）**：多核高频更新不同原子字段若落在同一缓存行，会触发 MESI RFO 缓存行颠簸（延迟从 ~1ns 飙升至 60~100ns）。所有高竞争原子变量/生产消费指针必须用 `alignas(64)` 独占缓存行。
- **原子实现与屏障**：RMW 原语对应 x86 `lock add`/`cmpxchg` 缓存锁；读写/乱序屏障依赖 `acquire`/`release`/`seq_cst` 语义。
- **SMT 与 NUMA**：同一物理核的两个超线程共享 L1/L2 Cache，实时关键任务避免跨容器竞争同一物理核或跨 NUMA Socket 访存。

## 二、C++ 内存序速查

| 内存序 | 语义与硬件屏障 | 典型场景 |
| :--- | :--- | :--- |
| `memory_order_relaxed` | 仅单操作原子性，无顺序约束 | 统计计数器、自增 ID |
| `memory_order_consume` | 数据流依赖读序 | RCU 读指针（多退化为 acquire） |
| `memory_order_acquire` | **读屏障**：后续读写不可重排至此读之前 | 锁 acquire、无锁消费读取 |
| `memory_order_release` | **写屏障**：此前读写不可重排至此写之后 | 锁 release、无锁数据发布 |
| `memory_order_acq_rel` | 兼具 acquire 与 release 屏障 | CAS 原子更新 |
| `memory_order_seq_cst` | 全局顺序一致性全屏障（默认） | 强一致默认同步 |

## 三、DDS 零拷贝与 SIL 多容器并发避坑

1. **SHM 零拷贝 4 步**：`data_writer->loan_sample()` 借出共享内存块 → 原地填充大负载（点云/图像） → 仅传递 Chunk 指针句柄 → 订阅端按原子引用计数回收。
2. **多容器并发“串行必过、并发偶发失败”根因**：多容器共享宿主机 L3 LLC/内存控制器 + SMT 超线程抢占 50Hz 状态轮询线程，导致 200ms 短边沿用例脱窗。
3. **SIL 并发四条设计铁律**：
   - 时序敏感 case（如 AES 边沿触发）独立划入整机独占 `part_serial` 分区；
   - 按物理拓扑绑定 CPUSet，超线程对归属同容器；
   - `/dev/shm` 按容器独立子目录挂载隔离（`$COMPOSE_DIR/shm_space:/dev/shm`）；
   - 最大安全并发容器数 $N = \max(1, \lfloor \text{Physical Cores} / 2 \rfloor)$。

## 四、Best Practices 速查规范

| 场景 | 推荐做法 | 严禁做法 |
| :--- | :--- | :--- |
| 共享原子计数/索引 | `alignas(64) std::atomic<T>` 隔离缓存行 | 紧凑排列多线程写字段引发伪共享 |
| 多锁获取 | `std::scoped_lock lock(m1, m2);` | 手动按不同顺序分别 `.lock()` |
| 条件变量等待 | `cv.wait(lock, [predicate]);` 带谓词 | 不带谓词等待（受虚假唤醒破坏） |
| 无锁状态发布 | `store(release)` + `load(acquire)` | 用 `volatile` 代替原子内存序 |
| DDS Listener 回调 | 仅入无锁队列，交由工作线程消化 | 在 DDS 回调内做重逻辑或阻塞 I/O |
| 实时线程绑定 | `pthread_setaffinity_np` + `SCHED_FIFO` | 与后台编译/监控混用同一核 |

## 详细参考

- `references/cpp-examples-and-dds-details.md`：硬件微架构图、完整可编译代码模板与 SPSC RingBuffer 源码。

## Changelog

- 2026-11-18: 按上下文渐进披露结构拆分为 L2 核心原则 + [references/cpp-examples-and-dds-details.md](references/cpp-examples-and-dds-details.md)（完整模板与架构图），L2 控制在 65 行内，信息零丢失。
- 2026-08-26: 初始版本，涵盖缓存拓扑、伪共享、C++ 内存序、DDS SHM 零拷贝及 SIL 多容器并发调优。
- 2026-12-13：自业务技能库同步通用版，业务案例与标识已脱敏泛化。
