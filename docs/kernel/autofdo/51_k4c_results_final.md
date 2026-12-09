# K4c 留一训练最终分析

有效区块 **6/10**，终态 **RECOVERY_REQUIRED**。A 为 K-BASE，B 为全量 GCOV，C 为 GCOV-LOO。

前六个区块沿用已验收收据。第七区块从第一臂按 42 号锁定顺序重新开始。12 月 8 日上午第 4、5 次尝试均因主机构建重叠作废。本轮从第 6 次尝试开始，保留历史收据。主机验收时限 600 秒，nice 0、普通 I/O。首次计时前主机技术失败触发整块重试，连续第二次触发停止。仅复用已有共享 SDB 服务。 [42 号登记](42_k4c_registration.md)

停止原因 Stop('directed SDB connection to RPi4 unavailable')。交还结果 UnboundLocalError("cannot access local variable 'ref' where it is not associated with a value")。

三项 pipe 对比、次要终点与收益保留比例尚无完整登记样本。

本轮检测到 UID 0 偏离 0 次，五分钟复核后准予重试 0 次，整区块技术作废 0 次。前次开工窗口另有一次偏离。

本次产生 0 份板端归档，其中 SHA 已核对 0 份，确认已清理板端副本 0 份。

[本次终态](evidence/51-k4c-evening/terminal.json) · [本次收据索引](evidence/51-k4c-evening/archives.json) · [上次交还收据](evidence/51-k4c-night/terminal.json)

## 12 月 8 日晚　入场身份核对

19:43 PST，对登记地址 192.168.108.26:26101 的三次定向探测中，两次 shell 成功，两次均返回序列号 `10000000b50f1ec9`、UID 5001。登记的目标序列号为 `100000004694d889`。该地址有响应，无法确认登记的 RPi4；未进一步读取设备或修改状态。

第 7 区块未开始，保留 6/10。晚间计时技术重试和区块作废均为 0，未发现 UID 0。上午两次主机构建重叠已单独归档。pipe 三项估计、区间和收益保留比例等待足额有效区块。

控制器在载入交还清单前就遇到了身份门禁。其异常处理引用了尚未赋值的 ref，因此终态还记录了 UnboundLocalError。PLAT 终态未获核验，最后一次已验证交还是上午 10:04:09 PST。本次恢复锁继续持有，K5b 与 E4 尚未交接。[入场原始回显、SHA 与持锁终态](evidence/51-k4c-evening-admission/identity.json)

## 换回登记板后的核对

定向会话读取到登记序列号 100000004694d889。20:18:27 PST 在原恢复锁下完成 PLAT 全项复核，boot-id 为 c4756c31-1006-41a4-a18e-4d3c172aac9b。UID 5001、root off、schedutil、perf_event_paranoid=2、tryboot=0、U-Boot cmdline、418 个启动文件与只读 p6 清单均一致。42、53 号连接补充已从 main 读回。20:18:57 PST 新控制器取得板锁并再次确认入场状态。保留 6 个有效区块，从第 7 块第一臂继续。

[完整复核](evidence/51-restored-admission/verified-recovery/passed.json) · [异常路径回归](evidence/42-dec08-serial/test-result.txt)
