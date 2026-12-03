# M6 L3 · P1 正式计时停点

P1-DEF、P1-BP 与 P1-TL 共用同一组封存链接输入。唯一的编译命令例外是 `libavutil/timestamp.o` 的 `-fno-builtin-log10`。构建扫描和保留输入的独立符号复查均通过。P1-DEF 已完成 10 次实机 F。U 和 A 沿用原构建。 [构建声明及符号复查](evidence/p1-build-audit-20261202/README.md)

按封存的 24 区块 Williams 序列完成前 9 个区块，共 81 轮。第 4 区块后让行给 M2b，第 5 区块前恢复，随后在第 9、10 区块边界按共享主机构建门禁等待。已复核原序列、各轮平台值、9 份归档及 837 个拉回文件的 SHA。 [第 5 区块让行](evidence/l3-p1-timing-stop-20261203/block-005-board-handoff.json) · [完整区块索引](evidence/l3-p1-timing-stop-20261203/retained-blocks.json)

2026-12-03 02:24 PST，第 10 区块记录同机 GBS 构建并等待，未创建板上轮次。02:55 PST 核查时计时控制器和收尾进程均已退出，未留下退出码或终态收据。进程退出原因未知。停点登记为 9/24，待完成封存区块后才可执行联合模型判定。 [第 10 区块等待收据](evidence/l3-p1-timing-stop-20261203/block-010-host-lock.json)

在 RPi4 板锁内对已登记路径做恢复清理。50 个现场部署文件逐一核对 SHA 并移除，12 个登记目录随后移除。另有 18 个落位临时文件已在部署时改名。原清理日志、已拉回的区块及其 SHA 均保留。收尾复核同一 boot_id、UID 5001、schedutil、RPM 1233、平台值 4096 B 和 128 KiB，清理待办为零，板锁已释放。 [恢复终态](evidence/l3-p1-timing-stop-20261203/board-recovery-final-state.json) · [板锁收据](evidence/l3-p1-timing-stop-20261203/board-recovery-lock.json)

M2b 已通过 S2，S3 遇到 ENOSPC 并停止，S5 仍待封存。P 族的 56 区块待 S5 和 §6.2 一致性核对。A 已完成，P1 尚在计时停点，48 小时窗口尚未开始。 [M2b 停点](../m2b/11_rpi4_step_storage_stop.md) · [P 入场收据](evidence/l3-p1-timing-stop-20261203/p-admission.json)
