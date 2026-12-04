# K4b K-AFDO-GCOV-LOO 构建与复现

**续跑终态 complete。** 首轮产物沿用。下方保留首次停点与续跑核验。 [续跑收据](evidence/40-k4b-resume/resume-receipt.json)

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

## 首轮验收脚本修正后的续跑

**终态 complete。** 2026-12-04T00:05:21-08:00。 [终态收据](evidence/40-k4b-resume/terminal.json) · [证据索引](evidence/40-k4b-resume/index.json)

## 构建锁与入口

候选 profile SHA-256 `3e9bede8a33d5faf12bf839062a576b18b40caff731dbfaff0e613f4d788bc21`，使用 39 号报告封存的留一输入。定向 GCOV 草稿留待后续阶段。计划开工为 2026-12-03 21:00 PST，主机重步骤独占共享锁。资源上限 6 GiB、nice 19、idle I/O，开工与运行门槛为可用内存 10 GiB 及 I/O full avg60 20%。本阶段只使用主机。 [调度锁](evidence/40-k4b-resume/schedule.json) · [心跳与门禁](evidence/40-k4b-resume/events.jsonl)

历史 GBS 的 depanneur 调用 sudo。此次由 bwrap 用户命名空间以 abuild UID 1000 运行原冻结 RPM 配方，挂载历史 buildroot 为只读。两次使用隔离的源码安装目录和 RPMS 输出。启动探针验证了 130 个 RPM header、ARM32 和 LLVM 22.1.8。 [无 sudo 探针](evidence/40-k4b-resume/probe.log)

板用 K 为 `0fac5de6a63091d141ad1cd3ed9d9e92b8dde708`，冻结构建 tip `3a2602c3e12c11c4bf32f2415b02fdf8fe1ee75a`。旧 tar、spec、manifest 与宏的 SHA-256 已在收据登记。历史 GBS 归档中的 rpmbuild 命令以一次 profile 宏替换复制。每轮开始前验证两份 RPM 展开文本仅 profile 名字不同。 [冻结输入与原始 argv](evidence/40-k4b-resume/input-lock.json)

## a–d 核对

first rpmbuild 退出 0，墙钟 3552.9 s，单元内存峰值 5.00 GiB。日志中 profile SHA-256 与封存值一致。 [执行收据](evidence/40-k4b-resume/first/result.json)

| 变体 | 编译 argv 数量旧 / 新 | 编译差异 | 最终链接差异 | 模块链接差异 | 配置 / CRC / vermagic |
| --- | ---: | ---: | ---: | ---: | --- |
| arm-rpi4 | 3,180 / 3,180 | 0 | 0 | 0 | True / True / True |
| arm-rpi4-rt | 3,179 / 3,179 | 0 | 0 | 0 | True / True / True |

普通版 gzip zImage 14,960,552 B，额度 15,880,192 B。编译日志识别到 profile 警告旧版 0 条，本轮 0 条。过期或不匹配分别为 0 / 0 条。 [全部编译与 ABI 比较](evidence/40-k4b-resume/first/build-check.json)

repeat rpmbuild 退出 0，墙钟 7151.1 s，单元内存峰值 5.00 GiB。其中 17 次运行暂停共 2661.6 s，扣除这些等待后为 4489.5 s。日志中 profile SHA-256 与封存值一致。 [执行收据](evidence/40-k4b-resume/repeat/result.json)

| 变体 | 编译 argv 数量旧 / 新 | 编译差异 | 最终链接差异 | 模块链接差异 | 配置 / CRC / vermagic |
| --- | ---: | ---: | ---: | ---: | --- |
| arm-rpi4 | 3,180 / 3,180 | 0 | 0 | 0 | True / True / True |
| arm-rpi4-rt | 3,179 / 3,179 | 0 | 0 | 0 | True / True / True |

普通版 gzip zImage 14,960,552 B，额度 15,880,192 B。编译日志识别到 profile 警告旧版 0 条，本轮 0 条。过期或不匹配分别为 0 / 0 条。 [全部编译与 ABI 比较](evidence/40-k4b-resume/repeat/build-check.json)

