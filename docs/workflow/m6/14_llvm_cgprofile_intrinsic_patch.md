# LLVM CGProfile intrinsic 修复草案

LLVM 22.1.8 的 ARM32 后端将部分数学 intrinsic 标记为会降级为调用。CGProfile 记录原 intrinsic 名称，机器指令最终调用的是另一个库符号。ELF 中的调用图重定位可以把未定义的 intrinsic 符号传给最终链接。报告 13 用一个 C 文件和一份 profile 复现了这一点。[根因与最小复现](13_p1_arm_callgraph_diagnosis.md)

草案在 CGProfile 累加边权时排除 intrinsic，避免写入无法直接供链接器使用的符号名。仍保留普通直接和间接调用边。该方案会丢弃降级为 libcall 的 intrinsic 边，后续可考虑在有确定映射时用实际库符号替代。

补丁含两份 lit 用例，分别针对 Thumb ARM32 和 AArch64。它们要求普通调用边仍存在，同时排除 intrinsic 边。补丁在本地冻结源码上通过 git apply --check。本轮未构建 LLVM，修复后的 lit 用例待用新构建验证。实验工具链保持原样。[补丁草案](evidence/cgprofile-intrinsic-draft/0001-cgprofile-skip-intrinsic-symbols.patch)
