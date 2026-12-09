# PostgreSQL 在 Apple M3 Pro 上的多层性能优化（项目二报告）

> 草稿。所有数字由 `scripts/summarize.py` 从 `data/raw/results.jsonl` 生成，正文只引用实测值。

## 1 研究意义与问题

（OLTP 数据库是典型的真实负载；pgbench 的 TPS 与 p95 延迟对应业务吞吐和尾延迟。）

## 2 实验环境与方法

### 2.1 环境
见 `env/machine.txt`、`env/durability.md`。服务端与 pgbench 同机运行，与课上 Redis 案例使用独立客户端机器不同，影响见 2.4。

### 2.2 负载
### 2.3 测量方法与指标
- 业务指标：TPS、p95 延迟（由每事务日志计算）。
- 系统指标：服务端进程的指令数、周期数、P 核占比、用户态/内核态 CPU 时间（`proc_pid_rusage` V6，见 `tools/pidctr.c`）；等待事件（`pg_stat_activity` 采样）；调用栈（macOS `sample`）。
- 读不到的计数及原因。
### 2.4 噪声与判定标准

## 3 基线测量与瓶颈分析

## 4 优化

### 4.1 编译器层：LTO 与 PGO
### 4.2 数据库配置层
### 4.3 （第三层，视分析结果）

## 5 验证：消融、叠加与回退检查

## 6 与相关工作对比

## 7 局限性

## 8 复现方法

`scripts/run_all.sh`
