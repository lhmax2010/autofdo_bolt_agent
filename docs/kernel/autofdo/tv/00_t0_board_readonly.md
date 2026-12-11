# T0 · Novatek 产品 TV 板只读调查

**平台已确认是 KantSU2E / Novatek NT72671D，实物身份未确认。** 2026-12-11 04:53–04:54 PST，在 SDB 序列号 `192.168.108.25:26101` 读到此型号，cmdline 含 `kantsu2e-2.0G-Builtin`。端点与报告 08 一致。报告 08 和原 TV13 的报告 09 记录了相同型号、相同镜像和相同内核构建，三次 cpuinfo 的 Serial 均为 `0000000000000000`。SDB 的 TCP 序列号随地址变化，设备列表中的附加字段 `0` 也不能区分实物。报告 10、12–15 的 PMU 实验属于原 TV13，11 号报告记录的是 RPi4 启动链。[报告 08](../08_board_etm_probe_192.168.108.25.md) · [报告 09](../09_board_probe_192.168.108.13.md) · [报告 15](../15_tv13_direct_skid_and_r11.md)

| 核对项 | 08 · 原 .25 | 09–15 · 原 TV13（身份基线为 09） | T0 · 当前 .25 |
|---|---|---|---|
| SDB 端点 | 192.168.108.25:26101 | 192.168.108.13:26101 | 192.168.108.25:26101 |
| 设备树型号 | Novatek NT72671D | Novatek NT72671D | Novatek NT72671D |
| Tizen 镜像 BUILD_ID | T-KSU2EJAKUC-0101-PERF-202611171009 | 同 08 | **T-KSU2EJAKUC-0101-PERF-202612110333** |
| 内核 release / 编译时间 UTC | 6.12.60 / 2026-11-16 20:15:36 | 同 08 | **6.12.60 / 2026-12-10 13:22:51** |

## 板端实测

| 项目 | 普通用户 owner（UID 5001）的观测 |
|---|---|
| 身份与硬件 | Tizen 10.0.0 TV，armv7l，SMP PREEMPT。`/proc/version` 明示 **Clang 22.1.8、LLD 22.1.8**。Cortex-A53 r0p4，cpuinfo 枚举 0–3。`nproc` 缺失，online 为 0–3，`getconf _NPROCESSORS_ONLN` 为 4。MemTotal **1,602,220 kB**，MemAvailable **1,120,280 kB**。09 的 MemTotal 为 1,601,972 kB，相差 248 kB。完整 uname、cpuinfo 和 cmdline 见原始记录。 |
| 内核配置 | **/proc/config.gz 不存在**，与 08、09 一致。GCOV_KERNEL、GCOV_PROFILE_ALL、DEBUG_FS、KALLSYMS、MODULES、MODULE_SIG*、STRICT_KERNEL_RWX、CC_IS_CLANG、CLANG_VERSION、THUMB2_KERNEL、CPU_FREQ*、LTO*、IKCONFIG* 的配置文本均未取得。编译器、已挂载 debugfs、已加载模块和 cpufreq 另有运行态证据。 |
| debugfs | `/sys/kernel/debug` 存在，debugfs 已挂载（rw,relatime），owner 可列顶层。`ls -ld /sys/kernel/debug/gcov` 返回路径不存在。当前镜像未提供此 GCOV 导出入口。 |
| 存储 | eMMC 为 7,634,944 KiB。两份 `uImage` 各 **26 MiB**。cmdline 指定 `partition_ab=a`，平台根映射到 p18，经 dm-verity 读取 EROFS。仅凭槽标记和同名分区，无法确定引导器本次实际加载了哪份 uImage。p21 的 /opt 及根 overlay 共享容量，df 报可用 **2.9G**。分区表见下节。 |
| 模块 | lsmod 有 **74** 条模块记录。使用绝对路径 `/sbin/modinfo` 后取得下表。首次按 PATH 调用失败，另一个已加载的 `sim` 无法由 modinfo 按名定位。 |
| CPU 频率与温度 | 四核均为 performance，可选 500、1350 MHz，当次 scaling_cur_freq 均为 **1350 MHz**。与 09 的 governor、频率相符。`/sys/class/thermal` 不存在，无法从 thermal zone 读取类型和温度，09 也未取得温度。 |
| 后台负载 | 主采集的 load1 从 **27.39** 到 **27.92**。ps 前 15 项含采集自身的 ps 和 sh。其余以 zram_bgrecompd（6.1%）、printk（2.7%）、PQ_MPFW_TASK（1.7%）居前。这些是进程生存期平均 CPU 占比。各连接首尾见下表，完整 15 项见附件。 |
| 板测工具 | 路径和版本通过 command -v、ls、RPM 包归属取得。/usr/bin/gzip 为 **1.3.12-1.171**，/usr/bin/xz 为 **5.8.1-1.67**，另有 dd、taskset、gst-launch-1.0。既有 pipe 为 `perf bench sched pipe`，当前 owner 的 PATH 未发现 perf、独立 pipe、mmfault、forkexec、empty。TV13 早期的 root 私有 perf 不能证明当前工具可用。本次未运行基准。 |

