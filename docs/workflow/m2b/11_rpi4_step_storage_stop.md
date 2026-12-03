# M2b RPi4 · 分步部署后的 S3 停点

S0–S1 沿用既有验收。按 35dd77c5 分步部署后，S2 完成三份输入的 PLAT、BASE 和 PGOGEN oracle。BASE、AFDO、PGOGEN 未重建。存储预算按本步骤的预计字节加 10%，媒体仅在该步骤的 tmpfs 目录中使用。 [S0–S2 原件索引](evidence/rpi4-step-storage-20261202/raw-index.json)

S3 首次尝试触发 PGOGEN manifest 所有权校验。新旧文件的字节均为 `eb9e5f6ba316bfe0ff87185856a69751976a44faf2323f6b28b063d8e330c815`。恢复器重新校验两份文件，只复用 S2 仍有效的原始绑定。P1 正式计时中的现有让行脚本仍识别旧进程入口。本次在同一 flock 上排队，于第 4 个 P1 区块结束后取得板锁，22:50:24 PST 开始 S3。 [所有权复用](evidence/rpi4-step-storage-20261202/manifest-alias-receipts.jsonl) · [板锁排队](evidence/rpi4-step-storage-20261202/board-queue-receipts.jsonl)

首轮训练达 EOS，解码时间 38.48 秒。启动前训练字节预算为 35,755,316 B，可用 284,303,360 B，字节门禁通过。运行中写入 maps、profraw 和退出收据时均报 `No space left on device`，无法验收正常训练退出或 profraw 完整性。S3 立即停止。失败原件已核验拉回，UID 5001，governor schedutil，RPM 计数 1233，清理待办为零。未动非本项目文件。 [负载原文](evidence/rpi4-step-storage-20261202/pgo-train-1.collect.log) · [退出收据错误](evidence/rpi4-step-storage-20261202/pgo-train-1.control.stderr) · [清理终态](evidence/rpi4-step-storage-20261202/board-final.json)

22:54 PST 在板锁内只读复查，同一 boot_id 下 `/opt` 有 287,716 KiB 可用，空闲 inode 3,826（96% 已使用），而失败训练的归档已有 3,783 个文件和目录。单次训练预计字节通过且失败原件约 16.5 MB，证据与 inode 耗尽一致。失败瞬间未采集 inode 计数，原因保留为推断。 [复查 df](evidence/rpi4-step-storage-20261202/post-stop-df-readonly.txt)

S4 和 S5 未执行，RPi4 profdata 尚未封存。P 族仍无可用于 §6.2 审核的候选。
