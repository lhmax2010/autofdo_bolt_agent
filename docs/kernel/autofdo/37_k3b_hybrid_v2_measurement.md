# K3b HYB-v2 配对测量

[证据索引](evidence/37-k3b/index.json) · [K3a 封存与诊断](36_k3a_hybrid_v2_and_pipe_gap.md)

## 构建

K-BASE 源码加 0008，tip `3a2602c3e12c11c4bf32f2415b02fdf8fe1ee75a`。profile SHA-256 为 `749ea96ccb1f6593669d66a277cbb7f968ff22f97b4c84d555b57d28a097eb9b`。使用 armv7l GBS、冻结的 130 个 RPM、固定 KBUILD 身份、-kbase 和 -j2。资源限制为 6 GiB 上限、5 GiB high、200% CPU 配额、零 swap、nice 19 和 idle I/O。 [构建收据](evidence/37-k3b/logs/result.json)

GBS 退出码 0，墙钟 4403.5 秒，峰值内存 5.00 GiB。

普通版 build-id `c6a4060259308a0c8b5841ce323406ea6286aa49`，镜像 SHA-256 为 `cb554b0fcd2b496ee0499c69abb1b9ab60dc1e4061cf29451a7dde4b4a9690d6`。两种配置的编译 argv 只增加 profile 参数，版本串、模块 CRC、vermagic 与 K-BASE 一致。已清理的 S2 编译参考以 K1e 的逐对象日志与 K1a 归档的主机 .cmd 重建，沿用 S2 的完整对象集合核验。普通版核对 14,130 条 Module.symvers 和 52 个模块。 [ABI 与编译核验](evidence/37-k3b/artifacts/variant-verification.json)

前 20 个热 C 函数中 20 个有正值 AppliedSamples，11/11 个对应对象 .text 哈希变化。热区 559,656 B，冷区 261,552 B，388 个对象带 call-graph profile，共同文本输入节 2,891 项中有 2,887 项位置改变。 [消费](evidence/37-k3b/artifacts/arm-rpi4/consumption/results.json) · [布局](evidence/37-k3b/artifacts/arm-rpi4/layout.json)

| 变体 | .text B | .rodata B | .data B | .bss B | 对齐余量 B | 2 MiB 档位 | zImage B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| K-BASE | 20,049,052 | 5,158,333 | 1,874,160 | 592,080 | 922,468 | 20 | 14,965,104 |
| HYB-v2 | 20,159,252 | 5,119,213 | 1,874,160 | 589,392 | 812,268 | 20 | 15,031,288 |

## 恢复后的部署前核对

