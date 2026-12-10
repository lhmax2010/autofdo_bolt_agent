# M2b RPi4 S6–S7 · ARMv7 Thumb-2 正式结果

2026-12-10T03:23:15-08:00。已核验 1/36 区块。板锁已释放。

停止原因：

`RuntimeError("TimeoutExpired(['ps', '-e', '-o', 'pid=,ppid=,comm='], 10)")`

未作正式推断。

[测量、敏感性及终态收据](evidence/rpi4-s6s7-20261210/measurement.json)

## 早期准入与续跑记录

### 首次准入记录

2026-12-10T02:15:59-08:00。M2b 到达 **host admission / K5c custody**。本次板上正式区块 0/36，完整周期 0，技术重试 0。未连接设备、未提权、未取得板锁，板端部署与清理待办均为零。以下是停止时的主机收据。

```text
RuntimeError('RPi4 availability or registration changed during read-only preflight')
```

K5c 在 2026-12-10T01:13:15.696-08:00 写下 `RECOVERY_REQUIRED`，训练服务 PID 613551 仍独占 `board-rpi4.lock`。其 supervisor 状态为 `failed`。训练进程在错误路径保锁等待，不会因预计完成时间到达而自动交还。57 号报告记录了 K5c 实际使用的 `training-control/lease.json` 与既有校验器查找的 `board-lock.json` 不同，离线修正已通过。需要 PM 与内核会话确认恢复训练或安全交还；M2b 应在正式交还后重新核对现场身份。[内核停止报告](../../kernel/autofdo/57_k5c_results.md) · [M2b 停点收据](evidence/rpi4-s6s7-20261210/stop.json)

内核会话最后一次读数为序列号 100000004694d889、PLAT build-id 395733b9c917cb98309b39cc3ec379c03ac36b3f、UID 5001、schedutil、tryboot=0。M2b 没有现场复测。三臂各 22 个 RPM、S0–S5 六份收据、两份 profile 及从封存 RPM 提取的部署和调试 ELF 经 SHA 核验。登记提交 `be40a26ce90fd862382e9d8b0e9ee36871163a4f` 已从远端 main 读回。预定 36 区块，预计同时区间半宽 0.897%。[登记、原件核对与冻结序列](13_rpi4_s6_s7_registration.md)

| ToS 稳态墙钟 | RPi4 估计及 98.3333% 同时区间 | RPi4 判定 | RPi5 已发表点估计 |
|---|---|---|---:|
| PGO / BASE | 未测 | 未执行 | −1.241% |
| AFDO / BASE | 未测 | 未执行 | 未登记该直接对比 |
| PGO / AFDO | 未测 | 未执行 | −1.334% |

Sintel、PMU 可用性与计数、驻留页均未测。没有正式窗口可用于外部构建及分层敏感性分析。RPi5 数字沿用 06 号报告。[RPi5 原结果](06_rpi5_s6_s7.md)

| ARMv7 安装 DSO 的 .text（字节） | BASE | AFDO | PGO |
|---|---:|---:|---:|
| libavcodec.so.62.11.100 | 3,329,888 | 3,372,530 | 3,292,202 |
| libavfilter.so.11.4.100 | 157,104 | 157,088 | 140,848 |
| libavformat.so.62.3.100 | 537,600 | 534,304 | 504,096 |
| libavutil.so.60.8.100 | 399,426 | 403,784 | 366,536 |
| libswresample.so.6.1.100 | 57,344 | 57,616 | 47,792 |
| libswscale.so.9.1.100 | 444,636 | 444,300 | 363,970 |

## K5c 续跑状态校正

2026-12-10T02:17:17-08:00。前一版停点引用了原 K5c 控制器的收据，漏读了同一锁持有者下的恢复单元。K5c 的 PLAT 复核已于 02:08:15 PST 通过，旧 `RECOVERY_REQUIRED` 已解除。M2b 的 13 号登记、封存物和序列有效；M2b 已恢复为等待 K5c 完成交还，当前 0/36 区块。此前的停点收据保留。 [K5c 恢复及复核](../../kernel/autofdo/57_k5c_results.md)

## 主机观察器技术恢复

第 2 区块首次尝试期间，主机观察外部 SDB 客户端的 `ps` 命令在 10 秒超时。控制器将整个区块作废，清理私有部署并释放了板锁。该异常属于可恢复的技术失败，原封存登记和第 1 区块全部原始归档已复核。主机观察器已改为直接读取同一内核的进程表，继续识别定向 SDB 客户端和外部构建。恢复后重新核对身份、部署、正确性和预热，随后从第 2 区块第 2 次尝试开始；同一区块再次发生技术失败则停止。K5c 再次持锁期间继续排队。
