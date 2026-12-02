# M6 L3 · P1-DEF 链接停点

上轮拉回的 110 个采集文件已逐文件重算 SHA。P1 10 次时序原件按三个目标 DSO 的 build-id 归属；每个 DSO 保留 10 条时序 trace。编译用 indexed profdata SHA-256 为 f446404a121b4af5eb87c3dde28c9b70231d557c9f10242215a40b159e4e19c7。A-DEF 的 10 次实机 F 原件沿用，A 族单独启动。 [P1 profile 封存](evidence/l3-resume-p1-20261202/p1-profile-lock.json) · [原件与 SHA](evidence/l3-resume-p1-20261202/index.json)

P1-DEF 使用独立 BUILD 与封存 profile，按原负载、磁盘和 I/O 门禁启动，6 GiB 内存硬上限。GBS 运行 194.2 秒后退出 1，cgroup 峰值 1.696 GiB，宿主最低可用内存 17.732 GiB。链接 ffmpeg_g 时 LLD 报告来自 libavutil.so 的 llvm.log10.f64 未定义引用。失败 BUILD 与完整日志保留。 [链接原文](evidence/l3-resume-p1-20261202/link-error.txt) · [执行收据](evidence/l3-resume-p1-20261202/build-p1-P1_DEF-execution-result.json)

P1 停在 P1-DEF。P1-BP、P1-TL、P1-DEF 的 F 及 P1 正式轮次均未到达。P 族仍等待 M2b S5 封存与 §6.2 检查。A 与 P1 的正式计时尚未全部完成，48 小时截止尚未起算。 [分族规则](10_l3_independent_start.md)
