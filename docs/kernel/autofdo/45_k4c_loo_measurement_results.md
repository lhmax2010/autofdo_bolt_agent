# K4c GCOV 留一稳健性评估

**RECOVERY_REQUIRED。** 完成 0 / 10 个三臂区块。

结束时间 2026-12-04T05:17:43.709-08:00。
最终登记提交 `2d9d2a7a424df1e57020aa716eec28a1da67c235`，2026-12-04T01:45:11.589-08:00 读回。 [42 号登记](42_k4c_registration.md)

首次启动的功能冒烟通过，正式计时完成 0 个区块。收尾检查把冒烟后的 GBS 活动当作正式区块失败，首轮因此停止并完成 PLAT 恢复。续跑沿用已核验的 B 臂冒烟及登记 `2d9d2a7a424df1e57020aa716eec28a1da67c235`，逐轮测量和区块统计的代码一致。首次续跑在主机校验时触发缺失导入错误，修正后离线通过全部收据核对。 [首次报告](43_k4c_loo_measurement.md) · [续跑核对](evidence/45-k4c/continuation.json)

第 1 区块前四次尝试均检测到主机构建重叠，按登记剔除整次尝试，保留原始收据。第 5 次尝试通过主机门禁，A 臂启动后向 `/opt/afdo_agent` 保存模块标识时收到 `No space left on device`，正式计时未开始。普通重启后的恢复取证同样因该目录无法创建文件或子目录而停止。两份板端原始错误及四次重叠事件已留存。 [停点原始收据](evidence/45-k4c-stop-details/storage-stop.json)

M6 终态及清理首次于 2026-12-04T02:25:43.902-08:00 核对通过，自 PM 修订后等待 2518.6 s。续跑前再次核对交接。 [首次交接](evidence/43-k4c/m6-handoff.json) · [续跑交接](evidence/45-k4c/m6-handoff.json)

A = K-BASE，B = 全量 GCOV，C = GCOV-LOO。负值表示耗时下降。

无完整三臂区块，主、次终点均无估计或区间。

## PLAT 恢复与板锁

在 2026-12-04T05:16:27-08:00 发出普通重启。76.1 s 后重新取得 SDB 会话，新 boot-id 为 `ee3d780e-816a-412f-a90d-458cabcd212b`。PLAT 的 build-id、UID、perf_event_paranoid、governor 和文件清单终态未能完成复核。最后一份写入回执显示 tryboot.txt 指向 zImage-kbase。 [重启及最后一次配置回执](evidence/45-k4c-stop-details/storage-stop.json)

板锁继续由控制器持有。该状态下已停止板上操作。

[终态收据](evidence/45-k4c/terminal.json) · [逐轮原始文件索引](evidence/45-k4c/raw-index.json)
