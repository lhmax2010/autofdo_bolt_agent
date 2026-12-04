# K4b K-AFDO-GCOV-LOO 构建与复现

**终态 STOP。** 2026-12-03T21:59:33-08:00。 [终态收据](evidence/40-k4b/terminal.json) · [证据索引](evidence/40-k4b/index.json)

停止原因 `[Errno 2] No such file or directory: '/home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/kernel-afdo-k0/k2c/gcov/build.log'`。缺失的核对项保留为待验证。

## 构建锁与入口

候选 profile SHA-256 `3e9bede8a33d5faf12bf839062a576b18b40caff731dbfaff0e613f4d788bc21`，使用 39 号报告封存的留一输入。定向 GCOV 草稿留待后续阶段。计划开工为 2026-12-03 21:00 PST，主机重步骤独占共享锁。资源上限 6 GiB、nice 19、idle I/O，开工与运行门槛为可用内存 10 GiB 及 I/O full avg60 20%。本阶段只使用主机。 [调度锁](evidence/40-k4b/schedule.json) · [心跳与门禁](evidence/40-k4b/events.jsonl)

历史 GBS 的 depanneur 调用 sudo。此次由 bwrap 用户命名空间以 abuild UID 1000 运行原冻结 RPM 配方，挂载历史 buildroot 为只读。两次使用隔离的源码安装目录和 RPMS 输出。启动探针验证了 130 个 RPM header、ARM32 和 LLVM 22.1.8。 [无 sudo 探针](evidence/40-k4b/probe.log)

板用 K 为 `0fac5de6a63091d141ad1cd3ed9d9e92b8dde708`，冻结构建 tip `3a2602c3e12c11c4bf32f2415b02fdf8fe1ee75a`。旧 tar、spec、manifest 与宏的 SHA-256 已在收据登记。历史 GBS 归档中的 rpmbuild 命令以一次 profile 宏替换复制。每轮开始前验证两份 RPM 展开文本仅 profile 名字不同。 [冻结输入与原始 argv](evidence/40-k4b/input-lock.json)

## a–d 核对

first rpmbuild 退出 0，墙钟 3552.9 s，单元内存峰值 5.00 GiB。日志中 profile SHA-256 与封存值一致。 [执行收据](evidence/40-k4b/first/result.json)

全函数消费诊断没有通过终态核验。已产生的编译日志告警保留在上方或执行收据中。

## e 可复现性

尚未取得两次验收镜像的逐字节比较收据。

K4c 是独立的板上登记草稿，实际窗口由 PM 另行通知。 [K4c 草稿](41_k4c_registration_draft.md)
