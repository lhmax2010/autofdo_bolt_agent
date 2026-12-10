# LLVM upstream patch preparation

Both standalone patches apply cleanly to Tizen LLVM 22.1.8, commit `f999bd406c0a70fe8107aa992164fe6945c5d46a`. The available LLVM checkout has no upstream `main` ref. Each format-patch has this commit as its immediate parent. The two changes can be applied independently. External submission is pending.

| Component | Source commit | Format-patch SHA-256 | Before, pass / fail¹ | After, pass / fail |
| --- | --- | --- | ---: | ---: |
| [CGProfile](evidence/upstream-prep/cg.patch) | `0ff9178fa1ecef19ed312f0ae7df4509e36bb1a2` | `329cc78986812138f2dba7ff3881020d2563bf3bbb6461c0c393365193577180` | 1 / 2 | 8 / 0 |
| [LLD ELF BP](evidence/upstream-prep/lld.patch) | `338f757f6373d7ac3ebdfb7f6d18ddc2491f6ce7` | `e800af59ef578a393ea4d60344918d479779fd7c5965216cdf0329360595be20` | 0 / 2 | 4 / 0 |

¹ Before-patch runs cover the new regression cases only. After-patch runs also cover existing related tests. A before-patch failure means that the assertion detecting the original defect fired. All selected tests ran. [Per-test results and tool identities](evidence/upstream-prep/lit-results.json)

## CGProfile intrinsic callees

With a nonzero function entry count, Thumb target cost information can classify a math intrinsic as a call. For `llvm.log10.f64`, the generated instruction calls `log10` but the call graph relocation names the intrinsic. That unresolved symbol can reach the final ELF link. The patch filters intrinsic callees before accumulating edge weights. Calls to ordinary functions, including resolved indirect targets, remain eligible. The change is target-independent. The demonstrated effect is on 32-bit ARM; AArch64 is a control whose original behavior already passes. [Original diagnosis](13_p1_arm_callgraph_diagnosis.md) · [Candidate patch](14_llvm_cgprofile_intrinsic_patch.md)

Run `opt -passes=cg-profile` on the included Thumb and AArch64 IR fixtures and inspect the metadata. The ARM CodeGen fixture also pipes the optimized bitcode through `llc` and checks the undefined symbols with `llvm-nm`: `log10` and the ordinary callee must appear, and the intrinsic must be absent. The patched optimizer links the actual modified translation unit and the release LLVM static components into the standard opt driver. The code generator and auxiliary LLVM tools are the release binaries. Tests use ordinary pass and target options.

## LLD ELF balanced partitioning

On ARM or AArch64, a local mapping symbol can precede the profileable function in an ELF section. The first symbol used to occupy the section’s sole slot in the temporal-name index. The patch retains section order, substitutes the first function or object for a mapping-symbol representative, and retains the mapping symbol if no such symbol follows. The predicate checks the target machine, local binding, NOTYPE, and mapping-symbol spelling. [Linker diagnosis and binary regression](41_lld_bp_mapping_symbol.md)

Both new fixtures link an object with local cold and hot functions in separate sections and a temporal trace naming only hot. The verbose prefix count and final symbol order distinguish the baseline from the patched linker. The tests use the validated report-41 linker: its patched implementation was compared byte-for-byte with the rebased source, and its executable SHA-256 matches the report. The AArch64 test is additional coverage.

## Test scope

The host ran LLVM 22.1.8 lit on byte-identical copies of the selected files with their input fixtures, using the SDK loader and target tools. FileCheck, split-file and not were supplied by LLVM 18 tools. The two existing ELF BP tests include the stress case. The following table lists the actual scope; a dash denotes a test outside the before-patch run.

| Test (LLVM source-relative) | Before | After |
| --- | --- | --- |
| `llvm/test/CodeGen/ARM/cg-profile-intrinsic-libcall.ll` | FAIL | PASS |
| `llvm/test/CodeGen/ARM/log2_not_readnone.ll` | — | PASS |
| `llvm/test/Instrumentation/cgprofile.ll` | — | PASS |
| `llvm/test/MC/ELF/cgprofile.ll` | — | PASS |
| `llvm/test/Transforms/FunctionImport/cg_profile.ll` | — | PASS |
| `llvm/test/Transforms/PGOProfile/cg-profile-intrinsic-aarch64.ll` | PASS | PASS |
| `llvm/test/Transforms/PGOProfile/cg-profile-intrinsic-arm.ll` | FAIL | PASS |
| `llvm/test/Transforms/StripSymbols/strip-cg-profile.ll` | — | PASS |
| `lld/test/ELF/aarch64-bp-mapping-symbol.s` | FAIL | PASS |
| `lld/test/ELF/arm-bp-mapping-symbol.s` | FAIL | PASS |
| `lld/test/ELF/bp-section-orderer-stress.s` | — | PASS |
| `lld/test/ELF/bp-section-orderer.s` | — | PASS |

For an upstream build configured with ARM, AArch64, and X86 targets, apply either mail patch with `git am`, build the affected tools and test utilities, then pass the corresponding test paths above to the build tree’s `llvm-lit -v`. The SDK run covered this selection of tests only.
