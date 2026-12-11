# T0b · KantSU2E 板载工具与测量可行性

2026-12-11 12:00:22 PST 发起定向连接，首次连接成功。设备树型号为 Novatek NT72671D，BUILD_ID 为 `T-KSU2EJAKUC-0101-PERF-202612110333`，内核为 32 位 6.12.60。接手时 UID 5001、uptime 15978.19 s。随后的工具与背景调查在 UID 0 下进行。[原始命令输出](01_t0b_raw.json)

## 镜像内的命令

| 命令 | 路径或实现 | 版本与验证方式 |
|---|---|---|
| dd、date、sleep、seq、cat、sync | /usr/bin/ 下同名程序 | GNU coreutils 6.9，程序版本及 RPM 归属 |
| true | sh 内建；/bin/true 和 /usr/bin/true 均存在且可执行 | 外部程序为 GNU coreutils 6.9；W2 显式用 /bin/true 做 exec |
| gzip、xz | /usr/bin/gzip、/usr/bin/xz | gzip 1.3.12、XZ Utils 5.8.1 |
| tar | /usr/bin/tar | GNU tar 1.17，供 T1 打包计数 |
| cpio | 未在 PATH 找到 | BusyBox 亦未在 PATH 找到 |
| find | /usr/bin/find | GNU findutils 4.3.8 |
| time | sh 的保留字，/bin/time、/usr/bin/time 不存在 | 由 Bash 3.2.57 提供；`time :` 返回 real、user、sys |
| sh | /usr/bin/sh、/bin/sh（指向 bash） | GNU Bash 3.2.57(1)-release |
| taskset | /usr/bin/taskset | util-linux 2.39.3 |
| gst-launch-1.0 | /usr/bin/gst-launch-1.0 | GStreamer 1.24.11，版本查询 |
| aul_test、app_launcher | /usr/bin/aul_test、/usr/bin/app_launcher | RPM aul-0.83.21-1.armv7l；为避免启动应用，仅读路径和包版本 |

`date +%s%N` 实测返回 19 位十进制时间戳。首次带格式的 RPM 归属查询出错，补用普通 `rpm -qf` 获取包版本；两次原文均保留。清单记录工具在现有镜像上的可见性和实际调用范围，未逐个验证密码学签名。

## 温度和背景

传感器为 `/sys/bus/platform/devices/fd0f0c28.tsensor/temperature`。按本轮判据把十位数整数作为摄氏度，厂商对单位、缩放和测点的定义仍待 BSP 书面确认。

| 板端 date +%s%N | 读数（°C） |
|---:|---:|
| 1797019318372130592 | 53 |
| 1797019328384374173 | 52 |
| 1797019338396801170 | 52 |

两次间隔分别为 10.012 s、10.012 s。背景窗 uptime 16052.44 → 16112.49 s；loadavg 完整读数从 `27.55 27.58 27.58 5/1216 1634` 到 `27.61 27.61 27.59 4/1215 1686`。四核均为 performance，所读 scaling_cur_freq 均为 1,350,000 kHz。

| 核 | 60 秒窗空闲比例 |
|---|---:|
| cpu0 | 94.51% |
| cpu1 | 90.81% |
| cpu2 | 81.14% |
| cpu3 | 93.97% |

空闲比例取 /proc/stat 两帧的 idle 增量除以 user 至 steal 前八个字段的总增量，iowait 单列，guest 不再重复计入。

## 启动环境

**fw_printenv 不存在**（root PATH 和标准 bin/sbin 路径）。本轮未取得启动槽、bootcount、boot_ab 或回退变量。此前的 `partition_ab=a` 和两个 26 MiB 的 uImage 分区仍是运行态依据，B 槽一次试启、失败回退和 TEST-ONLY 内核签名仍待 BSP 说明。[T0 分区与启动证据](00_t0_board_readonly.md)
