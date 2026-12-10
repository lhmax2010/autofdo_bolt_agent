# M2b RPi4 ARMv7 Thumb-2 · S6–S7 正式测量登记

登记时间 2026-12-10T02:15:51-08:00。只使用原 S0–S5 构建。六阶段收据、三臂各 22 个 RPM、从这些 RPM 提取的部署库和目标 debug ELF 已逐项核对。BASE、AFDO、PGO 共用原 spec `735dfd6889208068ab8f89c35c5576f63583c03e09c796bc9d3b04aef7ef20ef` 和 FFmpeg 源码 `5fe76358596f66e955f005094e6f34ca525ab23d`，构建锁按封存收据核对。PGO profdata 为 `05171082558d2bc7706a85255832f4c6bb83618f9b3cdd4cf9250179c0bef221`，AFDO profile 为 `bab0130ccf4b72952092cfbdcd0c19b820bb2e85cb7843d9ecff667225be8485`。[SHA 核对](evidence/rpi4-s6s7-20261210/seal.json)

## 负载、区块和推断

以 ToS 720p 60 秒为主要输入，Sintel 1080p 60 秒单列补充。在 CPU3 单线程运行与 RPi5 相同的 GStreamer 链，`filesrc ! qtdemux ! h264parse ! avdec_h264 max-threads=1 ! video/x-raw,format=I420 ! fakesink sync=false`。每个安装位置、每份计时输入、每臂先预热两次，每个正式区块每臂每输入测一次完整解码墙钟。正式计时前后用流式 I420 字节数和 SHA 对照 BBB、ToS、Sintel 的封存 oracle，逐轮核实加载路径。温度起跑门限 58°C，记录频率、温度与可读的低压告警。保留 PLAT 原 governor。 [RPi5 方法](06_rpi5_s6_s7.md)

三个预定比较依次为 PGO/BASE、AFDO/BASE、PGO/AFDO。墙钟相对变化用百分比表示，负值表示更快。ToS 用 Bonferroni /3 双侧 98.3333% 同时 t 区间。上界严格低于 −1% 判更快，两端严格位于 ±1% 内判等价，其余不确定。Sintel 同口径单列，作为补充。按输入拟合对数墙钟，含区块、臂及分类顺位固定效应，区块是独立重复单位。每 6 区块用全套三臂 Williams 序列，区块顺序按种子 20261210 冻结，每个会话 × 安装位置层均有完整周期。36 区块中四层的周期数依次为 2、1、1、2（one/A、one/B、two/A、two/B）。另报告各层、外部构建有无和遥测标记敏感性。构建与计时重叠只做标记。外部 SDB 客户端访问本板使整个区块作废。正式计时结束前只核验健康与身份。

RPi5 ToS 30 个 PGO/BASE 配对的对数差标准差为 0.021311；A3 正式分析的 78 个区块，稳态联合模型残差乘 √2 后为 0.009300。取二者较大值，用双侧临界值和保守的 N−1 自由度估算半宽。24、30、36 区块分别预计 1.130%、0.994%、0.897%。登记上限 **36 区块（6 周期）**，预计半宽仍高于 0.5%。A3 的 ToS 每轮中位数 29.2 秒，以每区块六次运行、Sintel 更高的解码量及部署、预热、oracle、PMU 估算，板上总时长约 4–7 小时，另计排队、传输与技术重试。 [计划及序列](evidence/rpi4-s6s7-20261210/plan.json) · [RPi5 原始结果索引](evidence/rpi5-stage-c/index.json) · [A3 正式结果](../m6/30_a3_results.md)

## 机制、门禁与收尾

正式墙钟结束后做独立 ToS 机制运行，每臂五次，旋转臂序。UID 5001，在 `armv8_cortex_a72` 上逐项探测 `cpu_cycles`、`inst_retired`、`l1i_cache_refill`、`br_mis_pred`，用 perf 的 `/u` 限用户态。仅用实际支持的事件；保留探测原文、计数、有效运行比例。描述性报告计数中位数、臂间比值、运行库 .text 和稳态 mincore 驻留页。

K5c 交还后取得原共享板锁。仅复用原 SDB server，每次连接首先核对硬件序列号 `100000004694d889`。检验 ARMv7 PLAT GNU build-id `395733b9c917cb98309b39cc3ec379c03ac36b3f`、root off 与 UID 5001、schedutil、tryboot=0。全程不改变平台设置。每次部署时 /opt 至少空闲 200 MiB 和 5,000 inode，并对 /opt 和 tmpfs 分别按实际文件字节、inode 加 10% 余量检查。私有部署、tmpfs 媒体与本次临时收据绑定所有权，回拉与 SHA 核对后清理。

断开后等待 300 秒，仅向登记设备 connect 一次，失败即停止；成功并核对序列号后，按技术重试从未完成区块起点继续。同一区块连续两次技术失败停止。异常退出从上个已核验区块之后恢复，保留所有失败尝试。身份、正确性、资源或收尾门禁失败时中止并记原文。控制器每分钟更新心跳，终态复核、清理、释放板锁后自动发布结果并读回。
