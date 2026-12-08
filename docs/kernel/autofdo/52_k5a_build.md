# K5a 补丁更新构建

**K′-BASE 首轮已重新开工。** 2026-12-08T02:36:51.211-08:00 取得独占锁，可用内存 17.41 GiB，/home 可用 128.13 GiB，I/O full avg60 15.09%。四轮依次为 BASE、AFDO-OLD、BASE 复现、AFDO-OLD 复现，作业使用 nice 19、idle I/O、6 GiB 内存上限，禁用 swap。

上一尝试的 rpmbuild 用时 562.87 秒，退出码 1。配套 perf 生成头文件时，宿主机的 QEMU 5.2.0 运行冻结 ARM Python 得到 SIGILL（132）。对相同脚本、解释器和 bpf.h，冻结构建根自带的 QEMU 9.2.3 退出码为 0，输出 175,774 B，SHA-256 为 `1df7c8edc01762ac7557ba696b6d3f81f54a4fd418ed9b2e483391ce03fb7ba2`。通过私有 binfmt 运行同一 shebang 也得到相同 SHA。各次运行以独立目录保存。 [两种模拟器及私有注册的对照](evidence/52-k5a-dec08-emulator/registered-qemu-probe.json) · [上次终态](evidence/52-k5a-dec08/terminal.json)

源树从 6.12.80 更新到 6.12.87，涉及 687 个文件、1,194 个函数位置，旧训练根直接修改 2/2,151。上次 BASE 的实际 olddefconfig 与两臂预检 SHA 均为 `ac020bd03703952f457e818502b8378fe697da5cf654ca0613aeb9eb416b4ce1`。130 个 RPM 头、LLVM 22.1.8、源码归档与原 GCOV profile 均已复核。两个最终配置、镜像额度、消费、pipe 前 50 放置和逐字节复现以完成收据为准。 [配置预检](evidence/52-k5a-preview/receipt.json) · [10 项内建功能](evidence/52-k5a/builtins.json)
