# K4c GCOV 留一稳健性评估

**STOP。** 完成 0 / 10 个三臂区块。

结束时间 2026-12-04T02:56:15.114-08:00。
最终登记提交 `2d9d2a7a424df1e57020aa716eec28a1da67c235`，2026-12-04T01:45:11.589-08:00 读回。 [42 号登记](42_k4c_registration.md)

停止点 `opening_temperature_and_measurement: HostOverlap('host GBS/rpmbuild activity during measurement block')`。

M6 的终态、清理及锁空闲在 2026-12-04T02:25:43.902-08:00 核实。自 PM 修订后等待 2518.6 s。 [交接收据](evidence/43-k4c/m6-handoff.json)

A = K-BASE，B = 全量 GCOV，C = GCOV-LOO。负值表示耗时下降。

无完整三臂区块，主、次终点均无估计或区间。

## PLAT 恢复与板锁

复核得到 PLAT build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`，boot-id `61d41325-beb8-4982-b2a2-15b9e166e0a5`，UID 5001，tryboot=0，perf_event_paranoid=2。governor 为 `{'/sys/devices/system/cpu/cpufreq/policy0': 'schedutil'}`，cmdline、413 个原始启动文件和两个模块目录的 SHA 均一致。boot_a 剩余 1,431,552 B，tryboot 配置指向 zImage-kbase。 [恢复收据](evidence/43-k4c/final/passed.json)

板锁释放时间 2026-12-04T02:56:15.114-08:00。

[终态收据](evidence/43-k4c/terminal.json) · [逐轮原始文件索引](evidence/43-k4c/raw-index.json)
