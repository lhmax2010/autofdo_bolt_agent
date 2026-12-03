# M2b RPi4 · S3 tmpfs 恢复与 S4 封存

S0–S2 的原收据复验通过。S3 在 P1 已核验第 9 区块与第 10 区块之间取得 RPi4 独占锁。当时 P1 在等待主机门禁。S3 由 user systemd 临时单元 `m6-m2b-s3-gap-20261203.service` 执行。 [复用收据](evidence/rpi4-s3-tmpfs-s4-20261203/verified-s0-s2.json) · [让行依据](evidence/rpi4-s3-tmpfs-s4-20261203/between-block-admission.json) · [锁收据](evidence/rpi4-s3-tmpfs-s4-20261203/collect-board-lock.json)

部署归档、输入、训练与正确性输出、进程观察及控制收据在 tmpfs。PGOGEN 目标库部署前，/opt 有 3,861 个可用 inode，含 10% 余量需 17 个。正式训练的 tmpfs 字节门槛为 35,755,316 B，每次 inode 门槛为 4,400，门禁均通过。第 2 次训练数据量最大，拉回 3,677 个文件和 378 个目录。 [部署预算](evidence/rpi4-s3-tmpfs-s4-20261203/PGOGEN-deployment-space.json) · [训练预算](evidence/rpi4-s3-tmpfs-s4-20261203/pgo-train-2-space.json) · [独立原件复核](evidence/rpi4-s3-tmpfs-s4-20261203/independent-receipts.json)

短对照中，每种模式运行两个相同参数的短解码进程。六个模块共 8,306 条函数记录，按进程分文件后离线合并与 `%m` 在线合并的模块身份和计数逐项相同。正式运行使用 `%m.profraw`，3 次均通过训练、加载身份和解码正确性核验，共 18 份经 SHA 核对的 profraw。收尾恢复 UID 5001、schedutil、RPM 1233，清理待办为零，释放板锁。 [计数对照](evidence/rpi4-s3-tmpfs-s4-20261203/merge-equivalence.json) · [正式训练](evidence/rpi4-s3-tmpfs-s4-20261203/training-runs.json) · [终态](evidence/rpi4-s3-tmpfs-s4-20261203/s3-board-final.json)

S4 索引 profile SHA-256 为 `05171082558d2bc7706a85255832f4c6bb83618f9b3cdd4cf9250179c0bef221`。该收据记录 S4 合并和封存。P 族入场仍待 S5 审计和 M6 §6.2 复核。 [profile 锁](evidence/rpi4-s3-tmpfs-s4-20261203/pgo-profile-lock.json) · [跨库归属审计](evidence/rpi4-s3-tmpfs-s4-20261203/cross-dso-collisions.json)
