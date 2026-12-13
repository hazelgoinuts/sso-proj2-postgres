# PostgreSQL 在 Apple M3 Pro 上的多层性能优化（《系统优化》项目二）

报告：[`report/report.md`](report/report.md)（PDF：`report/report.pdf`，由 `scripts/make_pdf.sh` 用 pandoc 和浏览器的无头打印生成，不需要 LaTeX）。AI 使用记录：[`AI_USAGE.md`](AI_USAGE.md)。

## 环境要求

- Apple Silicon 的 Mac（结果在 M3 Pro、18 GiB、macOS 27.0.1 上测得，见 `env/machine-formal-C.txt`）。
- Xcode 命令行工具（Apple clang；本项目用 Xcode 16.1 的 clang 16.0.0，经 `/usr/bin/clang` 调用）。
- 带 matplotlib 的 python3。
- 网络：第一次运行要从 ftp.postgresql.org 下载 PostgreSQL 18.7 源码（23 MB，脚本校验 sha256）。
- 不需要 root。约 2 GB 磁盘空间。用端口 55432 和 `/tmp` 下的 Unix 套接字，不碰本机已有的 PostgreSQL。

## 一条命令重跑

```bash
git clone <本仓库> proj2 && cd proj2
scripts/run_all.sh formal-X          # 完整矩阵，约 1.5 小时
QUICK=1 scripts/run_all.sh check     # 只检查流程能走通，约 1 分钟
```

完整运行依次下载源码、编译 8 个变体、建 scale 50 的库、训练 4 份 PGO profile、跑 160 次测量、生成表和图。结果在 `data/raw/`（原始记录和每次运行的 pgbench 日志、计数器）、`data/processed/*formal-X*`（汇总表、对比表）和 `report/fig_*_formal-X.png`。

实际耗时（formal-C，12-10）：共 1 小时 31 分钟。下载、编译、建库和训练约 11 分钟；开始测量前最多等 10 分钟让背景负载降下来；测量约 70 分钟。`QUICK=1` 在一份全新 clone 里用时 1 分 7 秒。

运行期间要接电源、开着盖子、不使用这台机器。脚本自己会持有 `caffeinate`，并在每次运行前后检查供电状态和系统是否睡眠过，一旦变化就停下（`scripts/guard.sh`）。

## 哪些条件会让数字不同

- **供电**：电池供电时只读 TPS 约低 11.6%，每事务 CPU 开销不变。
- **低电量模式**：正式数据都在关闭时测得；开启时的影响没有量化。
- **背景负载**：每次运行都记录其他进程占用的核数（`bg_cores`）。formal-C 在 0.99–1.96 核之间。两次独立运行（formal-B、formal-C）之间，TPS 相差 2–6%，全部叠加的相对收益从 +54.2% 变成 +59.5%；背景负载降到约 0.4 核的安静试探里是 +53.9%，TPS 回到 formal-B 的水平；每事务指令、周期、用户态时间相差不超过 ±3.1%。所以复现时先比较每事务指标，再比较 TPS。
- **系统睡眠**：一旦进入暗唤醒，吞吐约减半。脚本会检测到并作废这一轮。
- **机器**：P 核和 E 核的数量决定 16 客户端时服务端能用多少核；换一台 Mac，绝对数字会不同。

## 公开前的脱敏

公开本仓库之前，对历史提交做了两件事，测量值一个都没有改：

1. **机械替换**（贯穿全部历史）：
   - **进程名**：每条记录的 `bg_top`（占用最多的 5 个背景进程）里，第三方应用和系统守护进程的名字换成了类别：`browser`、`terminal`、`other-app`、`system`。macOS 的 `WindowServer` 保留原名。每个进程的核数不变。
   - **主机名**：`env/machine*.txt` 里换成 `<hostname>`。
   - **绝对路径**：本机上仓库所在的目录换成 `<repo>`，出现在 pgbench 日志、`sample` 输出、编译选项和 `run_all.log` 里。
   - **内部协作痕迹**：去掉了只用于内部协作的交接清单，以及 AI 工具的产品名和会话编号。
2. **AI 使用说明只保留定稿**：`AI_USAGE.md`、报告第 10 节「AI 使用说明」，以及含该节的 `report/report.pdf`，只出现在最新提交里。更早的提交里这两处文稿和旧 PDF 已从历史中去掉，避免公开后还能点开旧写法。

每个历史提交的作者时间和提交时间都保持不变，所以「判定标准 `results/CRITERIA.md` 在第一条正式记录之前提交」仍然可以从提交历史核对。脱敏前后，用 `scripts/` 里的脚本从 `data/raw/results.jsonl` 重新生成的汇总表和对比表逐字节相同。

## 目录

| 路径 | 内容 |
| --- | --- |
| `scripts/run_all.sh` | 一键入口 |
| `scripts/build.sh`、`train_pgo.sh`、`init_pristine.sh` | 编译各变体、训练 PGO、建原始库 |
| `scripts/run_matrix.sh`、`bench.py`、`guard.sh`、`bgload.py` | 正式矩阵、单次测量、睡眠和供电检查、背景负载 |
| `scripts/summarize.py`、`compare.py`、`paired.py`、`detectable.py`、`repro_compare.py`、`report_tables.py`、`plot.py` | 从原始数据生成报告里的所有表和图 |
| `tools/pidctr.c` | 不用 root 按进程读指令数、周期数、CPU 时间（`proc_pid_rusage`） |
| `conf/` | PostgreSQL 配置：公共部分、默认、`shared_buffers=1GB`、真正落盘的 `fsync_writethrough`（只用于 2.5 节的对照） |
| `results/CRITERIA.md` | 判定标准，采正式数据之前写定 |
| `results/M0.md`–`M3.md` | 各阶段的结论和记录 |
| `env/` | 机器清单、各变体编译选项、持久性说明 |
| `data/raw/results.jsonl` | 每次运行一条记录，所有表都由它生成 |
| `third_party/` | 下载的 PostgreSQL 源码包（不入库） |
