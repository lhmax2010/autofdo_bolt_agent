# RPi4 PLAT PMU 只读核查

2026-12-03 PST，两次均在既有 RPi4 独占锁内查询。UID 5001 下可打开仅限用户态的硬件 cycles 事件。包含内核态的默认范围被拒绝，软件 task-clock 同样被拒绝，结果与当前 `perf_event_paranoid=2` 的限制一致。探针结束即关闭事件，未启用计数或计时。[原始系统调用回执](pmu/uid-5001-syscalls.json) · [首次查询和 dmesg](pmu/commands.json)

| 项目 | 读回 |
| --- | --- |
| 内核 | `6.12.80-arm-rpi4-v7l`，`armv7l` |
| PLAT 内核 GNU build-id | `395733b9c917cb98309b39cc3ec379c03ac36b3f`，由 `/sys/kernel/notes` 读取 |
| boot-id | `c7de1b8b-e456-4140-8b80-9ad9b72103cf` |
| `/sys/bus/event_source/devices/` | `armv8_cortex_a72` (type 10)、`breakpoint` (5)、`kprobe` (8)、`software` (1)、`tracepoint` (2)、`uprobe` (9) |
| 设备树 | `/proc/device-tree/pmu/compatible` 为 `arm,cortex-a72-pmu`。该节点没有 `status` 属性。 |
| `dmesg` | `hw perfevents: enabled with armv8_cortex_a72 PMU driver, 7 (8000003f) counters available` |
| `/proc/sys/kernel/perf_event_paranoid` | `2`，板锁内前后相同 |
| `/proc/config.gz` | `stat` 为 ENOENT。未能从运行内核读取 `CONFIG_PERF_EVENTS`、`CONFIG_HW_PERF_EVENTS`、`CONFIG_ARM_PMU` 或 `CONFIG_ARM_PMUV3` 的配置值。 |

## UID 5001 系统调用

最小探针按 ARM EABI 调用 `perf_event_open`，观测当前进程（pid 参数 0）、任意 CPU（cpu 参数 -1）、独立事件组，初始为 disabled。默认范围包含内核态。仅限用户态的对照同时设置 `exclude_kernel=1` 和 `exclude_hv=1`。原始数字 13 对应 `EACCES`，0 表示成功取得文件描述符并立即关闭。[探针源码](pmu/perf-event-open.c) · [冻结工具编译命令](pmu/probe-build.json) · [逐命令输出及退出码](pmu/uid-5001-syscalls.json)

| 事件 | 默认范围 | 仅用户态 |
| --- | --- | --- |
| `cycles`（PERF_TYPE_HARDWARE） | EACCES (13) | 成功 (0) |
| `task-clock`（PERF_TYPE_SOFTWARE） | EACCES (13) | 成功 (0) |

已确认 PMU 设备树节点、驱动注册和仅用户态的硬件事件打开。默认范围的失败属于访问权限限制。第一次执行现有 `perf stat -v -e cycles,instructions -- /bin/true` 则更早在 exec 阶段退出 126，原文为 `Permission denied`。该错误与内核对 `perf_event_open` 返回的 EACCES 各有独立收据。历史报告 05 记录了该板此前以 root 成功统计 cycles 和 instructions。[首次工具探测](pmu/commands.json) · [PATH 及权限补查](pmu/uid-5001-perf-path.txt) · [历史 root 证据](../../probe/evidence/05/01_environment_hardware.txt)

## 板锁与收尾

本轮未切换 root。首次无交互 `su` 在取得 root 前即退出。补查在板锁内以 UID 5001 完成，板上进程检查当时无活跃测量或训练。因 tmpfs 为 noexec，临时探针放在 `/opt/afdo_agent/work/` 下新建的私有目录。一次 SDB 传输因服务名长度限制在执行前退出，随后分段传输并在板上校验同一 SHA。探针执行后，删除该临时文件和目录并核验。随后确认 UID 仍为 5001、内核和 boot-id 相同、`perf_event_paranoid` 仍为 2，再释放板锁。查询和探针未写 sysctl 或 sysfs。[首次板锁回执](pmu/lease.json) · [传输限制原文](pmu/uid-5001-sdb-service-limit.json) · [探针清理和锁内读回](pmu/uid-5001-syscalls.json)