前次连接停点已归档于提交 `7b4cd2b7`。本轮沿用此前通过的构建、主机核验和原预登记。板锁内验明 Raspberry Pi 4 Model B Rev 1.5、armv7l、原 PLAT build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`、UID 5001，tryboot.txt 指向 `zImage-kbase`。启动分区只读清点 418 个文件，原有 413 个文件 SHA 全部匹配。核对后恢复 root off。 [恢复核对](evidence/37-k3b/board/resume-preflight/passed.json) · [逐文件清单](evidence/37-k3b/board/resume-preflight/boot-a.sha256)

## 正式比较

**支持 H1。** pipe 为预登记主指标，耗时变化 -3.194%，bootstrap 95% CI -3.447% 至 -2.936%，按 ε=1% 判为更快。

AB/BA 种子 20261130，预登记 SHA-256 为 `9adb41fb941740e2d1bd1158404bad97d25f22c9e1d4aaf74765cccee49478c4`。10 个跨启配对，比较配对 log 比，20,000 次 block bootstrap，经 expm1 还原。负值表示耗时下降。各变体分别相对 K-BASE 配对，布局对照是单一随机布局的量级参照。 [预登记](evidence/37-k3b/board/preregistration.json)

| 基准 | K-AFDO | K-AFDO-GCOV | K-AFDO-R1 | K-AFDO-HYB | HYB-v2 | 布局对照 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pipe | -0.077% | -7.027% | -1.109% | +0.176% | -3.194% | +1.453% |
| mmfault | -1.984% | -1.288% | -0.736% | +0.048% | -1.231% | +0.270% |
| tmpfs | -1.434% | -1.688% | -0.565% | -0.946% | -2.172% | +0.498% |
| syscall | -1.562% | -1.619% | -1.913% | +0.863% | -1.039% | -0.740% |
| forkexec | +0.114% | -3.168% | +1.352% | +1.154% | +0.132% | +0.499% |
| tos | -0.274% | -0.040% | +0.232% | +0.069% | +0.122% | +0.086% |

| HYB-v2 基准 | bootstrap 95% CI | t 95% CI | 判定 | 标记轮 BASE / 候选 |
| --- | --- | --- | --- | ---: |
| pipe | -3.447% 至 -2.936% | -3.508% 至 -2.878% | 更快 | 0 / 0 |
| mmfault | -1.821% 至 -0.603% | -1.977% 至 -0.480% | 不确定 | 0 / 0 |
| tmpfs | -2.877% 至 -1.558% | -2.980% 至 -1.357% | 更快 | 0 / 0 |
| syscall | -1.162% 至 -0.910% | -1.193% 至 -0.884% | 不确定 | 0 / 0 |
| forkexec | -0.324% 至 +0.596% | -0.428% 至 +0.695% | 等价 | 0 / 0 |
| tos | -0.177% 至 +0.470% | -0.271% 至 +0.516% | 等价 | 0 / 0 |

forkexec 的 A/A 偏差为 +0.462%，bootstrap 95% CI +0.158% 至 +0.807%。其余基准逐项报告，主判定仅使用 pipe。

| 内存读数 | K-BASE 中位 KiB | HYB-v2 中位 KiB | 配对差中位 KiB | 最小至最大 KiB |
| --- | ---: | ---: | ---: | --- |
| MemTotal | 3976472.0 | 3976476.0 | +4.0 | +4 至 +4 |
| MemFree | 3322224.0 | 3389664.0 | +28470.0 | -133276 至 +144376 |
| MemAvailable | 3458564.0 | 3460980.0 | +7006.0 | -39732 至 +50848 |
| Slab | 51664.0 | 51004.0 | -216.0 | -1668 至 +1840 |
| KernelStack | 3568.0 | 3524.0 | -20.0 | -144 至 +120 |
| PageTables | 5486.0 | 5436.0 | -28.0 | -364 至 +244 |

## 机制计数

计数固定 CPU3。表内为配对几何变化，正式判定仅使用计时结果。原 K-AFDO 为 5 个计数配对，其余各 3 个。cycles:k 和 instructions:k 限于内核态。r01 为 L1I refill，r02 为 L1I TLB refill，r10 为分支误预测，三项均使用 perf 默认事件域。

### pipe

| 变体 | cycles:k | instructions:k | r01 | r02 | r10 |
| --- | ---: | ---: | ---: | ---: | ---: |
| K-AFDO | -0.096% | -1.309% | +15.645% | -34.783% | -2.543% |
| K-AFDO-GCOV | -5.316% | -5.817% | -23.594% | -28.318% | -27.689% |
| K-AFDO-R1 | +0.775% | -0.935% | +14.960% | -25.202% | -11.357% |
| K-AFDO-HYB | +0.255% | -5.271% | +6.490% | -27.244% | -19.030% |
| HYB-v2 | -1.973% | -4.859% | +14.029% | -38.502% | -32.016% |

### mmfault

| 变体 | cycles:k | instructions:k | r01 | r02 | r10 |
| --- | ---: | ---: | ---: | ---: | ---: |
| K-AFDO | -1.509% | -4.177% | -45.489% | -40.183% | -40.552% |
| K-AFDO-GCOV | -1.472% | -5.736% | -74.374% | -34.198% | +32.392% |
| K-AFDO-R1 | -1.594% | -4.284% | -17.623% | -26.466% | +26.337% |
| K-AFDO-HYB | -0.763% | -5.487% | -55.812% | -18.044% | +76.549% |
| HYB-v2 | -1.747% | -4.571% | -27.385% | -31.889% | +18.524% |

## 首启和运行条件

PLAT 开工 5 分钟温度中位为 54.043°C。首启 57.71 秒恢复首条 SDB 命令，身份、cmdline、规范化 FDT、10 个共享模块、HDMI、日志、D-Bus、PMU 与三项冒烟验收通过。 [首启收据](evidence/37-k3b/board/afdo-first.json)

有效启动 26 次，最小／中位／最大安静等待 30.30、70.89、86.10 秒。PLAT 发令温度 55.50、57.45、61.35°C，窗口起跑温度 54.04、56.97、59.40°C，窗口最高 56.97、59.40、62.32°C，冷却等待 4.09、4.10、14.15 秒。计时频率 1500000.00、1500000.00、1500000.00 kHz。rsts 分布 {'0x20': 26}，共享 SDB 服务重启 0 次。

技术失败和重试 {'host_build_overlap': 2}。13 组已验收配对内均未检出主机构建。构建持独占 host 锁，计时与部署持共享锁，RPi4 独占锁从部署前保持到 PLAT 回验。 [板锁收据](evidence/37-k3b/board/board-owner.jsonl)

第 2 组首次尝试因主机构建重叠判为技术失败并已回到 PLAT，于 2026-12-01T05:41:42.163-08:00 启用独占等待者优先。已验收收据 SHA 在切换前后相同，RPi4 板锁连续持有。配对开始前同时核对内核 flock 队列和仍打开同一锁文件的 workflow 等待收据。让出仅发生在配对之间。恢复共享锁后按原协议执行安静、温度与频率门禁。 [切换收据](evidence/37-k3b/board/priority-handoff.jsonl)

| 配对 | 让出 | 恢复共享锁 | 初次等待者 PID | 收据 |
| --- | --- | --- | --- | --- |
| formal/block-02/attempt-02 | 2026-12-01T05:41:49.512-08:00 | 2026-12-01T07:01:45.883-08:00 | 896371 | [收据](evidence/37-k3b/board/formal/block-02/attempt-02/host/writer-priority.jsonl) |
| formal/block-03/attempt-01 | 2026-12-01T07:25:01.708-08:00 | 2026-12-01T07:32:23.009-08:00 | 1069623 | [收据](evidence/37-k3b/board/formal/block-03/attempt-01/host/writer-priority.jsonl) |
| formal/block-04/attempt-01 | 2026-12-01T07:56:25.394-08:00 | 2026-12-01T08:05:01.874-08:00 | 1072830 | [收据](evidence/37-k3b/board/formal/block-04/attempt-01/host/writer-priority.jsonl) |
| formal/block-05/attempt-01 | 2026-12-01T08:28:22.309-08:00 | 2026-12-01T08:38:04.197-08:00 | 1072830 | [收据](evidence/37-k3b/board/formal/block-05/attempt-01/host/writer-priority.jsonl) |

终态为 PLAT，build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`，UID 5001，tryboot 指向 zImage-kbase。原有 413 个 boot_a 文件 SHA 一致，空闲 1,374,208 B。 [终态身份](evidence/37-k3b/board/final-owner/plat.json) · [清单](evidence/37-k3b/board/finish-verify/receipts/after.sha256)

## BUILD 自动收尾

收尾在 PLAT 回验和释放板锁后取得主机独占锁。开工可用内存 23.71 GiB，I/O full avg60 为 1.58%。资源单元墙钟 1101.2 秒，内存峰值 5.00 GiB。 [资源收据](evidence/37-k3b/logs/retention-host.jsonl)

内核入口提取和 SHA 核验 13,790 项，已删除该阶段的 BUILD 树，按原树占用计 6,942,380,032 B，新复制 2,056,056,832 B 保留物。保留物逐项 SHA、调试 ELF 身份与薄归档路径已写入收据。 [提取与删除清单](evidence/37-k3b/artifacts/build-retention.json) · [验收绑定](evidence/37-k3b/artifacts/accepted-k3b.json)
