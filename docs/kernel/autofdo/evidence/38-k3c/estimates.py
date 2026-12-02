"""Estimate GCOV-all costs using only archived selective measurements."""
from datetime import datetime
import json
from pathlib import Path
import re
from statistics import median
import sys

root, result, docs = map(Path, sys.argv[1:])
layout = json.loads((result / "layout.json").read_text())
static = layout["coverage"]["static"]
dynamic = layout["coverage"]["dynamic"]
base, sel = (layout["images"][name] for name in ("base", "selective"))
k1 = root / "temp/kernel-afdo-k1"
k2 = root / "temp/kernel-afdo-k0/k2b-continue"
per_run = re.compile(r"Total time:\s*(\d+\.\d+)\s*\[sec\]")
counts = re.compile(r"Executed (\d+) pipe operations")
baseline, instrumented, tar, export = [], [], [], []
for index in range(1, 4):
    source = k1 / "k1e" / f"session-{index:02d}/pipe/workload.log"
    trial = k2 / f"session-{index:02d}{'-resume' if index == 1 else ''}" / "training/pipe"
    for path, bucket in ((source, baseline), (trial / "board/workload.log", instrumented)):
        text = path.read_text()
        assert set(counts.findall(text)) == {"250000"}
        bucket.append([float(x) for x in per_run.findall(text)])
    tar.append((trial / "gcda.tar").stat().st_size)
    def instant(name):
        return datetime.fromisoformat((trial / "board" / name).read_text().strip())
    export.append((instant("archive-finished") - instant("export-start")).total_seconds())
summary = lambda rows: median(t for times in rows for t in times)
selected_ratio = summary(instrumented) / summary(baseline)

# Two linear exposure proxies. Linker alignment, workload and compression are independent.
r_code = static["eligible_c_text_bytes"] / static["selected_c_text_bytes"]
r_tu = static["eligible_c_TUs"] / static["selective_gcno_TUs_with_c_text"]
records = docs / "docs/kernel/autofdo"
size_log = (records / "evidence/31-k2b/restart/zimage-build-sizes.log").read_text()
sizes = {name: (int(seconds), int(length)) for seconds, name, length in
         re.findall(r"\[\s*(\d+)s\] KGCOV_(\w+)_BYTES=(\d+)", size_log)}
base_gzip = (k1 / "kbase/artifacts/arm-rpi4/arch/arm/boot/zImage").stat().st_size
assert base_gzip == 14965104 and sizes == {"GZIP": (1287, 17378248), "XZ": (1315, 11408536)}
added_gzip = sizes["GZIP"][1] - base_gzip
span = {name: layout["images"][name]["linker_span"]["_end"] - layout["images"][name]["linker_span"]["_text"]
        for name in ("base", "selective")}
added_span = span["selective"] - span["base"]
xz_ratio = sizes["XZ"][1] / sizes["GZIP"][1]
projected_gzip = [round(base_gzip + added_gzip * factor) for factor in (r_code, r_tu)]
projected_xz = [round(size * xz_ratio) for size in projected_gzip]
full_text = [round(base["sections"][".text"] + (sel["sections"][".text"] - base["sections"][".text"]) * factor)
             for factor in (r_code, r_tu)]
base_wall = float(re.search(r"墙钟 \*\*([0-9,.]+) 秒", (records / "07_k1c_kbase_build.md").read_text())[1].replace(",", ""))
extra_share = static["additional_c_text_bytes"] / static["c_text_total"]
build_scenarios = [base_wall * compile_fraction * extra_share * overhead
                   for compile_fraction, overhead in ((0.5, 0.1), (0.8, 0.4))]
cluster = 2048
previous = json.loads((root / "temp/kernel-afdo-k0/k3/hyb-v2/artifacts/arm-rpi4/layout.json").read_text())
freed = (previous["candidate"]["zImage_bytes"] + cluster - 1) // cluster * cluster
free = int((root / "temp/kernel-afdo-k0/k3/hyb-v2/board/finish-verify/receipts/df.txt").read_text().splitlines()[-1].split()[3])
payload = {
    "basis": {"link_scope": "arm-rpi4 built-in vmlinux C input code sections",
              "elapsed_time_models_not_validated": True, "image_proxies_not_validated": True,
              "build_compile_fractions_assumed": [0.5, 0.8], "extra_c_compile_overhead_assumed": [0.1, 0.4],
              "sampling_c_share_basis": "K1e merged 5-workload C line weight, not pipe runtime",
              "base_zimage_gzip_bytes": base_gzip, "selective_zimage": sizes, "base_gbs_wall_s": base_wall,
              "selective_rpmbuild_interrupted_wall_s": 4941.54, "observed_allocated_image_span_bytes": span},
    "coverage": {"selective_c_text_share": static["selected_c_text_bytes"] / static["c_text_total"],
                 "eligible_c_text_share": static["eligible_c_text_bytes"] / static["c_text_total"],
                 "selective_c_line_weight_share": dynamic["selected"] / dynamic["known_c"],
                 "additional_c_line_weight_ceiling": dynamic["remainder"] / dynamic["known_c"],
                 "r_code": r_code, "r_tu": r_tu},
    "observed_pipe": {"kbase_completed_repetitions_s": baseline, "selective_completed_repetitions_s": instrumented,
                      "kbase_median_s": summary(baseline), "selective_median_s": summary(instrumented),
                      "selective_kbase_ratio": selected_ratio, "gcda_count_per_segment": 327,
                      "gcda_tar_bytes": tar, "selective_export_to_archive_s": export},
    "scenario": {"projected_gzip_bytes": projected_gzip, "projected_xz_bytes": projected_xz,
                 "projected_text_bytes": full_text,
                 "projected_extra_linked_address_span_bytes": [round(added_span * r) for r in (r_code, r_tu)],
                 "additional_build_wall_seconds_scenario": build_scenarios,
                 "full_pipe_ratio_assuming_same_overhead_per_C_sample_weight": 1 + (selected_ratio - 1) * dynamic["known_c"] / dynamic["selected"],
                 "full_gcda_tar_bytes_if_same_bytes_per_TU": round(median(tar) * r_tu),
                 "full_export_s_if_same_rate_per_TU": [round(t * r_tu) for t in (min(export), max(export))],
                 "archived_boot_a_free_bytes": free, "boot_a_payload_limit_after_replacing_HYB_v2": free + freed - 512 * 1024 - cluster}}
(result / "gcov-all-estimates.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
print(json.dumps({k: v for k,v in payload.items() if k != "basis"}, sort_keys=True))
