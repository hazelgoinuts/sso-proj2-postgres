# PostgreSQL 在 Apple M3 Pro 上的多层性能优化（项目二报告）

> 草稿。正文数字都来自 `scripts/summarize.py`、`scripts/compare.py` 和 `scripts/report_tables.py` 生成的表（`data/processed/`），表名在每处引用旁注明。

主结果是 `formal-C`：12 月 10 日 19:29 起，在一份全新的 git clone 里用 `scripts/run_all.sh` 从零跑完，包括编译、建库、PGO 训练、全部矩阵和出图。条件是接电源、低电量模式关闭、背景负载有记录。`formal-B` 是同日 05:12–05:36 在原仓库跑的第 1 块前 4 轮，条件同样是接电源、低电量模式关闭，但没有记录背景负载。它用作对照：两次独立运行逐项对比，就是本项目可复现性的证据（第 8 节）。

## 1 研究意义与问题

OLTP 数据库是最常见的在线业务负载之一：用户的每次下单、查询都变成一笔短事务，业务方关心的是每秒能处理多少笔（吞吐，TPS）和最慢那部分请求要等多久（尾延迟，p95）。本项目用 PostgreSQL 18.7 和它自带的压测工具 pgbench，在一台 Apple M3 Pro 笔记本上完成一个完整的「测量 → 分析 → 优化 → 验证」循环，回答三个问题：

1. 服务端的时间到底花在哪里：CPU 计算、等客户端、读页面，还是提交时写日志？
2. 在不同软硬件层次上各能拿回多少：编译器层（ThinLTO、PGO）和应用访问/数据库配置层（预备语句、缓冲池大小）。
3. 优化是否只对被针对的负载有效：在另一种负载上会不会变差？

## 2 实验环境与方法

### 2.1 环境

- 硬件：Apple M3 Pro，5 个性能核（P 核，L2 16 MB）+ 6 个能效核（E 核，L2 4 MB），18 GiB 内存，缓存行 128 B，页大小 16 KB。
- 系统：macOS 27.0.1（Darwin 27.0.0，xnu-13432）。SIP 开启，全程不用 root。
- 编译器：Xcode 16.1 的 Apple clang 16.0.0；所有变体用同一个编译器、同一组 configure 选项（`--without-icu --without-readline`），只改优化选项。
- 软件：PostgreSQL 18.7 源码（sha256 已校验），安装在项目目录内，独立数据目录，端口 55432，只用 Unix 套接字。用户自己的 PostgreSQL 17（端口 5432）在整个实验期间保持运行、未被访问，视为背景噪声。
- 完整清单：`env/machine-formal-B.txt`；每个变体的编译选项：`build/inst/<变体>/BUILDINFO`。

**服务端与压测端同机运行。** 课上的 Redis 案例用独立的客户端机器；本项目只有一台机器，pgbench 和 PostgreSQL 共享 11 个核。影响有两点：pgbench 自己要占 1–2.6 个核（实测，见 3.3），服务端可用的核更少；客户端与服务端的往返走本机 Unix 套接字，没有网络延迟，所以绝对延迟比跨机部署低。为此每次运行都单独测量 pgbench 的 CPU 占用，用来判断压测端是不是瓶颈。

### 2.2 负载

- **只读（主负载）**：pgbench `-S`，每笔事务按主键查一行 `pgbench_accounts`。
- **TPC-B 类读写（回退检查）**：pgbench 默认脚本，每笔事务 3 次 UPDATE、1 次 SELECT、1 次 INSERT。
- 数据规模 scale 50（500 万账户行，数据库 755 MB）。每次运行都从同一个原始数据目录用 APFS 写时复制克隆出来，跑完删除，所以每次运行起点相同，也不占额外磁盘。
- 选只读做主负载的理由（M1 数据）：每事务指令数的运行间变异系数只有 0.23%，编译器层的效果看得清；TPC-B 的时间被提交路径主导（`XLogFlush` 占后端时间约 21%），而且它的绝对值取决于 macOS 上 WAL 不刷驱动器缓存这一点（2.5 节）。
- 并发点：只读主点 16 个客户端（CPU 饱和，TPS 已接近平台），第二点 4 个客户端（服务端加压测端不超过 5 个 P 核）；TPC-B 用 8 个客户端。理由见 3.2。

