# M6 L3 · A 族正式计时

A 族按已封存的 64 区块 Williams 序列、区块固定效应联合模型和调整 t 区间独立执行。两处安装位置通过计时前的 48 次 oracle 核对。完成前 6 区块后在第 7 区块前让行。等待收据记录了 M2b 独占锁、同机其他构建及板上阶段预约。第 7 区块 11:33:47 PST 取得板锁，复核平台原值后恢复。64 个正式区块全部完成，技术重试 0。完成 C4 稳态后于 13:41 PST 清理。 [区块 7 等待](evidence/l3-a-20261202/board-measure-measure-A-block-007-host-lock.json) · [64 区块原件 SHA](evidence/l3-a-20261202/raw-index.json)

## C4

| 对比 | 相对时间 | 调整 t 区间（99.1667%） | 记录结论 |
| --- | ---: | ---: | --- |
| ToS 单帧冷启动 | -13.666% | [-17.362%, -9.805%] | faster |
| Sintel 保留输入单帧 | -17.783% | [-18.706%, -16.850%] | faster |
| ToS 稳态，A-OF 对 A-DEF | +0.512% | [-0.045%, +1.073%] | 未证明 1% 非劣 |

稳态有 11 对完整区块，标记和缺失均为 0。C4 的调整后上界超过 +1%，登记判定为 **未建立**。A 族无入选臂，本次没有入选臂的 F 机制诊断。BCa 覆盖检查未通过，不用于判定。 [完整联合与逐对结果](evidence/l3-a-20261202/formal-analysis.json) · [稳态结果](evidence/l3-a-20261202/steady-result.json)

终态 UID 5001，governor schedutil，RPM 计数 1233，boot_id 与开工一致，清理待办 0。平台原值为 4096 和 128，板锁已释放。 [RPi4 终态](evidence/l3-a-20261202/board-measure-final-state.json)

P1 仍在链接诊断后的停点。P 族等待 M2b RPi4 S5 和 §6.2 入场核对。A 族完成时 P1 尚无正式计时，48 小时计时条件尚未满足。

入场复核返回 `waiting-for-S5`，C5 与 C6 均为 pending，截止计时为 null。 [P 族入场收据](evidence/l3-a-20261202/p-admission.json)
