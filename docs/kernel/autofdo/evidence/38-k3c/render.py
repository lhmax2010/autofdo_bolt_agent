"""Render the K3c report and publishable evidence from bounded offline receipts."""
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import shutil
import sys

root, local, repo = map(Path, sys.argv[1:])
src = local / "results"
docs = repo / "docs/kernel/autofdo"
evidence = docs / "evidence/38-k3c"
link = "evidence/38-k3c"
kernel = root / "temp/kernel-afdo-k0"


def read(path):
    return json.loads(path.read_text())


def link_to(name, label):
    return f"[{label}]({link}/{name})"


def sha(path):
    with path.open("rb") as data:
        return file_digest(data, "sha256").hexdigest()


def table(header, rows):
    return ["| " + " | ".join(header) + " |", "| " + " | ".join(["---"] * len(header)) + " |",
            *["| " + " | ".join(map(str, row)) + " |" for row in rows], ""]


def integer(n):
    return f"{n:,}"


def mb(n):
    return f"{n/1_000_000:.1f}"


def pct(n):
    return f"{100*n:.2f}%"


L, W, S, E = (read(src / name) for name in ("layout.json", "weights.json", "stacks.json", "gcov-all-estimates.json"))
g, h = (L["images"][key] for key in ("gcov", "hyb_v2"))
top = L["pipe_top50"]
edges = S["pipe_anchored_edges"]
H = W["thresholds"]["hyb_v2"][0]
assert H == 220564
burn = [(notes, read(folder / "consumption/results.json")) for notes, folder in (
    ("gcov", kernel / "k2c/gcov/artifacts/arm-rpi4"),
    ("hyb_v2", kernel / "k3/hyb-v2/artifacts/arm-rpi4"))]
remarks = {label: {(row["name"], row["object"]): row for row in value["functions"]} for label, value in burn}
common = sorted(set(remarks["gcov"]) & set(remarks["hyb_v2"]))
comparison = {}
for name, obj in common:
    one, two = (remarks[ver][name, obj] for ver in ("gcov", "hyb_v2"))
    comparison[name] = {"object": obj,
        "gcov": {key: one[key] for key in ("coverage", "applied", "final_hot")},
        "hyb_v2": {key: two[key] for key in ("coverage", "applied", "final_hot")}}
diff_links = {key: [n for n, row in comparison.items() if row["gcov"][key] != row["hyb_v2"][key]]
              for key in ("coverage", "applied", "final_hot")}
