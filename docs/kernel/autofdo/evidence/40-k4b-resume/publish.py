"""Publish the K4b completed or stopped report in the isolated docs worktree."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

from supervise import BUILDS, HERE, NAME, RESUME, SHA, STATE, digest, json_read

repo = Path(sys.argv[1]).resolve()
docs = repo/"docs/kernel/autofdo"
report = docs/"40_k4b_loo_build.md"
root = "evidence/40-k4b-resume" if RESUME else "evidence/40-k4b"
evidence = docs/root
now = ZoneInfo("America/Los_Angeles")
GIT = ["git","-c","gc.auto=0","-c","maintenance.auto=false"]


def git(*args, capture=False, check=True):
    return subprocess.run([*GIT,*args],cwd=repo,text=True,capture_output=capture,check=check,
                          env={**os.environ,"GIT_TERMINAL_PROMPT":"0"})


def link(name,label):
    return f"[{label}]({root}/{name})"


def get(path):
    return json_read(path) if path.is_file() else {}


def pacific(epoch):
    return datetime.fromtimestamp(epoch,now).isoformat(timespec="seconds")


def archive():
    evidence.mkdir(parents=True,exist_ok=False)
    for name in ("schedule.json","terminal.json","heartbeat.json","events.jsonl","input-lock.json",
                 "reproducibility.json","placement.json","consumption.json","audit-step.json","audit.log",
                 "supervise.py","verify.py","publish.py","probe.log","resume-receipt.json"):
        path = STATE/name
        if not path.is_file():
            path = HERE/name
        if path.is_file():
            shutil.copy2(path,evidence/name)
    for build in ("first","repeat"):
        attempt = BUILDS/build
        if not attempt.is_dir():
            continue
        target = evidence/build
        target.mkdir()
        for name in ("invocation.json","result.json","build-check.json"):
            if (attempt/name).is_file():
                shutil.copy2(attempt/name,target/name)
        if (attempt/"build.log").is_file():
            from collections import deque
            with (attempt/"build.log").open(errors="replace") as f:
                excerpts = list(deque(f,maxlen=34))
            (target/"log-tail.txt").write_text("".join(excerpts))
    manifest = {p.relative_to(evidence).as_posix():{"sha256":digest(p),"bytes":p.stat().st_size}
                for p in sorted(evidence.rglob("*")) if p.is_file()}
    (evidence/"index.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")


def render():
    state = json_read(STATE/"terminal.json")
    meta = get(HERE/"input-lock.json")
    repro = get(STATE/"reproducibility.json")
    layout = get(STATE/"placement.json")
    cons = get(STATE/"consumption.json")
    rows = ["# K4b K-AFDO-GCOV-LOO 构建与复现",
            "", f"**终态 {state['status']}。** {pacific(state['at'])}。 "
            + link("terminal.json","终态收据") + " · " + link("index.json","证据索引"), ""]
    if state["status"] != "complete":
        rows += ["停止原因 `" + state["error"].replace("\n"," ") + "`。缺失的核对项保留为待验证。", ""]
    rows += ["## 构建锁与入口",
             "", f"候选 profile SHA-256 `{SHA}`，使用 39 号报告封存的留一输入。定向 GCOV 草稿留待后续阶段。"
             "计划开工为 2026-12-03 21:00 PST，主机重步骤独占共享锁。资源上限 6 GiB、nice 19、idle I/O，"
             "开工与运行门槛为可用内存 10 GiB 及 I/O full avg60 20%。本阶段只使用主机。 "
             + link("schedule.json","调度锁") + " · " + link("events.jsonl","心跳与门禁"), "",
             "历史 GBS 的 depanneur 调用 sudo。此次由 bwrap 用户命名空间以 abuild UID 1000 运行原冻结 RPM 配方，"
             "挂载历史 buildroot 为只读。两次使用隔离的源码安装目录和 RPMS 输出。启动探针验证了 130 个 RPM header、ARM32 和 LLVM 22.1.8。 "
             + link("probe.log","无 sudo 探针"), ""]
    if meta:
        rows += [f"板用 K 为 `{meta['board_source']}`，冻结构建 tip `{meta['tip']}`。旧 tar、spec、manifest 与宏的 SHA-256 已在收据登记。"
                 "历史 GBS 归档中的 rpmbuild 命令以一次 profile 宏替换复制。每轮开始前验证两份 RPM 展开文本仅 profile 名字不同。 "
                 + link("input-lock.json","冻结输入与原始 argv"), ""]
    rows += ["## a–d 核对", ""]
    event_sources = {HERE/"events.jsonl", STATE/"events.jsonl"}
    events = [json.loads(line) for path in event_sources if path.is_file() for line in path.read_text().splitlines()]
    for name in ("first","repeat"):
        run = BUILDS/name
        status = get(run/"result.json")
        check = get(run/"build-check.json")
        if not status and not check:
            continue
        if status:
            msg = f"{name} rpmbuild 退出 {status['exit']}，墙钟 {status['wall_s']:.1f} s，单元内存峰值 {status['resources']['memory_peak']/1024**3:.2f} GiB。"
            pauses = [row for row in events if row["phase"] == name and row["status"] == "runtime_resumed"]
            if pauses:
                waited = sum(row["pause_s"] for row in pauses)
                msg += f"其中 {len(pauses)} 次运行暂停共 {waited:.1f} s，扣除这些等待后为 {status['wall_s'] - waited:.1f} s。"
            if status.get("profile_sha_printed"):
                msg += "日志中 profile SHA-256 与封存值一致。"
            rows += [msg+" "+link(f"{name}/result.json","执行收据"),""]
        if check:
            rows += ["| 变体 | 编译 argv 数量旧 / 新 | 编译差异 | 最终链接差异 | 模块链接差异 | 配置 / CRC / vermagic |",
                     "| --- | ---: | ---: | ---: | ---: | --- |"]
            for variant,c in check["variants"].items():
                diffs = lambda x: len(x["changed"])+len(x["missing"])+len(x["extra"])
                rows.append(f"| {variant} | {c['compile']['old']:,} / {c['compile']['new']:,} | {diffs(c['compile'])} | {diffs(c['link'])} | {diffs(c['module_link'])} | {c['config_equal']} / {c['modversions_equal']} / {c['module_vermagic_equal']} |")
            rows += ["",f"普通版 gzip zImage {check['zImage_bytes']:,} B，额度 {check['zImage_limit']:,} B。"
                     f"编译日志识别到 profile 警告旧版 {check['warnings']['original']['profile_count']} 条，本轮 {check['warnings']['candidate']['profile_count']} 条。"
                     f"过期或不匹配分别为 {check['warnings']['original']['stale_or_mismatch_count']} / {check['warnings']['candidate']['stale_or_mismatch_count']} 条。 "
                     + link(f"{name}/build-check.json","全部编译与 ABI 比较"),""]
    if layout:
        rows += ["沿用 39 号报告锁定的 pipe 排名，两版用相同的 ELF/DWARF 查找规则。逐项记录带文件和声明行匹配的已发射 ELF 函数，替换后无匹配者记为未见独立正文。热和冷区由链接器边界符号确定。 "
                 + link("placement.json","全部 50 函数和 ELF 节"),"",
                 "| Pipe 降为温区的函数 | GCOV 放置 | LOO 放置 |",
                 "| --- | --- | --- |"]
        def describe(items):
            return ", ".join(f"{r.get('placement',r.get('region'))} {r['address']:08x}" if isinstance(r["address"],int)
                             else f"{r.get('placement',r.get('region'))} {r['address']}"
                             for r in items) or "未见独立正文"
        for row in layout["top50"]:
            if row["profile_loo_class"] == "warm":
                rows.append(f"| `{row['name']}` | {describe(row['old'])} | {describe(row['loo'])} |")
        rows += ["","| ELF 节 | GCOV B | LOO B | 变化 B |","| --- | ---: | ---: | ---: |"]
        for key in (".text",".init.text",".rodata",".data",".bss",".BTF",".ARM.unwind_idx",".debug_info"):
            if key in layout["sections"]:
                value = layout["sections"][key]
                rows.append(f"| {key} | {value['gcov']:,} | {value['loo']:,} | {value['loo']-value['gcov']:+,} |")
        rows.append("")
    if cons:
        gcov,loo = (len(cons["applied"][k]) for k in ("gcov","loo"))
        preserved = sum(x["kept_in_loo"] for x in cons["gcov_only"])
        rows += [f"诊断使用冻结 Clang 与已核验的原编译 argv，对 {cons['replayed_objects']} 个声明对象分别重放两套 profile。"
                 f"按每个根函数的声明编译单元正值 AppliedSamples 去重，GCOV {gcov}、LOO {loo}。"
                 f"GCOV 独有 {len(cons['gcov_only'])}、LOO 独有 {len(cons['loo_only'])}。GCOV 独有中 {preserved} 个仍有 LOO 根记录，说明差异包含消费变化。"
                 f"声明单元未能对齐 {len(cons['unresolved_objects'])} 个函数，均另列原因。诊断警告中 GCOV / LOO 的过期或不匹配分别为 "
                 f"{cons['warnings']['gcov']['stale_or_mismatch_count']} / {cons['warnings']['loo']['stale_or_mismatch_count']} 条。 "
                 + link("consumption.json","双向差异与 pipe 前 50 的逐项记录"),""]
    else:
        rows += ["全函数消费诊断没有通过终态核验。已产生的编译日志告警保留在上方或执行收据中。",""]
    rows += ["## e 可复现性", ""]
    if repro:
        for variant, info in repro["variants"].items():
            for name,v in info["files"].items():
                rows += [f"{variant} `{name}` 的 cmp 为 {'逐字节一致' if v['cmp'] else '不同'}。"
                         f"首轮 SHA-256 `{v['sha256'][0]}`，重复轮 `{v['sha256'][1]}`。"]
            if "vmlinux_differences" in info:
                rows += [f"{variant} 变化的 ELF 节为 " + "、".join(f"`{sec}`" for sec in sorted(info["vmlinux_differences"]))
                         + "。节 SHA、尺寸和编译身份辅助核验见收据。"]
        rows += ["",link("reproducibility.json","路径、大小、SHA 与差异收据"),""]
    else:
        rows += ["尚未取得两次验收镜像的逐字节比较收据。",""]
    rows += ["K4c 是独立的板上登记草稿，实际窗口由 PM 另行通知。 [K4c 草稿](41_k4c_registration_draft.md)",""]
    return "\n".join(rows)


def main():
    if git("status","--porcelain",capture=True).stdout.strip():
        raise RuntimeError("docs worktree has pending changes")
    archive()
    rendered = render()
    if RESUME:
        current = get(STATE/"terminal.json")["status"]
        title, rest = report.read_text().split("\n",1)
        update = "\n**续跑终态 " + current + "。** 首轮产物沿用。下方保留首次停点与续跑核验。 " + link("resume-receipt.json","续跑收据") + "\n"
        rendered = title + "\n" + update + rest + "\n## 首轮验收脚本修正后的续跑\n" + rendered.split("\n",1)[1]
    report.write_text(rendered)
    paths = [str(p.relative_to(repo)) for p in (report,evidence)]
    git("add","--",*paths)
    git("diff","--cached","--check","--",*paths)
    git("commit","-m","docs(kernel): record K4b holdout kernel build and reproducibility")
    for attempt in range(3):
        git("fetch","origin","main")
        git("rebase","origin/main")
        if git("push","origin","HEAD:main",check=False).returncode==0:
            break
        if attempt==2:
            raise RuntimeError("GitHub main push did not complete")
    git("fetch","origin","main")
    git("merge-base","--is-ancestor","HEAD","origin/main")
    for p in [report,*(p for p in evidence.rglob("*") if p.is_file())]:
        remote = subprocess.check_output([*GIT,"show",f"origin/main:{p.relative_to(repo)}"],cwd=repo)
        assert hashlib.sha256(remote).hexdigest()==digest(p)
    commit = git("rev-parse","HEAD",capture=True).stdout.strip()
    (STATE/"published.txt").write_text(commit+"\n")
    print("GitHub main verified",commit)


if __name__=="__main__":
    main()