### 内核分区及容量

`/dev/block/by-name` 不存在。`/dev/disk/by-partlabel` 下多条符号链接在 owner 下报 Permission denied；直接核查这些链接目标**需要 root**。sysfs 的分区 uevent 可读，按 DEVNAME 与 /proc/partitions 连接后得到全部 28 个分区。下表容量为 #blocks × 1 KiB，MiB = #blocks / 1024。另见附件中的完整 mount、df -h 和 /proc/partitions。

| 设备 | PARTNAME | #blocks | MiB |
|---|---|---:|---:|
| /dev/mmcblk0p1 | ddr.init | 512 | 0.5 |
| /dev/mmcblk0p2 | ddr.init | 512 | 0.5 |
| /dev/mmcblk0p3 | seret.bin | 4608 | 4.5 |
| /dev/mmcblk0p4 | seret.bin | 4608 | 4.5 |
| /dev/mmcblk0p5 | uImage | 26624 | 26 |
| /dev/mmcblk0p6 | uImage | 26624 | 26 |
| /dev/mmcblk0p7 | dtb.bin | 1536 | 1.5 |
| /dev/mmcblk0p8 | dtb.bin | 1536 | 1.5 |
| /dev/mmcblk0p9 | sign.bin | 64 | 0.0625 |
| /dev/mmcblk0p10 | sign.bin | 64 | 0.0625 |
| /dev/mmcblk0p11 | VD-HEADER | 64 | 0.0625 |
| /dev/mmcblk0p12 | secos.bin | 8192 | 8 |
| /dev/mmcblk0p13 | secos.bin | 8192 | 8 |
| /dev/mmcblk0p14 | secos_drv.bin | 3072 | 3 |
| /dev/mmcblk0p15 | secos_drv.bin | 3072 | 3 |
| /dev/mmcblk0p16 | NONE | 2048 | 2 |
| /dev/mmcblk0p17 | NONE | 12288 | 12 |
| /dev/mmcblk0p18 | platform.img | 1740800 | 1700 |
| /dev/mmcblk0p19 | platform.img | 1740800 | 1700 |
| /dev/mmcblk0p20 | systemrw.img | 20480 | 20 |
| /dev/mmcblk0p21 | data.img | 3986176 | 3892.75 |
| /dev/mmcblk0p22 | factory_peq.img | 12288 | 12 |
| /dev/mmcblk0p23 | factory_peq.img | 12288 | 12 |
| /dev/mmcblk0p24 | EMTOKEN.bin | 64 | 0.0625 |
| /dev/mmcblk0p25 | NONE | 2048 | 2 |
| /dev/mmcblk0p26 | seret.bin.golden | 4608 | 4.5 |
| /dev/mmcblk0p27 | ddr.init.golden | 512 | 0.5 |
| /dev/mmcblk0p28 | reserved | 2048 | 2 |

