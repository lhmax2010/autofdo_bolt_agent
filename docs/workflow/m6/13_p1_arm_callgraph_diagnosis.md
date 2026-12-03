# M6 L3 · P1 ARM 调用图链接失败

P1-DEF 的单个编译单元重放及独立最小复现均确认根因。FFmpeg 源码直接调用 `log10`。Clang 在 LLVM 优化阶段之前就生成了 `llvm.log10.f64`。LLVM 22.1.8 的 ARM32 目标报告该 intrinsic 将降级为调用，`CGProfilePass` 因此把它记录为热边。机器指令调用 libm 的 `log10`，但 ELF 调用图记录仍使用 intrinsic 名称。P1 的生产构建保持在已登记的失败停点。 [初次停点](11_l3_p1_link_stop.md) · [LLVM ARM 目标源码](https://llvm.org/docs/doxygen/ARMTargetTransformInfo_8cpp_source.html) · [LLVM 调用图 pass 源码](https://www.llvm.org/docs/doxygen/CGProfile_8cpp_source.html)

## 单编译单元定位

- 冻结 BUILD 内扫描 libavutil 的目标文件，唯一的 `U llvm.log10.f64` 位于 `libavutil/timestamp.o`。对应函数为 `av_ts_make_time_string2`。`.text` 的 Thumb 调用重定位指向 `log10`，intrinsic 的 `R_ARM_NONE` 重定位在 `.rel.llvm.call-graph-profile`。
- 使用实际 Clang 22.1.8 包及 `make -n V=1` 取出的原编译参数。补上原对象记录的 ARMv7 Tizen target 和冻结 resource-dir，把宿主 sysroot、profile 与产物路径映射到保留副本。普通回放的 relocation 与原对象一致。加入 `-Rpass=pgo-icall-prom` 后无提升 remark。
- 原 `-save-temps=obj` 的驱动子进程在宿主加载器环境中无法直接启动。保留该退出记录，再从驱动的 `-###` 取四条原命令，逐条使用冻结加载器执行，得到 `.i`、`.bc`、`.s` 与目标文件。无 LLVM passes 的 IR 已有直接 intrinsic 调用，优化后 IR 的 `CG Profile` 为 `{av_ts_make_time_string2, llvm.log10.f64, 1830}`，汇编中有同一 `.cg_profile` 条目。
- 本地 LLVM 源码基线 `f999bd40` 对应 `clang/lib/CodeGen/CGBuiltin.cpp:2908`、`llvm/lib/Target/ARM/ARMTargetTransformInfo.cpp:2231`、`llvm/lib/Transforms/Instrumentation/CGProfile.cpp:52` 及 `llvm/lib/MC/MCELFStreamer.cpp:318`。Tizen AArch64 交叉编译的同一非零最小 profile 不产生该符号，符合通用 TTI 在 `llvm/include/llvm/Analysis/TargetTransformInfoImpl.h:182` 排除 intrinsic 的行为。 [指令、IR 及重定位取证](evidence/l3-p1-callgraph-20261202/compiler-and-relocation-evidence.txt) · [命令与退出码](evidence/l3-p1-callgraph-20261202/commands.jsonl) · [原件 SHA](evidence/l3-p1-callgraph-20261202/raw-index.json)

## P1 与 RPi5 profile 对照

`llvm-profdata show --counts --ic-targets --function=av_ts_make_time_string2` 对两份封存 profile 都返回同一函数 hash `0x0b8718566187c1ee`、10 个计数器及 **0 个间接调用点**。P1 的计数为 `[1860, 5280, 1880, 1880, 120, 1760, 0, 1860, 1830, 870]`。RPi5 该函数十项计数全为 0。在 ARM32 上只替换为 RPi5 封存 profile，原编译单元同样没有产生 `llvm.log10.f64`。本例中目标架构与该热边的计数均能解释两次构建的差异。 [P1 计数](evidence/l3-p1-callgraph-20261202/P1-profile.stdout) · [RPi5 计数](evidence/l3-p1-callgraph-20261202/RPi5-profile.stdout) · [ARM 使用 RPi5 profile 的符号](evidence/l3-p1-callgraph-20261202/arm-with-rpi5-profile.nm)

## 最小复现与对照

一个 C 文件和一份 IR 计数 profile 文本足以复现。脚本包含精确命令、LLVM 22.1.8 工具和 ARM sysroot 参数。ARM 默认与 `-mllvm -disable-icp` 均可产生共享库，但最终 `--no-allow-shlib-undefined` 链接退出 1，报相同错误。只对单元使用 `-fno-builtin-log10` 后，最小复现最终链接退出 0，真实 `timestamp.o` 的重放也只保留正常的 `log10` 调用。原函数没有可排除的 ICP 调用点，故按函数排除 ICP 对该故障没有对应作用。 [C 文件](evidence/l3-p1-callgraph-20261202/repro.c) · [profile](evidence/l3-p1-callgraph-20261202/repro.proftext) · [复现脚本](evidence/l3-p1-callgraph-20261202/reproduce.sh) · [实跑结果](evidence/l3-p1-callgraph-20261202/reproduce-run.txt)

PM 的继续授权以 ICP 假设成立为条件。现有证据指向调用图记录，P1 停止。诊断未将对照参数写入任何实验构建，也未启动完整 GBS、F 采集或正式计时。