### 2.3 测量方法与指标

- **业务指标**：TPS 和 p95 延迟，从 pgbench 的逐事务日志（`-l`）计算。
- **服务端 CPU 计数**：用 `proc_pid_rusage(RUSAGE_INFO_V6)` 按进程读取，不需要 root（`tools/pidctr.c`）。在测量窗口开始和结束时各采一次所有服务端进程，求差：
  - 指令数、周期数，以及其中在 P 核上的部分 → P 核 IPC 和 E 核 IPC 分开计算；
  - 用户态和内核态 CPU 时间 → 每事务用户态 µs、每事务内核态 µs；
  - 可运行时间 → 排队等核时间 = 可运行时间 − CPU 时间。
- **压测端**：同一窗口采 pgbench 进程的同样计数。
- **等待事件**：测量期间每 100 ms 查一次 `pg_stat_activity`（只在分析运行里开，正式矩阵不开，避免额外负载）。
- **调用栈**：macOS `sample` 对一个后端采样，用 `scripts/sample_inclusive.py` 算每个函数的包含式占比。

计数器的校验：
- 周期数是真实核心周期：16 条相互依赖的加法每轮理论 16 周期，实测 16.1。
- 指令数和周期数**包含内核态**：每次 `write(/dev/null)` 系统调用计到约 1.14 万条指令。因此编译器层的直接证据是每事务**用户态** CPU 时间，以及每事务指令数（编译选项不改内核，差值只来自用户态）。
- 可运行时间包含在核上运行的时间：22 个忙循环进程抢 11 个核时，每个进程 2 秒窗口里 CPU 0.86 秒、可运行 2.01 秒。

**读不到的计数**：缓存缺失、分支预测失败、Top-down 分类。macOS 上读这些要么需要 root（`kperf`、`dtrace`、`powermetrics`），要么需要 Instruments，而本机 `xctrace` 一启动就被系统杀掉（`Killed: 9`）。报告里的微体系结构分析因此只用指令数、周期数、IPC 和调用栈占比。

### 2.4 噪声控制与判定标准

见 `results/CRITERIA.md`，在采正式数据之前定下：

- 接电源，低电量模式关闭；每次运行前后记录供电状态。整个矩阵持有一个 `caffeinate -dimsu`，每次运行前后比较内核的睡眠时间戳，状态一变或系统睡过一次，这一轮作废（`scripts/guard.sh`）。这条规则来自一次事故：M2 期间 Mac 在两次运行之间的空隙进入睡眠，之后以暗唤醒模式继续，吞吐约减半；那几次运行已作废并单独存档。
- 每个配置 5 次，各配置按轮交替运行。
- 效果成立 = 中位数差大于两组各自半极差之和，且两组 5 次的取值区间不重叠。不成立的照样报告，写成「无法与噪声区分」。
- 背景负载：每次运行记录测量窗口内服务端和 pgbench 以外所有进程平均占用的核数（`bg_cores`，由测量窗口首尾两次 `ps -A` 快照的 CPU 时间求差得到，不需要 root），以及占用最多的 5 个进程。formal-B 和更早的数据没有这一项。矩阵开始前先等背景负载降到 0.5 核以下，最多等 10 分钟。
- 作废规则改过一次，改在 formal-C 第一条记录之前：
  - 原规则：一轮里只要有一次运行的 `bg_cores` 超过 1.0 核，这一轮就作废，并立即重跑一次。
  - 改动原因：19:19–19:29 等待期间，背景负载一直在 1.6–2.7 核（WindowServer 约 0.5，浏览器渲染进程约 0.4–0.56，执行实验的 AI 代理所在的终端应用约 0.13–0.28），没有降下来过。按原规则，每一轮都会作废重跑，总时长会超出可用的时间窗口。
  - 新规则：一轮里有一次运行的 `bg_cores` 超过 max(1.0 核, 本组已有记录中最安静一次的 `bg_cores` + 1.0 核)，这一轮作废并立即重跑一次。重跑的那一轮不论负载多少都保留。「本组已有记录中最安静一次」在每轮结束时，从当时已经写入的记录（含本轮、不含已作废的轮次）里取最小值，不是等整组跑完后再算。这条规则只作废明显的突发负载（例如 Spotlight 补索引），稳定的背景负载靠 `bg_cores` 如实报告。

