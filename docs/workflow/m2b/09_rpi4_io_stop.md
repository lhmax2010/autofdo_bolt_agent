# M2b RPi4 · S1 I/O 保护停点

重新核验此前已通过的实机 S0 收据，并逐包复验既有冻结依赖。BASE、AFDO、PGO 仍锁定 108 包，PGOGEN 单独锁定 109 包，新增 `compiler-rt 22.1.8-1.6`。本轮在 S1 停止，未发起板上操作。 [上一轮 S0 与依赖证据](08_rpi4_s0_s5.md) · [复用绑定](evidence/rpi4-resume-20261202/authorization.json)

## 启动与运行保护

PM 2026-12-02 裁决仅在这次 FFmpeg job 采用 10 GiB 启动门槛。执行收据记录 10 GiB 启动值、6 GiB scope 内存硬上限、运行中可用内存低于 6 GiB 时中止。构建仍用 5 GiB MemoryHigh、100% CPUQuota、`-j2`、`--threads 1`、nice 19、ionice idle，并持 `host-gbs.lock` 独占锁。I/O、负载与磁盘门槛保持原规则。 [执行命令](evidence/rpi4-resume-20261202/command.json) · [锁收据](evidence/rpi4-resume-20261202/gbs-wait.json)

BASE 在 05:00:25 PST 通过启动门禁。可用内存 16.907 GiB、I/O full avg60 12.43%、load1 2.22、可用磁盘 103.56 GiB。构建进入 FFmpeg configure。下表为最后三次采样。

| 时间 PST | MemAvailable（GiB） | I/O full avg60 | 磁盘可用（GiB） |
| --- | ---: | ---: | ---: |
| 05:07:30 | 20.361 | 69.89% | 102.32 |
| 05:08:31 | 20.433 | 75.32% | 102.22 |
| 05:09:31 | 20.412 | 76.03% | 102.14 |

连续两次 I/O full avg60 ≥70% 后，监督器只停止了本任务的构建单元。退出为 `-15`（SIGTERM），作用域停止命令返回 0。执行含停止收尾用时 559.3 秒，cgroup 峰值 1.108 GiB，宿主最低可用内存 16.907 GiB；已采集的 cgroup 事件中 high、max、oom、oom_kill 都为 0。主机锁已释放。 [全部采样](evidence/rpi4-resume-20261202/resource-samples.json) · [退出收据](evidence/rpi4-resume-20261202/build-result.json) · [原件索引](evidence/rpi4-resume-20261202/raw-index.json)

S1 无验收的 BASE 产物，AFDO、PGOGEN、PGO 未启动。S2–S5 未到达，无封存 profdata。失败构建的 BUILD 与日志留存，自动收尾只适用于已验收阶段。P 族入场前提未满足，M6 C5、C6 记为未运行。