(src / "consumption-overlap.json").write_text(json.dumps({"common": comparison, "different": diff_links},
                                                       ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def region(row):
    return (".text" if row["region"] == "ordinary .text" else row["region"]) + (
        f"（{row['input']}）" if row["input"] not in (row["region"], row["region"] + ".", ".text") else "")


def body_repr(image, name):
    row = image["functions"][name]
    parts = [f"`0x{x['address']:08x}` / {x['size']} B / {region(x)}" for x in row["out_of_line"]]
    if row["inlined_into"]:
        inline = next(iter(row["inlined_into"]))
        parts.append(f"另见内联 `{inline['outer']}`@0x{inline['address']:08x}" if parts else
                     f"内联于 `{inline['outer']}`@0x{inline['address']:08x}")
    return "，".join(parts) if parts else "扫描范围内无匹配"


def raw_size(image, name):
    return sum(r["size"] for r in image["functions"][name]["out_of_line"])


def layout_moves(previous, current):
    return [n for n in S["workload_symbols"] if (old := previous["functions"][n]["out_of_line"])
            and (new := current["functions"][n]["out_of_line"]) and
            {s["region"] for s in old} != {s["region"] for s in new}]


moved = layout_moves(g, h)
hot_moved = [n for n in moved if any(r["region"] == ".text.hot" for r in h["functions"][n]["out_of_line"])]
top_region = Counter(next(iter(g["functions"][n]["out_of_line"]), {}).get("region", "none") for n in top)
assert len(top) == 50 and len(edges) == 15 and len(moved) == 12
assert not any(set(changes) & set(top) for changes in W["common_changes"].values())
assert all(g["functions"][n]["out_of_line"] for n in ("pipe_read", "pipe_write", "arm_copy_from_user", "rcu_all_qs", "set_ptes"))
s = L["coverage"]["static"]
d = L["coverage"]["dynamic"]
o = E["observed_pipe"]
sc = E["scenario"]
cover = E["coverage"]
rows = ["# K3c HYB-v2 的 pipe 差距与全内核 GCOV 静态可行性", "",
    "**建议暂缓全内核 GCOV。** 两次各自相对 K-BASE 的配对测量中，HYB-v2 的 pipe 为 −3.194%，K-AFDO-GCOV 为 −7.027%，改进幅度相差 3.833 个百分点。合并后 GCOV pipe Top 50 的 profile 热度分类和链接区域均未变。HYB-v2 加入 R1 上下文后，已观察 pipe 路径周围的代码与布局也发生变化，L1I refill 的反向变化最值得跟踪。现有归档不足以把差距量化归因到具体函数、指令或链接顺序。 [K2c GCOV 测量](32_k2c_gcov.md) · [K3b HYB-v2 测量](37_k3b_hybrid_v2_measurement.md) · " + link_to("index.json", "证据索引"), "",
    "## R1 函数与 pipe 调用链", "",
    "从 K3a 三段已合并 GCOV pipe profile 按入口次数沿用同一前 50。读取三个 K1e 原始 `perf.data`，固定 CPU3、comm=`sched-pipe`，使用 K-BASE 的已验证 build-id 与 ARM32 ELF 有尺寸符号映射栈帧。叶 PC 原样，父帧用 A32 返回地址减 4。只纳入含 `pipe_read` 或 `pipe_write` 且含一个 Top 50 函数的栈，共 "
      + integer(sum(s["counts"]["sched_pipe_with_pipe_and_top50"] for s in S["sessions"]))
      + f" 条，涉及 {len(S['workload_symbols'])} 个已解析函数名，其中 {len(L['scope']['pipe_top50_in_observed_path'])} 个在 Top 50。对 846 个 R1 根按相对栈序找调用者与被调用者，主要口径得到 {len(edges)} 个；放宽 pipe 入口条件后有 {len(S['all_sched_pipe_cpu3_edges'])} 个。定时器、软中断与 TCP 路径可出现在任务被中断的栈上，表中栈关系包含这类同栈。高频三条相邻边经 K-BASE A32 `bl` 验证。 [K3a 选取规则](36_k3a_hybrid_v2_and_pipe_gap.md) · " + link_to("stacks.json", "逐边方向和频次") + " · " + link_to("direct-calls.txt", "三条直接调用"), "",
    "权重取已封存 HYB-v2 的最终值，R1 缩放因子为 99,004。入口使用初始 `head+1`，15 个函数均为 1。表中的热度倍数按该根及其内联上下文的最大单行计数除以 220,564，自己的最大行另列。每行列出最常见的 Top 50 栈关系，完整多边关系和 846 个新增根见收据。 " + link_to("weights.json", "profile 权重与分类"), ""]
weight_rows = []
for n, w in sorted(W["r1_pipe_anchored"].items(), key=lambda item: (-max(r["count"] for r in edges[item[0]]), item[0])):
    edge = edges[n][0]
    order = (n, edge["top50"]) if edge["r1_is"] == "caller" else (edge["top50"], n)
    age = f"`{order[0]}` → `{order[1]}` ×{edge['count']:,}" + ("（相邻）" if edge["adjacent"] else "")
    heat = {"hot":"热", "warm":"未达热阈值", "cold":"冷"}[w["line_class_including_inlines"]]
    weight_rows.append((f"`{n}`", age, integer(w["total"]), integer(w["own_line_max"]), integer(w["line_max"]),
                        f"{w['line_max']/H:.2f}× {heat}"))
rows += table(("R1 外层函数", "Top 50 关系，调用方向", "函数头总重", "本体最大行", "含内联最大行", "相对热阈值"), weight_rows)

rows += ["## 两版消费、代码生成与布局", "",
    f"两个原始保留 ELF 的 GNU build-id 均与构建收据匹配。热区与冷区按配套 map 的输入节和链接符号标记识别，最终输出同属 .text。Top 50 在两版均有 {50-top_region['none']} 个带尺寸的非内联正文，其中 {top_region['.text.hot']} 个在热区、{top_region['.text.unlikely']} 个在冷区、{top_region['ordinary .text']} 个位于其它 .text。38 个正文中 15 个在所扫调用者中也出现内联实例，另有 3 个只有内联实例，余下 9 个在扫描范围内未找到可归属实例。内联检查使用两版 DWARF，范围为所观察路径及 Top 50 的正文，4 B 步进。静态地址覆盖以完整已发射函数区间及所见内联 PC 计算，可能包括未执行字节和 literal pool。 " + link_to("layout.json", "全部地址、尺寸、内联和窗口") + " · " + link_to("functions.tsv", "逐函数对照"), "",
    "以下位置为代表性函数。未在 Top 50 的 `pipe_read`、`pipe_write` 作为实际栈入口额外列入。", ""]
selected = ("pipe_read", "pipe_write", "_copy_from_iter", "__schedule", "mutex_lock", "_raw_spin_unlock_irqrestore",
            "arch_local_irq_restore", "update_curr", "arm_copy_from_user", "rcu_all_qs", "set_ptes", "run_timer_softirq", "vfs_write")
rows += table(("函数", "K-AFDO-GCOV 地址 / 大小 / 区域", "HYB-v2 地址 / 大小 / 区域"),
              [(f"`{n}`", body_repr(g, n), body_repr(h, n)) for n in selected])
groups = (("pipe 栈所有已解析函数", "pipe_path"), ("栈中 14 个 Top 50", "top50_on_pipe_stack"),
          ("GCOV Top 50", "top50"), ("主口径 15 个 R1", "pipe_r1"))
def footprints(img, group):
    row = img["footprint"][group]
    return " / ".join(str(row[k]["with_observed_inlines_count"]) for k in ("4096", "65536", "64"))
rows += table(("函数集合", "GCOV 的 4 KiB 页 / 64 KiB 窗口 / 64 B 块", "HYB-v2 的 4 KiB 页 / 64 KiB 窗口 / 64 B 块"),
              [(label, footprints(g, group), footprints(h, group)) for label, group in groups])
rows += [
    f"已观察路径中有 {len(hot_moved)} 个函数从普通 .text 进入热区，另有 1 个从普通 .text 进入冷区。三条直接边对应的 R1 函数均由普通 .text 进入热区，`rcu_all_qs` 从 256 B 增至 412 B，`set_ptes` 从 184 B 增至 224 B。另有 `run_timer_softirq` 从 {raw_size(g, 'run_timer_softirq'):,} B 增至 {raw_size(h, 'run_timer_softirq'):,} B。HYB-v2 的全局热区由 334,492 B 扩至 559,656 B，带 call-graph profile 的对象由 159 增至 388。pipe 路径静态覆盖页与窗口缩小，64 B 块数从 893 到 897。静态覆盖不提供动态访问顺序、缓存组竞争或频度。 " + link_to("layout.json", "区间与覆盖并集"), "",
    "共同的 2,151 个 GCOV 根逐项比对。热阈值由 267,764 降至 220,564，冷阈值由 54 升至 60。按 `head+1` 有 37 个温→热、12 个温→冷。按最大行计数有 39 个温→热、9 个温→冷，含内联与仅本体的数量相同。Top 50 和已观察 pipe 路径中共同的 GCOV 根均无这三种分类变化。846 个新增 R1 根在 GCOV 中无记录，其中 294 个根的上下文至少有一条热行，235 个根自己的行达到热阈值。 " + link_to("weights.json", "迁移函数及两边数值"), "",
    f"已有诊断重放的前 20 列表重合 {len(common)} 个函数，归档记录覆盖率 {len(common) - len(diff_links['coverage'])}/{len(common)} 相同，正值 AppliedSamples 汇总在 {len(diff_links['applied'])} 个发生变化。HYB-v2 同时带 FS discriminator 标记，GCOV 文件无该标记。LLVM 依标记选择完整或基础调用点 discriminator，见 `SampleProf.cpp:292–305`、`SampleProfReader.cpp:846–856`。两版归档无法把该项与新增 R1 内联及布局输入的效应分别估计。 " + link_to("consumption-overlap.json", "已有重放对照") + " · [profile 标记](evidence/36-k3a/hyb-v2-gate.json)", "",
    "机制计数中，pipe 的 L1I refill 相对各自 K-BASE 为 GCOV −23.594%、HYB-v2 +14.029%，内核 cycles 为 −5.316%、−1.973%，内核指令为 −5.817%、−4.859%。r02 与 r10 的降幅在 HYB-v2 更大。证据支持 HYB-v2 改变了热路径周围的最终代码与取指行为，现有数据不足以确定 L1I refill 增量的具体来源及其对墙钟的独立贡献。两个效应估计来自独立的 K-BASE 配对。 [GCOV 机制计数](evidence/32-k2c-gcov/board/mechanism-analysis.json) · [HYB-v2 机制计数](evidence/37-k3b/board/mechanism-analysis.json)", "",
    "## 全内核 GCOV 静态可行性", "",
    "Linux 6.12.80 / ARM32 可配置。K-BASE `7fffbec5` 的 `arch/arm/Kconfig:32` 选择 `ARCH_HAS_GCOV_PROFILE_ALL`。`kernel/gcov/Kconfig:4–10,37–51` 要求 DEBUG_FS、关闭 COMPILE_TEST、满足架构门禁，并由 GCOV_KERNEL 启用 CONSTRUCTORS。归档 arm-rpi4 配置符合前提，K2a 已在同源配置通过 olddefconfig。 `scripts/Makefile.lib:153–160,233–234` 依对象、目录、全局选项决定 C 编译是否加覆盖参数，默认全量包括内建与模块。全量仍需独立 release、模块及 ABI 核验。 [K2a 配置收据](evidence/29-k2a/r2/gcov-config.diff) · [K2b ABI](31_k2b_kgcov_training.md)", "",
    "- 保持 `noinstr`、`__cpuidle` 与其它 `__no_profile` 路径排除。`include/linux/compiler_types.h:385–402`、`include/linux/compiler_attributes.h:251–255` 给 Clang 跳过单函数的属性，K2a 的 A32 notes 探针已验证。通用入口 C 若进入配置，保持 `kernel/entry/common.c:74,215–236,328,369–389` 的标注。ARM32 现用的 `arch/arm/kernel/entry-armv.S`、`entry-common.S`、`head.S`、`head-common.S` 等汇编入口天然不走 C 插桩。 [noinstr 试验证据](evidence/29-k2a/r2/fixture/arm-noinstr-proof.json)",
    "- 保持独立链接的 `arch/arm/boot/compressed/`、`arch/arm/vdso/` 独立 C 对象与 host 工具在全局 GCOV 之外。引用见 `arch/arm/boot/compressed/Makefile:9–15,91–100,148–151` 和 `arch/arm/vdso/Makefile:6–23,39–44`。不要为这两个目录设置局部 `GCOV_PROFILE := y`。已显式保持关闭的 ARM 可见测试对象为 `lib/test_bitmap.o`。 [已有排除清单](evidence/29-k2a/r2/gcov-exclusions-relative.txt)",
    "- 首轮全量方案应把 `init/main.o` 和 `kernel/gcov/{base,fs,clang}.o` 作为保守排除。前者含 `start_kernel` 和构造器调度，后者负责登记、清零和导出。启动、次级 CPU 和异常恢复经 C 入口的最早调用还需审计，例见 `arch/arm/kernel/setup.c:1102`、`arch/arm/mm/fault.c:646–663`。普通 `__init` 自身不会关闭 GCOV。当前源码未声明整目录 ARM 启动 C 均需排除，静态估算保留这一不确定性。", "",
    f"同一 arm-rpi4 vmlinux map 中按 C 对象输入代码大小计量。选择性 GCOV 对应 {s['selective_gcno_TUs_with_c_text']:,} 个带 C 代码的已链接单元，占 {pct(cover['selective_c_text_share'])} 静态 C 代码字节。全局选项减去上述保守排除和已标注段，可覆盖约 {s['eligible_c_TUs']:,}/{s['linked_c_TUs']:,} 个 C 单元和 {pct(cover['eligible_c_text_share'])} C 代码字节。这是启动审计前的静态上界，不含模块和未能判定源文件的输入。91.44% 的原口径是 K1e 五负载的 C 行权重，选择性覆盖 {d['selected']:,}/{d['known_c']:,}。全量在该口径最多再纳入 {d['remainder']:,} 权重，即 {100*cover['additional_c_line_weight_ceiling']:.2f} 个百分点。分母内有 2 权重无法唯一归属。 [目录选择](evidence/30-k2b/selection.json) · " + link_to("layout.json", "静态 C 对象统计"), "",
    "### 规模与训练成本", ""]
rows += table(("量", "归档观测", "全量估算及假设"), [
    ("构建", "K-BASE 完整 GBS 5,131 s。选择性 1,315 s 得到 XZ 镜像，4,942 s 打包被守卫终止",
     "约额外 4–24 min 的排程情景。假设 C 编译占原墙钟 50–80%，新增被插桩编译的 C 代码占 88%，单位编译开销增加 10–40%。完整打包耗时未测"),
    ("zImage", "K-BASE gzip 15.0 MB。选择性 gzip 17.4 MB、XZ 11.4 MB",
     f"按新增计数随 C 字节或 TU 数线性增长，gzip {mb(sc['projected_gzip_bytes'][0])}–{mb(sc['projected_gzip_bytes'][1])} MB，套用选择性压缩比时 XZ {mb(sc['projected_xz_bytes'][0])}–{mb(sc['projected_xz_bytes'][1])} MB。归档 boot_a 可用镜像上限 {integer(sc['boot_a_payload_limit_after_replacing_HYB_v2'])} B，情景值超出"),
    ("链接内存粗估", ".text 为 BASE 20.05 MB、选择性 24.87 MB。选择性链接地址跨度增加 4.97 MB",
     f"同模型推得 .text {mb(sc['projected_text_bytes'][0])}–{mb(sc['projected_text_bytes'][1])} MB，链接跨度增量 {mb(sc['projected_extra_linked_address_span_bytes'][0])}–{mb(sc['projected_extra_linked_address_span_bytes'][1])} MB。跨度含对齐空洞，实际驻留及模块、debugfs 开销待验证"),
    ("pipe 训练", f"固定 250,000 次，同配置负载日志中位 {o['kbase_median_s']:.3f} s（K1e 带 perf）与 {o['selective_median_s']:.3f} s（选择性 GCOV），比值 {o['selective_kbase_ratio']:.2f}×",
     f"假设新增动态区域每单位 C 行权重开销相同，示例为 BASE 的 {sc['full_pipe_ratio_assuming_same_overhead_per_C_sample_weight']:.2f}×。原对照跨内核与采集方式，且 91.44% 来自五负载合并"),
    ("pipe 导出", "每段 327 节点、2.286 MB tar，从开始导出到打包完成 9 s",
     f"每 TU 体积和导出速率不变时约 {mb(sc['full_gcda_tar_bytes_if_same_bytes_per_TU'])} MB、{sc['full_export_s_if_same_rate_per_TU'][0]} s 每段。读出期间仍有计数变化，逐文件快照偏差可能扩大"),
])
rows += ["上表是与实测选择性数据绑定的静态情景。对象级独立外推曾给出 gzip 约 39 MB，与本次情景都超出现有单镜像空间。XZ 压缩比、全量链接、启动、真实运行开销与模块增长仍待验证。 [七对象试验](29_k2a_irq_shadow_and_gcov.md) · [选择性构建记录](31_k2b_kgcov_training.md) · " + link_to("gcov-all-estimates.json", "数据和公式"), "",
    "建议优先做范围小且可解释的验证。可将选择性 GCOV 扩到 `kernel/rcu/tree.o`、`arch/arm/mm/mmu.o`、`arch/arm/lib/uaccess_with_memcpy.o`，再针对三条已确认调用比较计数与 R1 权重。全量 GCOV 等有独立启动空间和明确的增量覆盖需求再评估。", "",
    "本轮仅读主机归档，CPU 与 I/O 使用低优先级。首次解析发现记录中基准进程的 comm 为 `sched-pipe`，改按该名字和 CPU3 核对。函数正文按源码 C 对象匹配，头文件定义用 ELF 正文核验。 " + link_to("analysis.time", "资源测量") + " · " + link_to("diagnose.py", "分析脚本"), ""]

evidence.mkdir(parents=True, exist_ok=True)
for name in ("layout.json", "weights.json", "stacks.json", "direct-calls.txt", "gcov-all-estimates.json", "consumption-overlap.json"):
    shutil.copyfile(src / name, evidence / name)
for name in ("diagnose.py", "estimates.py", "render.py", "analysis.time", "analysis.log"):
    shutil.copyfile(local / name, evidence / name)
names = sorted(set(top) | set(S["workload_symbols"]), key=lambda name: (top.index(name) if name in top else len(top), name))
with (evidence / "functions.tsv").open("w") as out:
    print("name\tpipe_gcov_rank\tpipe_gcov_entry\tbuild\tform\tsymbol_or_outer\tVMA\tbytes\tregion\tobject\tinput", file=out)
    for name in names:
        for label, image in (("GCOV", g), ("HYB-v2", h)):
            state = image["functions"][name]
            prefix = (name, top.index(name)+1 if name in top else "-", L["rank_counts"].get(name, "-"), label)
            for body in state["out_of_line"]:
                print(*prefix, "out_of_line", body["symbol"], hex(body["address"]), body["size"], body["region"],
                      body["object"] or "-", body["input"] or "-", sep="\t", file=out)
            for hit in state["inlined_into"]:
                print(*prefix, "inline_observed", hit["outer"], hex(hit["address"]), "-", "-", "-", "-", sep="\t", file=out)
            if not any(state.values()):
                print(*prefix, "unresolved_in_scope", "-", "-", "-", "-", "-", "-", sep="\t", file=out)

(evidence / "index.json").write_text(json.dumps({
    "images": {label: {"path": value["path"], "build_id": value["build_id"], "bytes": value["bytes"]}
               for label, value in L["images"].items()},
    "measurements": ["docs/kernel/autofdo/32_k2c_gcov.md", "docs/kernel/autofdo/37_k3b_hybrid_v2_measurement.md"],
    "artifact_integrity": {label: {"archived_vmlinux_sha256": read(folder.parent / "variant-verification.json")["arm-rpi4"]["vmlinux_sha256"],
                                   "map_sha256": L["images"][label]["map_sha256"],
                                   "archive_sha_source": str((folder.parent / "variant-verification.json").relative_to(root))}
                           for label, folder in (("gcov", kernel/"k2c/gcov/artifacts/arm-rpi4"),
                                                 ("hyb_v2", kernel/"k3/hyb-v2/artifacts/arm-rpi4"))},
    "captured": {p.name: {"bytes": p.stat().st_size, "sha256": sha(p)} for p in sorted(evidence.iterdir())
                 if p.is_file() and p.name != "index.json"}
}, indent=2, sort_keys=True) + "\n")
(docs / "38_k3c_hybrid_gap_and_gcov_all.md").write_text("\n".join(rows))
print(f"Compared archived remarks for {len(common)} common functions: {diff_links}")
