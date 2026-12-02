# M6 L0 验收与 L1 前置停点

## L0 已通过

四个 ARM32 构建均退出 0。BASE 与 C_U 各自三个 DSO 的原始 ELF 和两次同输入重链逐字节一致。C_U、C_E 对 BASE 的 `config.h`、`ffbuild/config.mak` 和构建锁通过。普通 PGOGEN 对照 C_P 与 C_U 的构建锁在声明的时序选项归一后通过，两侧共同的 glibc 记录保留。 [完整构建与重链收据](evidence/v02/real-builds-glibc-provenance.json)

C_U 三个 DSO 的 LLD 收据逐库记录 `libclang_rt.profile-arm.a(InstrProfilingUtil.c.o)` 为解析 `atexit` 而从 `/usr/lib/libc_nonshared.a` 抽取 `atexit.oS`。安装归档与冻结 glibc-devel RPM 独立提取结果的 SHA 一致。三个 DSO 各排除一条精确匹配记录。C_E 的三个收据均没有需要排除的 glibc 记录。主线 315 项测试通过，release 的 27 项 L0 专项测试通过。 [真实归属收据](evidence/v02/real-builds-glibc-provenance.json)

| 构建 | GBS 墙钟（秒） | memory.peak（B） | 验收后回收（B） |
| --- | ---: | ---: | ---: |
| BASE | 192.707 | 2,028,363,776 | 307,257,344 |
| C_U | 184.849 | 1,998,360,576 | 342,917,120 |
| C_E | 166.117 | 1,948,606,464 | 307,933,184 |
| C_P | 259.100 | 1,886,572,544 | 235,700,224 |

四份 BUILD 共回收 1,193,807,872 B。最低 MemAvailable 为 16,789,000,192 B。逐次开工和结束的磁盘可用量、BUILD 实占用与锁释放记录在构建收据中。

三次普通 PGOGEN 与三次时序 PGOGEN 使用同一 BBB 60 帧输入，`cortex-a15` 每次均按单线程执行并通过 `av_get_cpu_flags()=0x3f`。按 DSO、函数和 CFG hash 比较完整计数向量。

| DSO | 两侧各有记录数 | 有差异的向量 |
| --- | ---: | ---: |
| libavcodec | 4,588 | 4 |
| libavformat | 1,076 | 0 |
| libavutil | 1,129 | 29 |

L0b **预估，非决定性**。BASE、L-OF、L-TL、L-BP 使用同一组冻结的 BASE 链接输入。ToS 1 帧、ToS 60 帧及未训练 Sintel 路径按 DSO 给出单次、三次并集、4 KiB 页、64 KiB 固定文件窗口、64 KiB VA 相位期望、假定对齐的 128 KiB 块以及地址跨度。相对 BASE 的减少比例也分别保留。 [QEMU 页数数据](evidence/v022/l0b-glibc-provenance.json)

## L1 在只读板上前置检查停止

2026-12-01 23:31:03 PST 取得 RPi4 板锁并进入 L1。型号为 Raspberry Pi 4 Model B Rev 1.5，`armv7l`，UID 5001，PLAT 内核 build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`。只读核对显示内存 cgroup v1、页大小 4096 B、debugfs 已挂载，`/opt` 在 mmcblk0p3 上使用 ext4。 [板上前置收据](evidence/v022/l1-preflight-stop.json)

板上 `fault_around_bytes` 的初始值和复查值均为 **4096**。设计 v0.2.2 §4.3 要求每个计时收据断言 **65536** 并保留原始 `read_ahead_kb`，本机原始 `read_ahead_kb` 为 128。此状态无法产生有效计时收据，按停止规则结束。所有板上操作为只读，最终 UID 仍为 5001，governor 仍为 `schedutil`。23:32:10 PST 释放板锁。 [设计第 4.3 节](00_design_v0.2.2.md#43-机制指标单独的机制运行不与计时运行混合) · [结束读回](evidence/v022/l1-final-readonly.txt)

冷态三态、压力网格、F 验证、C_E/C_U 的板上 E 列表、包装器与正确性、A/A 与参数封存尚未执行。L1 尚未验收，L2 尚未开始。
