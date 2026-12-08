# K5a 补丁更新构建

**正在构建**。2026-12-08T02:24:01.878-08:00 取得 `host-gbs.lock` 独占锁，I/O full avg60 为 10.14%，主机可用内存 18.26 GiB，/home 可用 134.22 GiB。开工门槛分别为 <50%、≥10 GiB 与 ≥60 GiB。构建单元为 nice 19、idle I/O、MemoryMax=6 GiB、禁用 swap。两臂独立于板上阶段。

6.12.81 至 6.12.87 增量涉及 687 个文件、1,194 个可识别的函数位置，旧 profile 的 2,151 个根中直接修改两个。两臂使用同一内建配置；构建前 olddefconfig 的 SHA-256 均为 ac020bd03703952f457e818502b8378fe697da5cf654ca0613aeb9eb416b4ce1。[模块清单](evidence/52-k5a/builtins.json) · [配置展开](evidence/52-k5a-preview/receipt.json)

主机重启后缺少 ARM binfmt 处理器。首个单命名空间探针无法挂载私有 binfmt，未开始内核编译。恢复后的命名空间仅为本作业注册 ARM 解释器，冻结 ARM 环境以 UID 1000、CapEff=0 运行，已识别 clang 22.1.8、RPM 4.14.1。宿主机注册表保持原样。编译时间、镜像和消费审计由各臂产物收据给出。[开工读数](evidence/52-k5a-dec08-admission/gate.json) · [工具输出](evidence/52-k5a-dec08-admission/guest.json)