### 2.5 提交持久性

所有参与比较的配置都保持 PostgreSQL 默认的 `fsync=on`、`synchronous_commit=on`、`full_page_writes=on`、`wal_sync_method=open_datasync`。在 macOS 上，`open_datasync` 只把 WAL 交给驱动器，不刷新驱动器自身的易失缓存；真正落盘要用 `fsync_writethrough`（`F_FULLFSYNC`）。实测换成 `fsync_writethrough` 后，TPC-B 从约 1.85 万 TPS 降到 936 TPS，p95 从 0.57 ms 升到 14 ms，62% 的等待在 `LWLock:WALWrite`（M1 探索数据，低电量模式下单次运行）。本项目不改持久性设置，降低持久性的改动只作为权衡讨论（`env/durability.md`）。

## 3 基线测量与瓶颈分析

### 3.1 时间花在哪里

只读负载、8 个客户端、O2 构建，对一个 pgbench 后端做 `sample`，按函数统计包含式占比（`data/raw/m1-explore/*r101*.sample.txt`，`scripts/sample_inclusive.py`）：

| 去处 | 占后端墙钟时间 |
| --- | --- |
| 等客户端发下一条查询（`secure_read → kevent`） | 42% |
| 执行器（`PortalRun`） | 20%，其中读缓冲区 `ReadBufferExtended` 14.6%、`pread` 9.6% |
| 规划（`pg_plan_query`） | 16% |
| 解析 + 语义分析（`raw_parser` + `parse_analyze_fixedparams`） | 约 9% |

同一时期的等待事件采样：CPU 46%、ClientRead 38%、IO:DataFileRead 17%。这一节的数据来自 M1 的探索阶段（电池供电，低电量模式开启），只用来定方向。

由此得到三条线索：
1. 每次查询都要重新解析和规划，这部分约占 25%，查询文本却始终不变。
2. 默认的 shared_buffers 是 128 MB，装不下 755 MB 的库，热页要经 `pread` 从 OS 页缓存再拷一次。
3. 剩下的 CPU 花在 PostgreSQL 自身的代码路径上（执行器、B 树查找、缓冲区管理），编译器层能作用的就是这一部分。

TPC-B 的情况不同：`CommitTransaction` 占 22%，其中 `XLogFlush` 21%、`pwrite` 17%、`semop` 14%（等 WALWrite 锁）。服务端约一半的 CPU 时间在内核态。

### 3.2 并发与 P/E 核

只读并发扫描，正式条件，每点 1 次（`data/processed/summary_m2-probe.md`）：

| 客户端 | TPS | P 核 IPC | E 核 IPC | P 核指令占比 | 服务端平均核数 | pgbench 平均核数 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 42387 | 2.61 | – | 1.00 | 0.69 | 0.19 |
| 4 | 131712 | 2.13 | 0.64 | 0.99 | 3.03 | 0.97 |
| 8 | 177522 | 1.75 | 0.91 | 0.82 | 5.35 | 1.73 |
| 16 | 223303 | 1.72 | 1.00 | 0.75 | 6.92 | 2.08 |
| 24 | 228410 | 1.75 | 0.98 | 0.78 | 6.84 | 1.81 |

