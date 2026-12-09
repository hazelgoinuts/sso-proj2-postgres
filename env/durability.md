# 提交持久性设置（所有对比配置共用）

- `fsync = on`，`synchronous_commit = on`，`full_page_writes = on`：PostgreSQL 18.7 默认值，所有正式对比都不改。
- `wal_sync_method = open_datasync`：PostgreSQL 在 macOS 上的默认值，用 `postgres -C wal_sync_method` 查得。
  它用 `O_DSYNC` 写 WAL。macOS 上这只保证数据交给了驱动器，**不**刷新驱动器自身的易失缓存，所以突然断电时，已确认的提交仍可能丢失。
- PostgreSQL 在 macOS 上提供 `fsync_writethrough`（`src/include/port/darwin.h` 在有 `F_FULLFSYNC` 时定义 `HAVE_FSYNC_WRITETHROUGH`），它对每次 WAL 刷写调用 `fcntl(F_FULLFSYNC)`，才是真正落盘。
- 本项目基线和所有优化版都用默认的 `open_datasync`，因为这是用户拿到的默认行为，比较时持久性保证相同。`fsync_writethrough` 的代价单独测一次，写进报告作为背景，不参与优化排名。
- 凡是降低持久性的改动（`synchronous_commit=off`、`fsync=off` 等），只作为“用持久性换性能”的权衡单独列出并写明代价，不算对等优化。
