# K5a 更新内核与旧 GCOV profile

本轮状态 **STOP**。起始 2026-12-08T02:36:51.211-08:00，结束 2026-12-08T06:03:10.199-08:00。

在 6.12.87 上以相同的十项内建配置比较无 profile 与原 GCOV profile。稳定补丁涉及 687 个文件、1,194 个可识别的函数位置、2/2,151 个直接编辑的旧训练根（copy_process、taskstats_exit）。[内建清单](evidence/52-k5a/builtins.json) · [配置展开](evidence/52-k5a-preview/receipt.json)

首次取得独占锁时，可用内存 17.41 GiB，/home 可用 128.13 GiB，I/O full avg60 15.09%。作业内存上限 6 GiB，nice 19，idle I/O。

冻结构建根和 RPM 头在准备步骤核对。主机缺失 ARM 格式处理器时，在单次构建命令私有的用户命名空间使用 冻结构建根自带的 qemu-arm 9.2.3，执行目标程序前清空能力集。宿主机的 5.2.0 运行 bpf_doc.py 返回 132；同一脚本与输入在 9.2.3 生成 175,774 B 并返回 0。详见模拟器收据。


停止于 base-first。原因 RuntimeError('base-first failed; /home/linhao/Toolchain/development/llvm_autofdo_bolt_agent/temp/kernel-afdo-k0/dec08-kernel-qemu923/work/builds/base-first/build.log')。缺少完整构建收据的项目保持未验证。

[门禁读数](evidence/52-k5a-dec08-qemu923/admissions.jsonl) · [终态收据](evidence/52-k5a-dec08-qemu923/terminal.json)

## 12 月 8 日复核首个致命错误

使用冻结 QEMU 9.2.3 的 BASE 首轮运行 12,373.82 秒（3 小时 26 分 14 秒），rpmbuild 退出码 1。日志第 28,981 行首先报告 `unknown warning option '-Werror=missing-attributes'`，对应 `drivers/tizen-k5/logger.o`。第 28,992 行同一诊断对应 `proc-tsm.o`。前面的管道写端提前关闭等消息没有中止相应构建；后面的 make 与 RPM 错误是编译失败的传播结果。该轮没有产生可验收的镜像。

两条实际 clang 命令同时包含内核的 `-Werror=unknown-warning-option` 和对象私有的 `-Wno-error=missing-attributes`。第二个参数来自十项驱动内建适配所带入的 `drivers/tizen-k5/Makefile` 第 12、17 行。Clang 22.1.8 不识别此 GCC 警告组，按前一个选项将诊断升级为错误。这是本地内建适配与冻结编译器的兼容问题。该轮已通过先前在 QEMU 5.2.0 出错的 perf 头文件生成步骤，BASE 没有使用 profile。日志未显示 6.12.81–87 稳定补丁或模拟器导致这两条诊断。[日志身份、报错行与实际对象参数](evidence/52-k5a-warning-diagnosis/cause.json)

修复方案是在本地集成 Makefile 用 `CONFIG_CC_IS_GCC=y` 保护上述两个对象的 GCC 专用参数。保留全局警告策略、四项 logger 缓冲区宏、proc-tsm 的线程组统计宏、十项内建、冻结工具链及旧 profile。K4c 完成并交板后，先在冻结环境用原 argv 去掉这一个参数复核两个对象，再在新目录以同一修复树独立构建两臂及各自复现轮，重新执行尺寸、消费与 ABI 核对。此段只登记诊断和方案。

## 夜间两臂共用的兼容补丁与对象验证

驱动 Makefile 的 GCC 条件补丁 SHA-256 为 `40452de19ce6f2616804be213209609be8b667d9f9ea0cc770aaa1532129f358`。两条原编译命令在相同的 Clang 22.1.8 冻结环境中各去掉该对象的 GCC 专用选项，保留全局警告策略、日志缓冲区和线程组宏。logger.o 和 proc-tsm.o 均返回 0。完整内核、消费和复现尚待四轮构建。 [补丁](evidence/52-k5a-night-probes/gcc-warning.patch) · [两条 argv 和目标文件 SHA](evidence/52-k5a-night-probes/targeted-object-check.json)
