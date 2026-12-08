# K5a 更新内核与旧 GCOV profile

本轮状态 **STOP**。起始 2026-12-08T02:36:51.211-08:00，结束 2026-12-08T06:03:10.199-08:00。

在 6.12.87 上以相同的十项内建配置比较无 profile 与原 GCOV profile。稳定补丁涉及 687 个文件、1,194 个可识别的函数位置、2/2,151 个直接编辑的旧训练根（copy_process、taskstats_exit）。[内建清单](evidence/52-k5a/builtins.json) · [配置展开](evidence/52-k5a-preview/receipt.json)

首次取得独占锁时，可用内存 17.41 GiB，/home 可用 128.13 GiB，I/O full avg60 15.09%。作业内存上限 6 GiB，nice 19，idle I/O。

冻结构建根和 RPM 头在准备步骤核对。主机缺失 ARM 格式处理器时，在单次构建命令私有的用户命名空间使用 冻结构建根自带的 qemu-arm 9.2.3，执行目标程序前清空能力集。宿主机的 5.2.0 运行 bpf_doc.py 返回 132；同一脚本与输入在 9.2.3 生成 175,774 B 并返回 0。详见模拟器收据。


停止于 base-first。原因 RuntimeError('base-first failed; /home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/kernel-afdo-k0/dec08-kernel-qemu923/work/builds/base-first/build.log')。缺少完整构建收据的项目保持未验证。

[门禁读数](evidence/52-k5a-dec08-qemu923/admissions.jsonl) · [终态收据](evidence/52-k5a-dec08-qemu923/terminal.json)