- 总 IPC 混合了 P 核和 E 核，所以分开报告。并发超过 P 核数后，E 核执行的指令占到 20–25%，而 E 核的 IPC 只有 P 核的 55–60%。
- P 核自己的 IPC 也从 2.61 降到 1.72，说明下降不完全来自 P/E 混合，还有核间争用（共享缓存、锁、缓冲区映射）。缺少缓存缺失计数，这一点无法进一步拆分。
- 16 个客户端时 TPS 已接近平台，24 个只多 2%，服务端约占 7 个核。所以主测点取 16：这时 CPU 饱和，每事务省下的 CPU 会直接变成 TPS。第二测点取 4：服务端加压测端不超过 5 个 P 核，几乎不用排队等核。

### 3.3 压测端

pgbench 的 4 个线程在 16 个客户端时合计约 2.1–2.3 个核，每个线程约 0.55 个核，没有跑满。所以只读主测点的 TPS 不是被压测端限住的。可是全部优化叠加之后，pgbench 要用到 3.4 个核（formal-B），机器上 11 个核里留给服务端的更少了。因此叠加后的 TPS 是「服务端 + 压测端」共同的结果，报告里每张表都给出两边各占的核数。

### 3.4 优化方向的依据

| 观察 | 对应的优化 | 层次 |
| --- | --- | --- |
| 解析 + 规划约占后端时间 25%，查询文本不变 | 应用改用预备语句（`-M prepared`），只解析、规划一次 | 应用访问 |
| `pread` + 读缓冲区约占 15%，库大于缓冲池 | `shared_buffers=1GB`，整个库放进缓冲池 | 数据库配置 |
| 剩余 CPU 在 PostgreSQL 自身代码里，服务端用户态约占 59% | ThinLTO（跨文件内联）、PGO（按实测热度布局代码、优化分支） | 编译器 |
| 并发超过 P 核数后后端被调度到 E 核 | 只降级压测端，把 P 核让给服务端 | 操作系统调度（试探，见 4.3） |

## 4 优化

### 4.1 编译器层：ThinLTO 与 PGO

主矩阵里的 PGO 使用 `all` 这份 profile。它的训练负载是只读和 TPC-B 两种负载，各用原样和调优后两种配置，所以**训练负载里包含了被测负载**，测出的是 PGO 在「训练与使用一致」时的效果。第 5 节第 4 块是它的对照：只用一种负载训练出的 profile（`sel`、`tpcb`、`stack`）放到其他负载和配置上测。

第 1 块的第 5 轮比前 4 轮晚了几个小时：05:38 电源被拔掉，那一轮按判定标准作废，接回电源后整轮重跑。重跑的仍是 16 个配置完整的一轮，按同样的交替顺序进行。
### 4.2 应用访问与数据库配置层
### 4.3 调度层（试探，未采用）

macOS 不给非 root 进程提供 CPU 亲和性或提权，唯一能用的手段是降低某个进程的 QoS。我们只降低压测端，想让服务端多拿 P 核。测试条件：只读，16 个客户端，3 轮交替（`data/processed/compare_m2-taskpolicy.md`）。

| pgbench 的调度策略 | TPS | 服务端 P 核指令占比 | 服务端排队等核（秒/窗口） | pgbench 核数 |
| --- | --- | --- | --- | --- |
| 默认 | 234954 | 0.70 | 24.0 | 2.26 |
| `taskpolicy -c utility` | 219463（−6.6%，成立） | 0.78 | 10.1 | 2.37 |
| `taskpolicy -b` | 206660（−12.0%，成立） | 0.79 | 13.7 | 2.60 |

服务端确实拿到了更多 P 核，排队时间少了一半以上，每事务用户态 CPU 也降了 5.6%。但压测端被压到 E 核后自己成了瓶颈，总 TPS 下降。在不用 root 的前提下，这一层得不到净收益，所以只作为分析证据和负面结果记录。

## 5 验证：消融、叠加与回退检查

## 6 与相关工作对比

