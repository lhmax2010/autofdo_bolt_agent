# K5a 更新内核与旧 GCOV profile

本轮状态 **STOP**。起始 2026-12-08T10:04:19.495-08:00，结束 2026-12-08T14:46:56.850-08:00。

在 6.12.87 上以相同的十项内建配置比较无 profile 与原 GCOV profile。稳定补丁涉及 687 个文件、1,194 个可识别的函数位置、2/2,151 个直接编辑的旧训练根（copy_process、taskstats_exit）。[内建清单](evidence/52-k5a/builtins.json) · [配置展开](evidence/52-k5a-preview/receipt.json)

首次取得独占锁时，可用内存 21.56 GiB，/home 可用 94.36 GiB，I/O full avg60 1.77%。作业内存上限 6 GiB，nice 19，idle I/O。

冻结构建根和 RPM 头在准备步骤核对。主机缺失 ARM 格式处理器时，在单次构建命令私有的用户命名空间使用 冻结构建根自带的 qemu-arm 9.2.3，执行目标程序前清空能力集。宿主机的 5.2.0 运行 bpf_doc.py 返回 132；同一脚本与输入在 9.2.3 生成 175,774 B 并返回 0。详见模拟器收据。

- base-first：15,203,424 B，build-id 6a0d6aea0381ec03678ae0d1ec00c22462e11292，过期或不匹配警告 0，用时 4183.4 秒。
- afdo-first：15,215,056 B，build-id 2883bd27d91e134b30e5f396247ff91891d70e27，过期或不匹配警告 0，用时 4242.8 秒。
- base-repeat：15,203,424 B，build-id 6a0d6aea0381ec03678ae0d1ec00c22462e11292，过期或不匹配警告 0，用时 4121.5 秒。
- afdo-repeat：15,215,056 B，build-id 2883bd27d91e134b30e5f396247ff91891d70e27，过期或不匹配警告 0，用时 4261.4 秒。

停止于 profile audit and pipe Top 50。原因 CalledProcessError(127, [PosixPath('/home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/kernel-afdo-k1/profgen-k1b/review/tool-wrappers/llvm-symbolizer'), '--obj=/home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/kernel-afdo-k0/dec08-k5-night/work/builds/afdo-first/home/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4/vmlinux', '--output-style=JSON', '--functions=linkage', '--no-inlines'])。缺少完整构建收据的项目保持未验证。

两臂共用补丁 [gcc-warning.patch](evidence/52-k5a-night/gcc-warning.patch)，SHA-256 为 `40452de19ce6f2616804be213209609be8b667d9f9ea0cc770aaa1532129f358`。

原命令单对象核对（保留全局警告与平台宏） logger.o rc=0, proc-tsm.o rc=0。

[门禁读数](evidence/52-k5a-night/admissions.jsonl) · [终态收据](evidence/52-k5a-night/terminal.json)

12 月 8 日首轮失败日志第 28,981、28,992 行分别来自 logger.o 与 proc-tsm.o。两者均将 GCC 专用的 missing-attributes 传给 Clang。修复仅在 CONFIG_CC_IS_GCC=y 时传递这一参数。[失败诊断](evidence/52-k5a-warning-diagnosis/cause.json)

## 符号化中断来源追溯

主机清理收据记录 12 月 8 日 01:02:04 PST 已删除 temp/llvm-profgen-enh/build。旧包装器继续调用该树下的 bin/llvm-symbolizer，审计返回 127。冻结发布根已有 LLVM 22.1.8 可执行文件，SHA-256 为 `b744c4b850167b488b20cc6d21f7f340d481ffcc18c85b327020a711e0b01580`。控制器将在独占锁和 I/O 门禁通过后先以旧内核校验符号化结果，再复用现有四轮产物审计。

[清理原文、替代工具路径与四轮产物身份](evidence/52-k5a-evening-diagnosis/provenance.json)

## 12 月 8 日晚　审计续做

沿用四轮普通内核的封存产物。主机审计重放编译器的采样诊断，输出写入独立临时目录。

旧包装器使用的开发构建树于 2026-12-08T01:02:04-08:00 被主机清理。旧目标 bin/llvm-symbolizer 已缺失；返回码 127 发生在主机符号化。冻结发布工具为 /home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/GBS-ROOT-LLVM-RELEASE-20261114c/local/BUILD-ROOTS/scratch.x86_64.0/usr/bin/llvm-symbolizer，SHA-256 为 `b744c4b850167b488b20cc6d21f7f340d481ffcc18c85b327020a711e0b01580`。

旧 K-AFDO-GCOV 的 50 个函数与上次审计逐项一致（按源码文件和声明行筛选，含地址、大小、输出节与冷热区）。已原子更新本地包装器。

base-first：zImage 15,203,424 B，build-id `6a0d6aea0381ec03678ae0d1ec00c22462e11292`，各臂两轮相同。

afdo-first：zImage 15,215,056 B，build-id `2883bd27d91e134b30e5f396247ff91891d70e27`，各臂两轮相同。

base-repeat：zImage 15,203,424 B，build-id `6a0d6aea0381ec03678ae0d1ec00c22462e11292`，各臂两轮相同。

afdo-repeat：zImage 15,215,056 B，build-id `2883bd27d91e134b30e5f396247ff91891d70e27`，各臂两轮相同。

两臂普通版 .config 逐字节相同。每一轮的 vmlinux、zImage、配置和 Module.symvers 已与其封存 SHA 核对。

**K5a 通过**。与旧版 2,142 个相同统计口径的函数比较，本次 AppliedSamples 为正的函数有 2,142 个；扫过所有对象得到 2,142 个。相对旧口径，新增 0 个，少 0 个。输入行权重 62,571,612,853，无正值 remark 的权重 22,890,363,606（36.583%）。该比例以诊断覆盖衡量，无法把每一行唯一归因于优化器丢弃。

| 未匹配原因 | 行权重 |
|---|---:|
| unattributed_no_positive_remark | 21,416,981,502 |
| no_out_of_line_symbol_including_possible_inline_or_rename | 1,431,940,075 |
| changed_source_at_original_offset | 41,442,029 |

[pipe 前 50 逐函数放置](evidence/52-k5a-evening/top50.json) · [消费诊断与函数差集](evidence/52-k5a-evening/consumption.json)

[工具身份](evidence/52-k5a-evening/symbolizer.json)
