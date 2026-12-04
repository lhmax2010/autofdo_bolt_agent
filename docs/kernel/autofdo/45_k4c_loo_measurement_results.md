# K4c GCOV 留一稳健性评估

**RECOVERY_REQUIRED。** 完成 0 / 10 个三臂区块。

结束时间 2026-12-04T05:17:43.709-08:00。
最终登记提交 `2d9d2a7a424df1e57020aa716eec28a1da67c235`，2026-12-04T01:45:11.589-08:00 读回。 [42 号登记](42_k4c_registration.md)

首次启动的功能冒烟通过，正式计时完成 0 个区块。收尾检查把冒烟后的 GBS 活动当作正式区块失败，首轮因此停止并完成 PLAT 恢复。续跑沿用已核验的 B 臂冒烟及登记 `2d9d2a7a424df1e57020aa716eec28a1da67c235`，逐轮测量和区块统计的代码一致。首次续跑在主机校验时触发缺失导入错误，修正后离线通过全部收据核对。 [首次报告](43_k4c_loo_measurement.md) · [续跑核对](evidence/45-k4c/continuation.json)

停止点 `opening_temperature_and_measurement: Stop('collect: rc=0, missing marker=SNAPSHOT_OK')`。

恢复失败 `Stop('collect: rc=0, missing marker=SNAPSHOT_OK')`。

M6 的终态、清理及锁空闲在 2026-12-04T02:59:52.563-08:00 核实。自 PM 修订后等待 4567.3 s。 [交接收据](evidence/45-k4c/m6-handoff.json)

A = K-BASE，B = 全量 GCOV，C = GCOV-LOO。负值表示耗时下降。

无完整三臂区块，主、次终点均无估计或区间。

## PLAT 恢复与板锁


板锁继续由控制器持有。该状态下已停止板上操作。

[终态收据](evidence/45-k4c/terminal.json) · [逐轮原始文件索引](evidence/45-k4c/raw-index.json)