（待正式结果填入后对照。可对照的公开测量，数字均出自原文：）
- Peter Eisentraut，“PostgreSQL LTO battle”（2024-09）：PostgreSQL 16.4，macOS 14，clang-18 / gcc-14，开 LTO 后 pgbench TPS 提升约 3–5%。http://peter.eisentraut.org/blog/2024/09/03/postgresql-lto-battle
- Tomas Vondra，“Playing with BOLT and Postgres”：pgbench 只读、单客户端、scale 1，BOLT 优化后提升 30–40%；用 `-M prepared` 的 profile 去优化 `-M simple` 负载，收益明显变小，说明 profile 的训练负载很重要。https://vondra.me/posts/playing-with-bolt-and-postgres
- Amit Langote（2022-05）：pgbench `-S`，单客户端，simple 协议平均延迟 0.058 ms，prepared 0.031 ms。https://amitlan.com/2022/05/16/param-query-partition-woes.html
- Tomas Vondra，“Performance archaeology: OLTP”：数据装进 shared_buffers 的只读负载上，`-M prepared` 的吞吐比 simple 高约 50%（44 核服务器）。https://vondra.me/posts/postgres-performance-archaeology-oltp
- LLVM issue #124601：在 AWS Graviton（m7g）上对 PostgreSQL 17.2 用 BOLT，只读 64 客户端从 91k 降到 73k TPS，说明布局优化也可能变差。

## 7 局限性

- **单机、同机压测**：pgbench 和服务端抢同一组核。TPS 是这台机器上「服务端 + 压测端」的系统吞吐，不是服务端单独的上限。
- **微体系结构证据有限**：没有 root、Instruments 不可用，读不到缓存缺失、分支预测失败和 Top-down 分类；编译器层的收益来源只能用指令数、周期数、IPC 和调用栈占比去推断，不能直接归因到 I-cache 或分支预测。
- **笔记本的测量噪声**：频率随温度和负载变化，P 核/E 核由系统调度，不能绑核（macOS 不提供不经 root 的 CPU 亲和性）。用交替运行、5 次重复和预先定下的判定标准来应对，并把 P 核占比、排队时间作为协变量报告。
- **持久性语义**：默认的 `open_datasync` 在 macOS 上不刷驱动器缓存。TPC-B 的绝对数字只在这一语义下成立；换成真正落盘的 `fsync_writethrough`，瓶颈完全变成刷盘（2.5 节）。
- **磁盘接近写满**：实验期间系统数据卷已用 97%。TPC-B 每组 5 次里常有一次慢运行，可能与此有关，未验证。
- **数据规模**：scale 50（755 MB）能装进内存。数据远大于内存时，瓶颈会变成 I/O，本报告的结论不直接适用。
- **没有做 BOLT**：Homebrew LLVM 里没有 `llvm-bolt`，而且 BOLT 对 Mach-O 的支持有限。

## 8 复现方法

一条命令从零复现：

```bash
git clone <本仓库> proj2 && cd proj2
scripts/run_all.sh <tag>
```

`run_all.sh` 依次完成以下步骤：
1. 下载并校验 PostgreSQL 18.7 源码。
2. 编译 O2、ThinLTO 和插桩版。
3. 初始化 scale 50 的原始库。
4. 训练 4 份 PGO profile，编译 PGO 和 ThinLTO+PGO 各变体。
5. 运行正式矩阵（`scripts/run_matrix.sh`）。
6. 生成汇总表、对比表和图。

运行环境：需要 Xcode 命令行工具和带 matplotlib 的 python3，不需要 root。全程要接电源、开着盖子，并且不要使用这台机器。

主结果 formal-C 就是这样产生的：在一份全新的 clone 里执行上面的命令，从零完成。formal-C 和独立运行的 formal-B 逐项对比，见 `data/processed/repro_formal-B_vs_formal-C.md`（`scripts/repro_compare.py`）。

这次从零重跑发现了一个复现缺陷，已经修正：全新 clone 里没有 `third_party/` 目录，下载步骤会失败，现在 `run_all.sh` 会先创建这个目录。
