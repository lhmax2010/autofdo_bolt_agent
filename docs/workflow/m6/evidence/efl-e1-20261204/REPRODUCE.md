# EFL E1 主机复现

已有输入是 32 号构建的 WORKDIR/temp/efl-build-env-20261204（含只读 materialized4、prepared-sources 和 materialized-top）以及 S5-REF 封存的 read_only_sysroot/emul。构建参数、编译器和包体身份以 32 号报告为准。

在 WORKDIR/temp/ 下新建独立的实验目录，将本目录中的 `efl/` 和 `src/` 按原相对路径放入其中。按项目长作业约定，通过 systemd 用户单元、心跳与终态收据监督器，用 nice 19、ionice -c3 启动 `python3 -Bu <实验目录>/efl/build-arm.py`。驱动会独占 WORKDIR/temp/host-gbs.lock，检查资源，以相同的 ARM 用户命名空间运行夹具后进行 rpmbuild。单独运行同一调度和锁下的 `efl/frame-build.py` 生成 launcher 与 shim。原始构建树和板上镜像独立。

板上采集器需要一个每轮新建且属于测试 UID 的私有目录。将 C_E DSO 和未插桩的 libm6_e1_entry.so 放入同一私有链接搜索路径，设置 M6_E1_TRACE_DIR 后启动应用。进程结束再用 `python3 -B src/trace.py <PID>.e1` 解码已提交行。原子预留的 sequence 从 0 开始。relative_lr 是相对 DSO 加载基址的返回地址，Thumb 位已清；调用点是 relative_lr 减 1。转换为文件偏移时在对应 build-id 的可执行 PT_LOAD 上用 p_offset + relative_lr - 1 - p_vaddr，检查文件界限。无 build-id、丢弃和未提交序号须保留为诊断。记录器在没有 M6_E1_TRACE_DIR 的进程中不建 trace 文件。

首帧回执用 `python3 -B src/read_frame.py <回执> <真实退出码>` 核验。目标内部窗口名与命令行 -to 显示名分别传入。当前夹具、编译 SHA 及板上 Button 各有独立证据，主机 ARM 夹具使用构建驱动记录的 sandbox.json。
