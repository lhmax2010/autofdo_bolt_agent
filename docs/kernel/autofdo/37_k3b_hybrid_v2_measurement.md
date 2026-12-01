# K3b HYB-v2 配对测量

[证据索引](evidence/37-k3b/index.json) · [K3a 封存与诊断](36_k3a_hybrid_v2_and_pipe_gap.md)

**停止于 board 门禁。** 状态收据记录原因和已执行步骤。 [停点收据](evidence/37-k3b/pipeline-state.json)

## 构建

K-BASE 源码加 0008，tip `3a2602c3e12c11c4bf32f2415b02fdf8fe1ee75a`。profile SHA-256 为 `749ea96ccb1f6593669d66a277cbb7f968ff22f97b4c84d555b57d28a097eb9b`。使用 armv7l GBS、冻结的 130 个 RPM、固定 KBUILD 身份、-kbase 和 -j2；6 GiB 上限、5 GiB high、200% CPU 配额、零 swap、nice 19 和 idle I/O。 [构建收据](evidence/37-k3b/logs/result.json)

GBS 退出码 0，墙钟 4403.5 秒，峰值内存 5.00 GiB。

普通版 build-id `c6a4060259308a0c8b5841ce323406ea6286aa49`，镜像 SHA-256 为 `cb554b0fcd2b496ee0499c69abb1b9ab60dc1e4061cf29451a7dde4b4a9690d6`。两种配置的编译 argv 只增加 profile 参数，版本串、模块 CRC、vermagic 与 K-BASE 一致。已清理的 S2 编译参考以 K1e 的逐对象日志与 K1a 归档的主机 .cmd 重建，沿用 S2 的完整对象集合核验。普通版核对 14,130 条 Module.symvers 和 52 个模块。 [ABI 与编译核验](evidence/37-k3b/artifacts/variant-verification.json)

前 20 个热 C 函数中 20 个有正值 AppliedSamples，11/11 个对应对象 .text 哈希变化。热区 559,656 B，冷区 261,552 B，388 个对象带 call-graph profile，共同文本输入节 2,891 项中有 2,887 项位置改变。 [消费](evidence/37-k3b/artifacts/arm-rpi4/consumption/results.json) · [布局](evidence/37-k3b/artifacts/arm-rpi4/layout.json)

| 变体 | .text B | .rodata B | .data B | .bss B | 对齐余量 B | 2 MiB 档位 | zImage B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| K-BASE | 20,049,052 | 5,158,333 | 1,874,160 | 592,080 | 922,468 | 20 | 14,965,104 |
| HYB-v2 | 20,159,252 | 5,119,213 | 1,874,160 | 589,392 | 812,268 | 20 | 15,031,288 |

## 板上停点

部署前已锁定随机种子 20261130、N=10 正式配对和 3 个机制计数配对，H1 为 pipe 在 ε=1% 下判为更快。预登记 SHA-256 为 `9adb41fb941740e2d1bd1158404bad97d25f22c9e1d4aaf74765cccee49478c4`。 [预登记](evidence/37-k3b/board/preregistration.json)

RPi4 板锁取得后，设备专用 sdb connect 返回 0 但正文报连接失败。随后第一条只读 PLAT 温度探测报 target not found。主机已有到目标的路由，3 个 ICMP 探测均无回复，TCP 26101 超时，主机共享 SDB 服务仍在监听。可确认的是目标端点从主机不可达，板端电源、联网状态和 sdbd 状态需要现场证据。 [SDB 连接](evidence/37-k3b/board/target-connect/connect.stdout) · [TCP](evidence/37-k3b/board/connection-diagnostic/tcp.json) · [ICMP](evidence/37-k3b/board/connection-diagnostic/ping.json)

本阶段停在启动前的只读检查，部署、root on、tryboot、正式配对和机制计数均未开始。因此没有本轮板端终态身份或 H1 判定。确认本轮无板上写入和重启后释放本任务的板锁。BUILD 树已保留，自动收尾等板上验收通过后执行。 [板锁收据](evidence/37-k3b/board/board-owner.jsonl)
