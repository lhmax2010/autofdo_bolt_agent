# M6 L3 · PoC 执行准备与旧停点核查

旧 P1 最后接受第 9 区块。第 10 区块在 02:24 PST 记录等待，02:55 PST 发现控制进程已经退出。旧主控制器、计时驱动和收尾控制器末尾均为空，现场没有退出码。筛查这段时间的用户及内核 journal 没有匹配项，`dmesg` 读取受权限限制。证据无法确认会话回收、OOM 或其他退出原因。 [原停点](15_l3_p1_timing_stop.md) · [日志尺寸与时间](evidence/l3-poc-20261203/previous-log-state.txt) · [用户 journal](evidence/l3-poc-20261203/user-journal.txt) · [内核 journal](evidence/l3-poc-20261203/kernel-journal.txt) · [dmesg](evidence/l3-poc-20261203/dmesg.txt)

P1、M2b 和 A2 各自启动 user systemd 临时服务。监督器每分钟记录阶段、区块和轮次，结束时写入时间及退出码或信号。systemd 的停止处理补记服务级终态。备用方式为独立会话与文件日志。短测试分别取得正常退出及 SIGTERM 收据。P1 新运行绑定封存序列和前 9 区块的出板归档，先逐项核对 SHA，再从第 10 区块接续。 [监督器](evidence/l3-poc-20261203/controller/controller.py) · [正常退出](evidence/l3-poc-20261203/controller-normal-exit.json) · [信号退出](evidence/l3-poc-20261203/controller-signal-exit.json) · [P1 启动](evidence/l3-poc-20261203/p1-launch.json) · [M2b 启动](evidence/l3-poc-20261203/m2b-launch.json) · [A2 启动](evidence/l3-poc-20261203/a2-launch.json)

S3 暂存媒体、部署归档、训练输出、控制日志和收据于 tmpfs。/opt 部署目标库和该阶段所需的工具与清单。字节与 inode 预算均加 10%。正式训练使用 `%m.profraw`。短负载各使用两个相同配置的解码进程，比对 `%m-%p` 离线合并和 `%m` 在线合并的各模块 ID、函数及全部计数。对照门禁通过后才开始三次正式训练。S0–S2 复用此前核验的收据。 [M2b 运行时补丁](evidence/l3-poc-20261203/m2b-s3-runtime.patch) · [Clang profile 文件模式](https://clang.llvm.org/docs/UsersManual.html#profiling-with-instrumentation)

OF-C 保留 Chromium 的 BSD 版权和许可。适配器直接读取冻结的进程序列，调用上游邻域合并与聚类。在最终互不连通的等大聚类间用符号序列排序，使该等价分支可复现。两个夹具与固定提交的原算法逐项核对。OFH 的 A 路径用冻结的 LLVM 样本 profile 入口计数估计与 ProfileSummary 热阈值，保留边界相等及无法唯一归属的名称，按 ELF 区间并集统计删除字节。 [补登记](16_l3_addendum.md) · [来源及原件 SHA](evidence/l3-poc-20261203/chromium-origin.json) · [BSD 许可](evidence/l3-poc-20261203/controller/CHROMIUM-LICENSE) · [OF-C 和 OFH 测试](evidence/l3-poc-20261203/test-orders.log)

PoC 补丁对原驱动使用无上下文统一差分，按对应的旧运行脚本应用 `git apply --unidiff-zero`。针对改动的传输和 PGO 现有回归分别通过 16 项和 25 项。 [传输回归](evidence/l3-poc-20261203/test-round-transfer.log) · [PGO 回归](evidence/l3-poc-20261203/test-pgo.log)