### 模块 ABI 与签名

| 已加载模块 | modinfo -F vermagic | signer | sig_key | sig_id |
|---|---|---|---|---|
| hid_logitech_hidpp | 14293732, perf SMP preempt mod_unload ARMv7 p2v8 | 空 | 空 | 空 |
| pms_proc_entry | 14293732, perf SMP preempt mod_unload ARMv7 p2v8 | 空 | 空 | 空 |
| hid_generic | 14293732, perf SMP preempt mod_unload ARMv7 p2v8 | 空 | 空 | 空 |
| usbhid | 14293732, perf SMP preempt mod_unload ARMv7 p2v8 | 空 | 空 | 空 |

四个样本的 filename、vermagic、signer、sig_key、sig_id 查询均退出 0。模块文件未报告签名方式。内核是否强制模块签名、启动链如何验证内核包，仍须分别核对产品构建配置和启动策略。

### 共享板负载与连接时间

| 定向连接 | 耗时（含连接与断开） | 开始 /proc/loadavg | 结束 /proc/loadavg |
|---|---:|---|---|
| 主采集 | 5.02 s | 27.39 27.35 27.23 4/1217 3460 | 27.92 27.47 27.26 2/1216 3705 |
| 定位 PATH 之外的 modinfo，核对 CPU 和 GCOV 路径 | 2.91 s | 27.81 27.51 27.29 6/1217 3748 | 27.81 27.51 27.29 2/1217 3807 |
| 替换未能定位的模块，记录每个字段的返回码 | 2.53 s | 28.08 27.58 27.32 2/1215 3821 | 28.08 27.58 27.32 3/1215 3855 |

三次连接与断开合计约 10.46 秒。每个定向 shell 均先校验有效 UID，每段最后一次板端读取均为 loadavg。所有采集命令只读，未提权、部署、重启、装卸模块或运行工作负载。主机设备列表只保留目标行，未对 RPi4 发起连接或获取其板锁。

## T1 与 T2 准入判断

**T1（选择性 GCOV 训练内核）可做主机侧产品构建准备，当前镜像无法直接导出训练计数。** 已有 32 位 Clang 构建和可访问的 debugfs。主机侧还需该 BUILD_ID 对应的产品源码、配置和模块构建输入，确认选择性插桩、配套模块 ABI 及打包后镜像能装入单槽 26 MiB 的实际载荷预算。进入板测前须核实产品包签名、槽位选择与恢复方式，取得共享板测试窗口。启动训练镜像后须验证 GCOV 导出权限以及计数与本次构建产物的对应关系。现有 pipe 工具缺口及训练所需的产品场景也须在该窗口前落实。

**T2（profile-use 内核）具备 Clang 前提，产品收益待验证。** 依赖 T1 的产品工作负载计数和匹配的构建产物，转换后要核查目标函数的 profile 命中及过期诊断。基线与 profile 内核应使用同一源码、同一配置、同批构建，复核模块兼容、签名和包体大小，再比较板测。现有流程若沿用温度门槛，还缺产品板可读的温度来源。T0 的 loadavg 与共享板进程快照无法作为性能基线。[产品验证路线](../../../reports/2026-12-11/kernel_autofdo_hq_report_2026-12-11.md) · [既有训练与温度条件](../56_k5c_registration.md)

## 原始输出

附件按时间记录 SDB 参数、UTC 开始时间、主机客户端返回码、stdout 与 stderr。JSON 字符串保留换行及回车；SDB 有时将远端错误放在 stdout，多命令 shell 的客户端返回码不能代替各项结果。查找 `processes` 可见完整 CPU 前 15 项，`module_fields_final` 含逐字段退出码。[原始 SDB 输出（JSONL）](00_t0_sdb.jsonl)
