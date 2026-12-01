"""Archive the completed K3b stage and its reproducibility receipts."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import statistics
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
REPO = Path(sys.argv[1]).resolve(strict=True)
CURRENT = ROOT / "hyb-v2"
BOARD = CURRENT / "board"
DOCS = REPO / "docs/kernel/autofdo"
REPORT = DOCS / "37_k3b_hybrid_v2_measurement.md"
EVIDENCE = DOCS / "evidence/37-k3b"
LINK = "evidence/37-k3b"
WORKLOADS = ("pipe", "mmfault", "tmpfs", "syscall", "forkexec", "tos")
VERDICTS = {"faster": "更快", "slower": "更慢", "equivalent": "等价", "inconclusive": "不确定"}
EVENTS = ("cycles:k", "instructions:k", "r01", "r02", "r10")


def read(path):
    return json.loads(path.read_text())


def identity(path):
    with path.open("rb") as stream:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream, "sha256").hexdigest())


def copy(source, destination):
    if source.is_file():
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)


def git(*args, **kwargs):
    return subprocess.run(["git", *args], cwd=REPO, check=True, text=True, **kwargs)


def pct(value):
    return f"{100 * value:+.3f}%" if value is not None else "—"


def interval(bounds):
    return " 至 ".join(pct(x) for x in bounds)


def pack():
    receipts = (
        "logs/result.json", "logs/command.json", "logs/frozen.json", "logs/admission.jsonl", "logs/resources.jsonl",
        "logs/proof-result.json", "logs/proof-resources.jsonl", "logs/retention-host.jsonl", "artifacts/dependencies.json",
        "artifacts/variant-verification.json", "artifacts/accepted-k3b.json", "artifacts/build-retention.json",
        "artifacts/arm-rpi4/consumption/results.json", "artifacts/arm-rpi4/consumption/source-match.json",
        "artifacts/arm-rpi4/layout.json", "board/preregistration.json", "board/preregistration.sha256",
        "board/board-owner.jsonl", "board/start-cold/passed.json", "board/start-cold/samples.jsonl",
        "board/expected-before-deploy.sha256", "board/deploy/receipts/after.sha256", "board/deploy/receipts/df.txt",
        "board/final-owner/plat.json", "board/stop-plat-verify/plat.json", "board/emergency-final-plat/plat.json",
        "board/final-shared/sdb-listener.stdout", "board/finish-verify/receipts/after.sha256", "board/finish-verify/receipts/df.txt",
        "board/finish-verify/receipts/tryboot.txt", "board/terminal.json", "board/formal-analysis.json",
        "board/mechanism-analysis.json", "board/afdo-first.json", "board/afdo-first/fdt-comparison.json",
        "board/afdo-first/reboot-result.json", "board/afdo-first/direct-summary.json", "board/afdo-first/smoke/result.json",
    )
    for item in receipts:
        copy(CURRENT / item, EVIDENCE / item)
    for name in ("connection-diagnostic", "target-connect", "stop-plat-verify"):
        for file in (BOARD / name).glob("*"):
            copy(file, EVIDENCE / file.relative_to(CURRENT))
    for name in ("arm-rpi4", "arm-rpi4-rt"):
        for item in ("compile-check.json", "link-argv.json", "module-vermagic.json", "vmlinux-a-order.txt"):
            file = Path("artifacts") / name / item
            copy(CURRENT / file, EVIDENCE / file)
    for pattern in ("argv.json", "applied.json", "clang.log"):
        for file in (CURRENT / "artifacts/arm-rpi4/consumption").glob(f"object-*/{pattern}"):
            copy(file, EVIDENCE / file.relative_to(CURRENT))
    for phase in ("formal", "mechanism"):
        for filename in ("block.json", "attempt.json", "before-tryboot-host.json", "measurement-result.json",
                         "counter-result.json", "reboot-result.json", "direct-summary.json", "fdt-comparison.json",
                         "plat.json", "summary.json", "wait.jsonl", "activity.jsonl", "failure.json"):
            for file in (BOARD / phase).rglob(filename):
                copy(file, EVIDENCE / file.relative_to(CURRENT))
    for item in ("build.py", "prove.py", "prepare-board.py", "measurement_lock.py", "pipeline.py", "board_owner.py",
                 "retention_accept.py", "publish_k3b.py"):
        copy(ROOT / item, EVIDENCE / "scripts" / item)
    for item in ("run_formal.py", "boot-afdo.sh"):
        copy(BOARD / item, EVIDENCE / "scripts" / item)
    copy(ROOT / "pipeline-state.json", EVIDENCE / "pipeline-state.json")
    host = {}
    for file in [CURRENT / "logs/build.log", CURRENT / "artifacts/arm-rpi4/link.map",
                 *(CURRENT / "artifacts/arm-rpi4/consumption").glob("object-*/remarks.yaml")]:
        if file.is_file():
            host[file.relative_to(CURRENT).as_posix()] = identity(file)
    for phase in ("formal", "mechanism"):
        for directory in (BOARD / phase).rglob("board"):
            if directory.is_dir():
                host[directory.relative_to(CURRENT).as_posix()] = {
                    file.relative_to(directory).as_posix(): identity(file)
                    for file in sorted(directory.rglob("*")) if file.is_file()
                }
    index = dict(host_root=str(CURRENT.relative_to(ROOT.parents[2])), host_only=host,
                 archived={file.relative_to(EVIDENCE).as_posix(): identity(file)
                           for file in sorted(EVIDENCE.rglob("*")) if file.is_file() and file.name != "index.json"})
    (EVIDENCE / "index.json").write_text(json.dumps(index, indent=2, sort_keys=True) + "\n")


def data_sources():
    older = [("K-AFDO", ROOT.parent / "k1f-3"),
             *((f"K-AFDO-{name.upper()}", ROOT.parent / "k2c" / name / "board")
               for name in ("gcov", "r1", "hyb"))]
    return older + [("HYB-v2", BOARD)]


def results_lines():
    sources = data_sources()
    formals = [read(path / "formal-analysis.json") for _, path in sources]
    layout = read(ROOT.parent / "k1f-3/layout-analysis.json")["benchmarks"]
    fresh = formals[-1]["benchmarks"]
    labels = [label for label, _ in sources]
    plan = read(BOARD / "preregistration.json")
    assert plan["n"] == 10 and plan["seed"] == 20261130 and plan["primary"] == "pipe" and plan["epsilon"] == .01
    assert plan["hypothesis"] == "H1: HYB-v2 is faster on pipe under epsilon=0.01"
    locked = (BOARD / "preregistration.sha256").read_text().split()[0]
    assert locked == identity(BOARD / "preregistration.json")["sha256"]
    point = fresh["pipe"]["primary"]
    h1 = "支持 H1" if point["verdict"] == "faster" else "H1 未获支持"
    result = ["## 正式比较", "",
              f"**{h1}。** pipe 为预登记主指标，耗时变化 {pct(point['estimate'])}，bootstrap 95% CI {interval(point['bootstrap_CI95'])}，按 ε=1% 判为{VERDICTS[point['verdict']]}。",
              "", f"AB/BA 种子 {plan['seed']}，预登记 SHA-256 为 `{locked}`。10 个跨启配对，比较配对 log 比，20,000 次 block bootstrap，经 expm1 还原。负值表示耗时下降。各变体分别相对 K-BASE 配对，布局对照是单一随机布局的量级参照。 [预登记]({LINK}/board/preregistration.json)", "",
              "| 基准 | " + " | ".join(labels) + " | 布局对照 |", "| --- |" + " ---: |" * (len(labels) + 1)]
    for key in WORKLOADS:
        columns = [pct(f["benchmarks"][key]["primary"]["estimate"]) for f in formals]
        result.append("| " + " | ".join([key, *columns, pct(layout[key]["primary"]["estimate"])]) + " |")
    result += ["", "| HYB-v2 基准 | bootstrap 95% CI | t 95% CI | 判定 | 标记轮 BASE / 候选 |",
               "| --- | --- | --- | --- | ---: |"]
    for key in WORKLOADS:
        row = fresh[key]
        point = row["primary"]
        flags = f"{row['control_flagged_rounds']} / {row['candidate_flagged_rounds']}"
        result.append(f"| {key} | {interval(point['bootstrap_CI95'])} | {interval(point['t_CI95'])} | {VERDICTS[point['verdict']]} | {flags} |")
    result += ["", "forkexec 的 A/A 偏差为 +0.462%，bootstrap 95% CI +0.158% 至 +0.807%。其余基准逐项报告，主判定仅使用 pipe。", "",
               "| 内存读数 | K-BASE 中位 KiB | HYB-v2 中位 KiB | 配对差中位 KiB | 最小至最大 KiB |",
               "| --- | ---: | ---: | ---: | --- |"]
    for key, row in formals[-1]["memory"].items():
        result.append(f"| {key} | {row['control_median']:.1f} | {row['candidate_median']:.1f} | {row['median_paired_delta']:+.1f} | {row['min_delta']:+g} 至 {row['max_delta']:+g} |")
    result += ["", "## 机制计数", "", "计数固定 CPU3，均为配对几何变化，独立于正式判定。原 K-AFDO 为 5 个计数配对，其余各 3 个。", ""]
    counters = [read(path / "mechanism-analysis.json") for _, path in sources]
    for load in ("pipe", "mmfault"):
        result += [f"### {load}", "", "| 变体 | cycles:k | instructions:k | r01 | r02 | r10 |",
                   "| --- | ---: | ---: | ---: | ---: | ---: |"]
        for label, counter in zip(labels, counters, strict=True):
            row = counter["events"][load]
            result.append("| " + " | ".join([label, *(pct(row[event]["relative_geomean"]) for event in EVENTS)]) + " |")
        result.append("")
    return result


def condition_lines():
    blocks = [read(file) for phase in ("formal", "mechanism") for file in (BOARD / phase).rglob("block.json")]
    legs = [leg for block in blocks for leg in block["paired"]]
    assert len(legs) == 26
    starts, maxima, waits, freqs = [], [], [], []
    total_restarts = 0
    for leg in legs:
        total_restarts += read(BOARD / leg["path"] / "reboot-result.json")["server_restarts"]
        if "benchmarks" in leg:
            rounds = [r for bench in leg["benchmarks"].values() for r in bench["rounds"]]
            thermal = [r["thermal"] for r in rounds]
            freqs.extend(r[k] for r in rounds for k in ("min_frequency_khz", "max_frequency_khz"))
        else:
            thermal = list(leg["counters"].values())
        starts.extend(r["start_mC"] / 1000 for r in thermal)
        maxima.extend(r["window_max_C"] for r in thermal if r["window_max_C"] is not None)
        waits.extend(r["gate_wait_s"] for r in thermal)
    attempts = [read(p) for p in BOARD.rglob("attempt.json")]
    failures = Counter(row["reason"] for row in attempts if row["status"] == "technical_failure")
    fmt = lambda values: "、".join(f"{v:.2f}" for v in (min(values), statistics.median(values), max(values)))
    first = read(BOARD / "afdo-first/reboot-result.json")["first_command"]
    start = read(BOARD / "start-cold/passed.json")["median"] / 1000
    return ["## 首启和运行条件", "",
            f"PLAT 开工 5 分钟温度中位为 {start:.3f}°C。首启 {first:.2f} 秒恢复首条 SDB 命令，身份、cmdline、规范化 FDT、10 个共享模块、HDMI、日志、D-Bus、PMU 与三项冒烟验收通过。 [首启收据]({LINK}/board/afdo-first.json)", "",
            f"有效启动 26 次，最小／中位／最大安静等待 {fmt([leg['quiet']['seconds'] for leg in legs])} 秒。PLAT 发令温度 {fmt([leg['plat_preboot']['mC']/1000 for leg in legs])}°C，窗口起跑温度 {fmt(starts)}°C，窗口最高 {fmt(maxima)}°C，冷却等待 {fmt(waits)} 秒。计时频率 {fmt(freqs)} kHz。rsts 分布 {dict(Counter(leg['rsts'] for leg in legs))}，共享 SDB 服务重启 {total_restarts} 次。",
            "", f"技术失败和重试 {dict(failures)}。构建持独占 host 锁，计时与部署持共享锁，RPi4 独占锁从部署前保持到 PLAT 回验。 [板锁收据]({LINK}/board/board-owner.jsonl)", ""]


def validate_originals():
    excluded = {"./zImage-kgcov", "./zImage-kbase", "./tryboot.txt", "./cmdline-afdo.txt", "./initramfs-afdo.gz"}
    original = ROOT.parent / "k2c/gcov/board/expected-before-deploy.sha256"
    final = BOARD / "finish-verify/receipts/after.sha256"
    def files(path):
        return {name: digest for digest, name in (line.split("  ", 1) for line in path.read_text().splitlines())}
    reference = {name: digest for name, digest in files(original).items() if name not in excluded}
    observed = files(final)
    assert len(reference) == 413 and len(observed) == 418
    assert all(observed.get(name) == sha for name, sha in reference.items())
    assert "kernel=zImage-kbase" in (BOARD / "finish-verify/receipts/tryboot.txt").read_text().splitlines()
    final_state = read(BOARD / "final-owner/plat.json")
    assert final_state["uid"] == 5001 and final_state["build_id"] == "395733b9c917cb98309b39cc3ec379c03ac36b3f"
    return final_state, int((BOARD / "finish-verify/receipts/df.txt").read_text().splitlines()[-1].split()[3])


def render(state):
    result = ["# K3b HYB-v2 配对测量", "", f"[证据索引]({LINK}/index.json) · [K3a 封存与诊断](36_k3a_hybrid_v2_and_pipe_gap.md)", ""]
    if state["stage"] == "STOP":
        result += [f"**停止于 {state.get('phase', '未知')} 门禁。** 状态收据记录原因和已执行步骤。 [停点收据]({LINK}/pipeline-state.json)", ""]
    build_receipt = CURRENT / "logs/result.json"
    if build_receipt.is_file():
        build = read(build_receipt)
        result += ["## 构建", "", f"K-BASE 源码加 0008，tip `{build['source_tip']}`。profile SHA-256 为 `{build['profile_sha256']}`。使用 armv7l GBS、冻结的 130 个 RPM、固定 KBUILD 身份、-kbase 和 -j2；6 GiB 上限、5 GiB high、200% CPU 配额、零 swap、nice 19 和 idle I/O。 [构建收据]({LINK}/logs/result.json)", ""]
        if build.get("started"):
            result += [f"GBS 退出码 {build['gbs_exit']}，墙钟 {build['wall_s']:.1f} 秒，峰值内存 {build['final']['memory_peak']/1024**3:.2f} GiB。", ""]
    verification = CURRENT / "artifacts/variant-verification.json"
    if verification.is_file():
        proof = read(verification)["arm-rpi4"]
        opt = proof["consumption"]
        layout = proof["layout"]
        result += [f"普通版 build-id `{proof['build_id']}`，镜像 SHA-256 为 `{proof['zImage_sha256']}`。两种配置的编译 argv 只增加 profile 参数，版本串、模块 CRC、vermagic 与 K-BASE 一致。已清理的 S2 编译参考以 K1e 的逐对象日志与 K1a 归档的主机 .cmd 重建，沿用 S2 的完整对象集合核验。普通版核对 {proof['module_crc_count']:,} 条 Module.symvers 和 {proof['module_count']} 个模块。 [ABI 与编译核验]({LINK}/artifacts/variant-verification.json)", "",
                   f"前 {opt['selected']} 个热 C 函数中 {opt['positive']} 个有正值 AppliedSamples，{opt['text_changes']}/{opt['objects']} 个对应对象 .text 哈希变化。热区 {layout['candidate']['hot_bytes']:,} B，冷区 {layout['candidate']['cold_bytes']:,} B，{layout['profile_objects']} 个对象带 call-graph profile，共同文本输入节 {layout['common_text_inputs']:,} 项中有 {layout['changed_positions']:,} 项位置改变。 [消费]({LINK}/artifacts/arm-rpi4/consumption/results.json) · [布局]({LINK}/artifacts/arm-rpi4/layout.json)", "",
                   "| 变体 | .text B | .rodata B | .data B | .bss B | 对齐余量 B | 2 MiB 档位 | zImage B |",
                   "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for label, key in (("K-BASE", "base"), ("HYB-v2", "candidate")):
            value = layout[key]
            columns = (".text", ".rodata", ".data", ".bss", "text_slack", "tier_2MiB", "zImage_bytes")
            result.append("| " + " | ".join([label, *(f"{value[key]:,}" for key in columns)]) + " |")
        result.append("")
    if state["stage"] == "STOP" and (BOARD / "connection-diagnostic/tcp.json").is_file():
        plan = read(BOARD / "preregistration.json")
        assert plan["hypothesis"] == "H1: HYB-v2 is faster on pipe under epsilon=0.01"
        locked = (BOARD / "preregistration.sha256").read_text().split()[0]
        assert locked == identity(BOARD / "preregistration.json")["sha256"]
        tcp = read(BOARD / "connection-diagnostic/tcp.json")
        ping = read(BOARD / "connection-diagnostic/ping.json")
        assert tcp["exit"] and ping["exit"] and not (BOARD / "deploy").exists()
        result += ["## 板上停点", "",
                   f"部署前已锁定随机种子 {plan['seed']}、N=10 正式配对和 3 个机制计数配对，H1 为 pipe 在 ε=1% 下判为更快。预登记 SHA-256 为 `{locked}`。 [预登记]({LINK}/board/preregistration.json)", "",
                   f"RPi4 板锁取得后，设备专用 sdb connect 返回 0 但正文报连接失败。随后第一条只读 PLAT 温度探测报 target not found。主机已有到目标的路由，3 个 ICMP 探测均无回复，TCP 26101 超时，主机共享 SDB 服务仍在监听。可确认的是目标端点从主机不可达，板端电源、联网状态和 sdbd 状态需要现场证据。 [SDB 连接]({LINK}/board/target-connect/connect.stdout) · [TCP]({LINK}/board/connection-diagnostic/tcp.json) · [ICMP]({LINK}/board/connection-diagnostic/ping.json)", "",
                   f"本阶段停在启动前的只读检查，部署、root on、tryboot、正式配对和机制计数均未开始。因此没有本轮板端终态身份或 H1 判定。确认本轮无板上写入和重启后释放本任务的板锁。BUILD 树已保留，自动收尾等板上验收通过后执行。 [板锁收据]({LINK}/board/board-owner.jsonl)", ""]
    if state["stage"] == "ready_to_publish":
        result += results_lines() + condition_lines()
        final, free = validate_originals()
        result += [f"终态为 PLAT，build-id `{final['build_id']}`，UID 5001，tryboot 指向 zImage-kbase。原有 413 个 boot_a 文件 SHA 一致，空闲 {free:,} B。 [终态身份]({LINK}/board/final-owner/plat.json) · [清单]({LINK}/board/finish-verify/receipts/after.sha256)", ""]
        retain = CURRENT / "artifacts/build-retention.json"
        result += ["## BUILD 自动收尾", ""]
        if retain.is_file():
            data = read(retain)
            if data["status"] == "deleted":
                assert not state["build_tree_exists"] and state["deleted_bytes"] == data["deleted_bytes"]
                result += [f"内核入口提取和 SHA 核验 {len(data['files']):,} 项，已删除该阶段的 BUILD 树，释放 {data['deleted_bytes']:,} B。保留物逐项 SHA、调试 ELF 身份与薄归档路径已写入收据。 [提取与删除清单]({LINK}/artifacts/build-retention.json) · [验收绑定]({LINK}/artifacts/accepted-k3b.json)", ""]
            else:
                result += [f"自动收尾告警，删除 {data['deleted_bytes']:,} B，BUILD 路径状态为 {'保留' if state['build_tree_exists'] else '不存在'}。K3b 测量验收通过。告警明细见收据。 [收尾收据]({LINK}/artifacts/build-retention.json)", ""]
        else:
            result += [f"自动收尾入口未生成结果收据，BUILD 保留，K3b 测量验收通过。 [收尾单元收据]({LINK}/logs/retention-host.jsonl)", ""]
    return "\n".join(result)


def main():
    state = read(ROOT / "pipeline-state.json")
    assert state["stage"] in ("STOP", "ready_to_publish")
    assert not git("status", "--porcelain", capture_output=True).stdout
    pack()
    REPORT.write_text(render(state))
    scope = [str(path.relative_to(REPO)) for path in (REPORT, EVIDENCE)]
    git("add", "-f", "--", *scope)
    staged = git("diff", "--cached", "--name-only", capture_output=True).stdout.splitlines()
    assert staged and all(row == scope[0] or row.startswith(scope[1] + "/") for row in staged)
    git("-c", "core.whitespace=cr-at-eol", "diff", "--cached", "--check", "--", *scope)
    git("commit", "-m", "docs(kernel): record K3b HYB-v2 paired measurement and retention")
    for attempt in range(3):
        git("fetch", "origin", "main")
        git("rebase", "origin/main")
        try:
            git("push", "origin", "HEAD:main")
            break
        except subprocess.CalledProcessError:
            if attempt == 2:
                raise
    git("fetch", "origin", "main")
    commit = git("rev-parse", "HEAD", capture_output=True).stdout.strip()
    git("merge-base", "--is-ancestor", commit, "origin/main")
    for path in (REPORT, EVIDENCE / "index.json"):
        blob = subprocess.check_output(["git", "show", f"origin/main:{path.relative_to(REPO)}"], cwd=REPO)
        assert hashlib.sha256(blob).hexdigest() == identity(path)["sha256"]
    (ROOT / "k3b-published.txt").write_text(commit + "\n")
    print("GitHub main verified", commit)


if __name__ == "__main__":
    main()
