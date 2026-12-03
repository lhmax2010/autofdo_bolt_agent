# M6 L3 · S5 完成与 P 入场停点

M2b RPi4 S5 于 2026-12-03 06:06 PST 完成，控制器退出 0。BASE-r 与 BASE 二进制一致，BASE-r、PGOGEN、AFDO、PGO 的构建锁均通过。PGO 警告为零，profile 消费审计通过。BASE、AFDO、PGO 在三份输入上的 9 项板上正确性核对均通过。收尾复核 UID 5001、schedutil、RPM 1233，清理待办为零。封存 profdata SHA-256 为 `05171082558d2bc7706a85255832f4c6bb83618f9b3cdd4cf9250179c0bef221`。 [S3–S4](../m2b/12_rpi4_s3_tmpfs_s4.md) · [S5 终态](evidence/p-admission-s5-20261203/stage-s0-s5.json) · [正确性收据](evidence/p-admission-s5-20261203/s5-oracles.json) · [板上清理](evidence/p-admission-s5-20261203/s5-board-final.json)

M6 §6.2 复验通过源码提交、S5 收据、profile SHA 和过期警告门禁。唯一差异为原始 spec SHA。M2b 原始 spec 为 `735dfd6889208068ab8f89c35c5576f63583c03e09c796bc9d3b04aef7ef20ef`，M6 封存 spec 为 `070058e8e77ec1d9af501aa88b69e7ae0891a3dddd258373e44fa9e4b1149c87`。在 WORKDIR 的独立副本上应用仓库内布局补丁的 spec 部分，可逐字节重现 M6 封存 spec。入场仍按原始 spec SHA 判定，结果为 `inconsistent-S5`。 [入场与 spec 派生收据](evidence/p-admission-s5-20261203/p-admission.json) · [原检查收据](evidence/p-admission-s5-20261203/original-spec-check.json) · [布局补丁](../../../workflow/packages/ffmpeg/build/launch-layout.patch)

P 停在入场门禁，9 臂 72 区块封存并保留，C5 与 C6 尚待入场。P1 已完成 24 区块，48 小时窗口截止 2026-12-05 05:20:32 PST。A2 状态为“暂停，待联合族取代”，保留已封存参数和产物。 [P1 结果](19_l3_p1_completed.md) · [P 补登记](16_l3_addendum.md) · [A2 暂停](18_l3_a2_paused.md)
