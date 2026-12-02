"""Render and index the K4a report from already computed receipts."""
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import shutil
import sys

work, repo = map(Path, sys.argv[1:])
src = work / "results"
docs = repo / "docs/kernel/autofdo"
rel = "evidence/39-k4a"
ev = docs / rel
ev.mkdir(parents=True, exist_ok=True)
outputs = (
    "0001-k4a-extend-selective-gcov.patch", "K-AFDO-GCOV-LOO.prof", "K-AFDO-GCOV-LOO.prof.sha256",
    "loo-receipt.json", "old-sections.txt", "loo-sections.txt", "coverage-and-size.json",
    "source-receipt.json", "commands.log",
)
for name in outputs:
    shutil.copyfile(src / name, ev / name)
for name in ("prepare.py", "archive.py", "run.log", "run.time"):
    shutil.copyfile(work / name, ev / name)


def read(name):
    return json.loads((ev / name).read_text())


def link(name, label):
    return f"[{label}]({rel}/{name})"


def sha(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


S, C, L = (read(name) for name in ("source-receipt.json", "coverage-and-size.json", "loo-receipt.json"))
assert S["apply_check"] == "passed" and L["whole_replay_matches_sealed_bytes"]
assert L["independent_total_head_body_merge_matches"]
assert L["sha256"]["loo"] == sha(ev / "K-AFDO-GCOV-LOO.prof")
c, z = C["coverage"], C["size"]
counts = c["body_counts"]
gain = sum(c["by_target"].values())
known = counts["known_c"]
old_weight = counts["old_selection_actual_gcno"]
site_obs = sum(row["pipe_call_line"] for row in c["k2b_call_sites"].values())
k2b_gcov_mass = c["k2b_pipe_gcov_body_mass"]
text = ["# K4a 定向 GCOV 与 pipe 留一 profile 准备", "",
        "**两项离线准备已完成。** 定向补丁将 GCOV 扩到两个 C 编译单元。按归档估算，继续使用 XZ 时镜像可留在 15.88 MB 额度内。去掉 pipe 的 GCOV profile 已封存，原 pipe 前 50 热函数中 43 个仍为热、7 个进入温区。 "
        + link("index.json", "证据索引"), "",
        "## 定向加入两个对象", "",
        f"核查源为板用 K `{S['board_source']}`。补丁基于 K2b 已归档的 XZ 源码 `{S['patch_base']}`，只修改两个 Makefile，并通过该树的 `git apply --check`。"
        f"补丁 SHA-256 为 `{S['patch_sha256']}`。两个对象均已链接进 K2b vmlinux，但均不在原 {S['selected_gcov_TUs']} 个链接 GCNO 的清单中。 "
        + link("0001-k4a-extend-selective-gcov.patch", "补丁草稿") + " · " + link("source-receipt.json", "源码、配置与链接收据"), "",
        "| 目标函数 | K 中的定义和分支 | 新增对象及 Makefile规则 |",
        "| --- | --- | --- |",
        "| `rcu_all_qs` | `kernel/rcu/tree_plugin.h:972–993`，非 PREEMPT_RCU 分支，由 `kernel/rcu/tree.c:5783` 引入。归档普通版 TREE_RCU=y，PREEMPT_RCU 关闭 | `kernel/rcu/tree.o`，在 `kernel/rcu/Makefile:16` 的 tree 规则之后加入 `GCOV_PROFILE_tree.o := y` |",
        "| `set_ptes` | `arch/arm/mm/mmu.c:1810–1828`，归档普通版 MMU=y、ARM_LPAE=y | `arch/arm/mm/mmu.o`，在 `arch/arm/mm/Makefile:10` 的 mmu 对象规则旁加入 `GCOV_PROFILE_mmu.o := y` |", "",
        "两个目标定义均无 `noinstr`、`__no_profile` 或独立早期执行节的标注。Kbuild 支持对象级覆盖，归档 Clang 配置有 `CC_HAS_NO_PROFILE_FN_ATTR=y`。"
        "`tree.o` 内仍有 `rcu_irq_work_resched` 的 `noinstr` 定义（`kernel/rcu/tree.c:584`），由原属性保留排除。"
        "`mmu.o` 内还包含 `early_mm_init`、`paging_init` 等 `__init` 代码，后续需要用实际 GCNO 和首启检查确认整对象的影响。"
        "维持 K2b 六目录和 `GCOV_PROFILE_ALL=n`。uaccess 本轮排除，归档源中有 `copy_from_user.S:107–117` 的弱入口与 `uaccess_with_memcpy.c:259–280` 的 C 包装器。"
        "K3c 该镜像上的同名强符号落在后者。 [K2a A32 noinstr 探针](evidence/29-k2a/r2/fixture/arm-noinstr-proof.json) · [K3c 链接核对](38_k3c_hybrid_gap_and_gcov_all.md)", "",
        "### Pipe 的增量覆盖估计", "",
        f"K2b 的 3 个 pipe 段只为原插桩集提供计数，行总重为 {k2b_gcov_mass:,}。两个新对象均无归档 GCDA。原有直接调用点的三段行计数如下。"
        "使用 K3c 的 A32 直接调用核对关联调用者和目标。 [直接调用指令](evidence/38-k3c/direct-calls.txt) · "
        + link("coverage-and-size.json", "行计数、归属与估算"), "",
        "| 新对象 | K2b 原插桩调用点 | 3 段调用点行计数 | K1e pipe 可新增行权重 |",
        "| --- | --- | ---: | ---: |"]
for obj, caller in (("kernel/rcu/tree.o", "__cond_resched"), ("arch/arm/mm/mmu.o", "__kmap_local_pfn_prot")):
    row = c["k2b_call_sites"][caller]
    text.append(f"| `{obj}` | `{caller}`（`{row['source']}:{row['call_line']}`） | {row['pipe_call_line']:,} | {c['by_target'][obj]:,} |")
text += ["",
    f"用 K2b 行计数做一个最小范围的情景。若只为上述每个调用点计数配一行新目标正文，能得到 {site_obs:,} 行次代理量，相当于原 GCOV pipe 行总重的 {100*site_obs/k2b_gcov_mass:.3f}%。"
    "这是调用点暴露量，实际目标计数还取决于被调用函数的分支、其它调用者和实际 GCOV 行归属。",
    "",
    f"另用 K2b 对照收据中已合并的 K1e pipe 样本作独立估计。将归档 DWARF 行与 K-BASE 链接区间匹配到编译单元。{known:,} 已识别 C 行权重中，"
    f"原 327 个 GCNO 对应 {old_weight:,}（{100*old_weight/known:.2f}%），增加这两个对象可再覆盖 {gain:,}，约 **+{100*gain/known:.3f} 个百分点**，达到 **{100*(old_weight+gain)/known:.2f}%**。"
    "这是同负载周期采样的 C 行权重代理，支持新增范围较小的判断。旧的 91.44% 以五种训练负载合并为分母。"
    " [旧选择口径](30_k2b_selective_gcov.md) · " + link("coverage-and-size.json", "估计输入及 SHA"), "",
    "### 镜像预算", "",
    f"K2b 已归档的 XZ zImage 为 {z['xz_selective_actual']:,} B，当前历史额度 {z['boot_a_limit']:,} B，包含保留 512 KiB 和原子写入预留的条件。"
    f"两目标对象在 K-BASE 链接 map 的初始化分配输入为 {z['base_initialized_link_bytes']:,} B。用 K2a 七对象的实际 GCOV 增长系数估算，"
    f"新增初始化字节约 {min(z['added_initialized_bytes_scenarios']):,}–{max(z['added_initialized_bytes_scenarios']):,} B。"
    f"按高值全部加入现有压缩镜像的情景为 **{z['xz_high_proxy_no_compression_credit_for_added_bytes']:,} B**，余 {z['estimated_margin_at_high_proxy']:,} B。"
    f"普通 .text 增量高值 {z['text_delta_high_proxy']:,} B，低于归档选择性版本的 {z['selective_text_alignment_slack']:,} B 对齐余量。"
    f"额外计入 2 MiB 对齐扰动的灵敏度情景仍为 {z['xz_conservative_sensitivity_with_extra_2MiB']:,} B。"
    f" gzip 归档起点为 {z['historical_gzip_selective']:,} B，已超过额度。压缩与链接的估计需用 K4b 实际产物核对。"
    " [K2a 七对象测量](29_k2a_irq_shadow_and_gcov.md) · [K2b 镜像记录](31_k2b_kgcov_training.md) · " + link("coverage-and-size.json", "容量公式"), "",
    "## K-AFDO-GCOV-LOO", "",
    "使用 K2b 原转换器已封存的逐段未缩放计数文本。它们沿用了 GCDA/GCNO 时间戳校验、K-BASE 唯一链接名与声明源码定位、block 0 入口次数、同一行按块最大值、源文件过滤与外层根筛选。"
    "用 LLVM 22.1.8 `llvm-profdata merge --sample --extbinary` 对全部 15 段做等权对照重放，逐字节复现原封存。"
    "候选只保留 3 会话的 mmfault、tmpfs、syscall、ToS 共 12 段，并采用同一条命令。独立逐函数求和核对 total、head、行偏移与计数，验证全量等于保留加剔除。"
    "两份读回均无 FS discriminator，候选通过 `llvm-profdata show --sample` 及文本读回。阈值从 extbinary SummarySection 解码并按 K3a 的 99% / 99.999% 规则重算。 "
    + link("loo-receipt.json", "分段 SHA、合并证明和 50 函数对照") + " · " + link("commands.log", "命令"), "",
    "| Profile | 根函数 | 热阈值 | 冷阈值 | 总行权重 |",
    "| --- | ---: | ---: | ---: | ---: |"]
for label, key in (("K-AFDO-GCOV", "old"), ("K-AFDO-GCOV-LOO", "loo")):
    row = L["summary"][key]
    text.append(f"| {label} | {row['outer_functions']:,} | {row['hot']:,} | {row['cold']:,} | {row['total']:,} |")
heat = Counter(row["loo"]["entry_class"] for row in L["top50"])
assert heat == {"hot": 43, "warm": 7}
assert all(row["old"]["entry_class"] == row["old"]["line_class"] == "hot" and
           row["loo"]["entry_class"] == row["loo"]["line_class"] for row in L["top50"])
text += ["", f"候选减少 {len(L['absent_in_loo'])} 个 profile 根。按独立的 pipe-only K2b 入口计数排名，原 Top 50 的入口 `head+1` 与最大行权重两种口径均为 **43 热、7 温、0 冷、0 缺失**。降为温区的函数如下。"
         "其余 43 个的计数与分类已逐项归档。 " + link("loo-receipt.json", "逐函数原值和留一值"), "",
         "| Pipe 排名 | 函数 | 原 head+1 | LOO head+1 | LOO 最大行权重 |",
         "| ---: | --- | ---: | ---: | ---: |"]
for r in L["top50"]:
    if r["loo"]["entry_class"] == "warm":
        text.append(f"| {r['rank']} | `{r['name']}` | {r['old']['head']+1:,} | {r['loo']['head']+1:,} | {r['loo']['max_line']:,} |")
text += ["",
    f"封存 SHA-256 为 `{L['sha256']['loo']}`。 " + link("K-AFDO-GCOV-LOO.prof", "候选 profile") + " · " +
    link("K-AFDO-GCOV-LOO.prof.sha256", "SHA 文件"), "",
    "本轮只读主机归档，在低 CPU/I/O 优先级下完成。K4b 的构建与板上验证留待 M6 L2 结束后的另行通知。 "
    + link("run.time", "资源收据") + " · " + link("prepare.py", "重放脚本"), ""]
(docs / "39_k4a_prep.md").write_text("\n".join(text))
manifest = {p.name: {"sha256": sha(p), "bytes": p.stat().st_size} for p in sorted(ev.iterdir())
            if p.is_file() and p.name != "index.json"}
(ev / "index.json").write_text(json.dumps({"files": manifest}, indent=2, sort_keys=True) + "\n")
print(f"Archived {len(manifest)} files; LOO {heat}")
