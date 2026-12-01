# M2b RPi4 执行记录

2026-11-30 PST 开始 RPi4 ARMv7 Thumb-2 验收。已核对 [M2b 设计第 3 条](01_design.md) 的先后顺序，[K1f-3](../../kernel/autofdo/28_k1f_3_formal_compare.md) 已完成，RPi5 的 [S0–S7](06_rpi5_s6_s7.md) 已验收。工作流基线为 `9cbbfff6`，包含 `165df47c` 的流式封存。

## S0 停止点

21:54:39 PST 获得 `temp/board-rpi4.lock` 的独占锁。初始 SDB 列表无获批目标 `192.168.108.26:26101`。只对该目标执行 disconnect/connect，返回：

```text
error: remote target '192.168.108.26:26101' not connected
error: failed to connect to remote target '192.168.108.26'
```

随后针对同一 serial 的只读身份命令退出 1，报 `target not found` 与 `serial number '192.168.108.26:26101' wrong`。**S0 板子可达性门禁失败**。armv7l、PLAT build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`、`tryboot.txt` 指向 `zImage-kbase` 均无法实机核验。21:55:06 PST 释放板锁。共享 SDB 服务保持原 PID 156576。没有建立板上 shell、改动板上状态或生成清理待办。本轮未取得板上的 UID、governor、RPM 数或已有清理状态。 [只读探测与锁收据](evidence/rpi4-initial-gate/) · [SHA-256](evidence/rpi4-initial-gate/SHA256SUMS)

## 已核对的主机输入与未到达阶段

- AFDO 输入沿用 M1 锁定 SHA `bab0130ccf4b72952092cfbdcd0c19b820bb2e85cb7843d9ecff667225be8485`。本轮未启动 profile 使用或转换。
- 设计规定 `compiler-rt-22.1.8-4.1.armv7l`。RPi5 恢复记录中核查过的 ARMv7 备用包 `22.1.8-1.6` 本地副本仍在，SHA-256 `f8228b43c73a2e0b94cff958525f0d0b4a14631bc1b933345388c01ed2a4e625` 匹配，历史证据记录 raw profile 版本 10。本轮在板子门禁失败后停止，尚未为 RPi4 锁定原包或裁决替代包，也未创建冻结仓库。 [原登记与包证据](01_design.md) · [备用包及格式核对](03_rpi5_runtime_recovery.md)
- 开工观察到既有 GBS 与 rpmbuild 进程，`/home` 可用 80,139,874,304 B，MemAvailable 为 18,377,016 kB。本任务未获取 host 锁、未发起构建，构建前的两小时磁盘等待未开始。

| 阶段 | 状态 |
| --- | --- |
| S0 | 板子可达性失败 |
| S1–S5 | 未到达。无四变体构建、训练 profraw、封存 profdata、消费审计或 oracle |
| S6–S7 | 未到达。无测量计划、配对轮次、机制计数或验收结果 |
| 自动收尾 | 无本任务 BUILD 树，删除 0 B |

M1 历史对照为 ToS AFDO 相对 BASE **−1.92%**。本轮无新的测量可供比较。 [M1 验收](../m1/05_m1_board_e2e.md)
