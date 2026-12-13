# C++ 并发与 DDS 中间件代码示例与架构参考（L3 参考）

> 本文件收纳 [SKILL.md](../SKILL.md) 配套的硬件缓存拓扑/DDS 架构图、完整可编译 C++11/17/20 并发代码模板，以及 DDS DCPS 实体模型详情。

---

## 一、CPU 层次化缓存拓扑与 MESI / 内存屏障机制

```
+-------------------------------------------------------------------------------+
|                                  DRAM (主存, 60~100ns)                        |
+-------------------------------------------------------------------------------+
                                       ▲  (Memory Bus / RFO)
+-------------------------------------------------------------------------------+
|                           L3 Cache (末级缓存, 10~30MB, 10~15ns)               |
+-------------------------------------------------------------------------------+
                   ▲   MESI / MOESI 一致性总线   ▲
         +---------+---------+         +---------+---------+
         |     Core 0 (物理核)|         |     Core 1 (物理核)|
         | +---------------+ |         | +---------------+ |
         | | L2 Cache 512KB| |         | | L2 Cache 512KB| |
         | +---------------+ |         | +---------------+ |
         |  L1-D/I (~1ns)    |         |  L1-D/I (~1ns)    |
         |  Thread0  Thread1 |         |  Thread2  Thread3 |
         +-------------------+         +-------------------+
```

- **MESI 状态**：Modified / Exclusive / Shared / Invalid；64 字节缓存行伪共享导致交替 RFO 广播（Cacheline Ping-Pong），延迟从 1ns 退化至 60~100ns。
- **硬件屏障**：`sfence`（写刷新）、`lfence`（清空乱序读推测）、`mfence` / `lock`（全屏障）。

### 消除伪共享示例

```cpp
struct BadCounter {
    std::atomic<uint64_t> thread0_cnt{0}; // 同一 64B Cacheline
    std::atomic<uint64_t> thread1_cnt{0};
};

struct GoodCounter {
    alignas(64) std::atomic<uint64_t> thread0_cnt{0};
    alignas(64) std::atomic<uint64_t> thread1_cnt{0};
};
```

---

## 二、C++11/17/20 标准并发原语模板

### 2.1 `std::jthread` (C++20 协作式取消)

```cpp
#include <thread>
#include <chrono>

void worker(std::stop_token stoken) {
    while (!stoken.stop_requested()) {
        std::this_thread::sleep_for(std::chrono::milliseconds(20));
    }
}

int main() {
    std::jthread jt(worker);
    std::this_thread::sleep_for(std::chrono::milliseconds(100));
    jt.request_stop();
}
```

### 2.2 读写锁 `std::shared_mutex` (C++17)

```cpp
#include <mutex>
#include <shared_mutex>

class ThreadSafeState {
    mutable std::shared_mutex rw_mtx_;
    int state_value_{0};
public:
    int getState() const {
        std::shared_lock<std::shared_mutex> lock(rw_mtx_);
        return state_value_;
    }
    void updateState(int val) {
        std::unique_lock<std::shared_mutex> lock(rw_mtx_);
        state_value_ = val;
    }
};
```

### 2.3 条件变量与谓词防虚假唤醒

```cpp
#include <condition_variable>
#include <mutex>
#include <queue>

template <typename T>
class SafeQueue {
    std::queue<T> queue_;
    std::mutex mtx_;
    std::condition_variable cv_;
public:
    void push(T val) {
        {
            std::lock_guard<std::mutex> lock(mtx_);
            queue_.push(std::move(val));
        }
        cv_.notify_one();
    }
    bool wait_and_pop(T& val, std::chrono::milliseconds timeout) {
        std::unique_lock<std::mutex> lock(mtx_);
        if (!cv_.wait_for(lock, timeout, [this] { return !queue_.empty(); })) {
            return false;
        }
        val = std::move(queue_.front());
        queue_.pop();
        return true;
    }
};
```

### 2.4 Release-Acquire 无锁发布模式

```cpp
std::atomic<bool> is_data_ready{false};
int payload_data = 0;

void produce() {
    payload_data = 42;
    is_data_ready.store(true, std::memory_order_release);
}

void consume() {
    while (!is_data_ready.load(std::memory_order_acquire)) {
        std::this_thread::yield();
    }
    // 必然读到 payload_data == 42
}
```

---

## 三、DDS 架构、DCPS 并发模型与无锁环形队列

```
+-----------------------------------------------------------------------------------+
|                        Autonomous Driving Domain (ADAS)                           |
+-----------------------------------------------------------------------------------+
       │                                                               ▲
[ DDS DataWriter ]                                             [ DDS DataReader ]
       ▼                                                               │
+───────────────────────────────────────────────────────────────────────────────────+
|  Shared Memory (Iceoryx/FastDDS Posix SHM, Zero-Copy, alignas(64)) | UDP / IP     |
+───────────────────────────────────────────────────────────────────────────────────+
       ▼                                                               │
                         OS Kernel /dev/shm & CPU Scheduler (cpuset)
```

- **DCPS 实体**：`DomainParticipant`（独立通信线程与 EDP/PDP 发现）、`Publisher/DataWriter`、`Subscriber/DataReader`（配 `HistoryCache`）。
- **通知模型**：`Listener` 异步回调（严禁回调内阻塞） vs `WaitSet` 同步等待（可精控工作线程优先级）。

### 3.1 `alignas(64)` 无锁 SPSC RingBuffer

```cpp
#include <atomic>
#include <cstddef>

template <typename T, size_t Capacity>
class CacheAlignedSPSCQueue {
    static_assert((Capacity & (Capacity - 1)) == 0, "Capacity must be power of 2");
    T buffer_[Capacity];
    alignas(64) std::atomic<size_t> write_idx_{0};
    alignas(64) std::atomic<size_t> read_idx_{0};

public:
    bool push(const T& val) {
        const size_t w = write_idx_.load(std::memory_order_relaxed);
        const size_t r = read_idx_.load(std::memory_order_acquire);
        if ((w - r) >= Capacity) return false;
        buffer_[w & (Capacity - 1)] = val;
        write_idx_.store(w + 1, std::memory_order_release);
        return true;
    }

    bool pop(T& val) {
        const size_t r = read_idx_.load(std::memory_order_relaxed);
        const size_t w = write_idx_.load(std::memory_order_acquire);
        if (r == w) return false;
        val = buffer_[r & (Capacity - 1)];
        read_idx_.store(r + 1, std::memory_order_release);
        return true;
    }
};
```