沿用 39 号报告锁定的 pipe 排名，两版用相同的 ELF/DWARF 查找规则。逐项记录带文件和声明行匹配的已发射 ELF 函数，替换后无匹配者记为未见独立正文。热和冷区由链接器边界符号确定。按这套规则，全量版找到 46 个独立正文，LOO 找到 47 个。前 50 中，`kill_fasync` 和 `min_vruntime_cb_propagate` 从热区移到普通区，`psi_group_change` 从普通区移入热区，LOO 新找到 `pick_eevdf` 的独立热区正文。 [全部 50 函数和 ELF 节](evidence/40-k4b-resume/placement.json)

| Pipe 降为温区的函数 | GCOV 放置 | LOO 放置 |
| --- | --- | --- |
| `kill_fasync` | .text.hot 0xc024f1b0 | .text 0xc0c1d9c0 |
| `timestamp_truncate` | .text.unlikely 0xc02043e8 | .text.unlikely 0xc020d1c0 |
| `current_time` | .text.unlikely 0xc0203eac | .text.unlikely 0xc020cc80 |
| `_copy_from_iter` | .text 0xc0bb910c | .text 0xc0c4d968 |
| `clear_user` | 未见独立正文 | 未见独立正文 |
| `__rseq_handle_notify_resume` | .text.hot 0xc0251040 | .text.hot 0xc025dfe8 |
| `prepare_to_wait_event` | .text.hot 0xc0234878 | .text.hot 0xc025fd94 |

| ELF 节 | GCOV B | LOO B | 变化 B |
| --- | ---: | ---: | ---: |
| .text | 20,143,444 | 20,124,516 | -18,928 |
| .init.text | 345,460 | 345,744 | +284 |
| .rodata | 5,106,909 | 5,106,597 | -312 |
| .data | 1,874,160 | 1,874,160 | +0 |
| .bss | 592,272 | 592,144 | -128 |
| .BTF | 6,361,063 | 6,359,671 | -1,392 |
| .ARM.unwind_idx | 492,544 | 492,280 | -264 |
| .debug_info | 217,506,540 | 217,487,580 | -18,960 |

诊断使用冻结 Clang 与已核验的原编译 argv，对 192 个声明对象分别重放两套 profile。按每个根函数的声明编译单元正值 AppliedSamples 去重，GCOV 2142、LOO 2054。GCOV 独有 88、LOO 独有 0。这 88 个函数均属于留一时被剔除的根记录，声明编译单元全部对齐。pipe 前 50 个函数在两套 profile 下均有正值 AppliedSamples，且 50 个函数的消费样本权重均有变化。诊断警告中 GCOV / LOO 的过期或不匹配分别为 0 / 0 条。 [双向差异与 pipe 前 50 的逐项记录](evidence/40-k4b-resume/consumption.json)

## e 可复现性

arm-rpi4 `arch/arm/boot/zImage` 的 cmp 为 逐字节一致。首轮 SHA-256 `af5895b6ea312b30bdb793cdb20ba4ce9548da19dd234004f7ec472599802e39`，重复轮 `af5895b6ea312b30bdb793cdb20ba4ce9548da19dd234004f7ec472599802e39`。
arm-rpi4 `vmlinux` 的 cmp 为 逐字节一致。首轮 SHA-256 `810c1f383dd436d4a55ed890b7cf96c6dbc565073ca9bea4b04070130ff15cd1`，重复轮 `810c1f383dd436d4a55ed890b7cf96c6dbc565073ca9bea4b04070130ff15cd1`。
arm-rpi4-rt `arch/arm/boot/zImage` 的 cmp 为 逐字节一致。首轮 SHA-256 `a0494f2bb6467b5d18cb746ac3d88640d452a0ca08f257a5f8b172cdf060ebe7`，重复轮 `a0494f2bb6467b5d18cb746ac3d88640d452a0ca08f257a5f8b172cdf060ebe7`。
arm-rpi4-rt `vmlinux` 的 cmp 为 逐字节一致。首轮 SHA-256 `294bd4088a16c4a7f4a554a6d0ba762a98b3bde8f1ba350ab6dd5f52316fc675`，重复轮 `294bd4088a16c4a7f4a554a6d0ba762a98b3bde8f1ba350ab6dd5f52316fc675`。

[路径、大小、SHA 与差异收据](evidence/40-k4b-resume/reproducibility.json)

K4c 是独立的板上登记草稿，实际窗口由 PM 另行通知。 [K4c 草稿](41_k4c_registration_draft.md)
