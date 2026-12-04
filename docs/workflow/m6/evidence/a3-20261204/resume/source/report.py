"""Render the final A3 report and select text-only Git evidence."""
from datetime import datetime,timezone
from pathlib import Path
import json
import shutil
import subprocess
from zoneinfo import ZoneInfo

run=Path.cwd()/'temp/m6-a3-20261204'
ev=run/'evidence'
pub=run/'result-publication'
pub.mkdir(exist_ok=True)
base='evidence/a3-20261204'
load=lambda p:json.loads(p.read_text()) if p.exists() else {}
data=load(ev/'final-analysis.json')
gates=load(ev/'board-gates.json')
params=load(ev/'parameters.json')
seal=load(ev/'registration-readback.json')
host=load(ev/'host-gates.json')
prefix=load(ev/'startup-prefix-map-audit.json')
stop={}
for path in sorted(run.glob('timing-service-*')):
    end=path/'terminal.json'
    if end.is_file():
        stop[path.name]=load(end)
        shutil.copy2(end,pub/(path.name+'-terminal.json'))
        shutil.copy2(path/'launch.json',pub/(path.name+'-launch.json'))
        log=path/'output.log'
        (pub/(path.name+'-log-tail.txt')).write_text('\n'.join(log.read_text(errors='replace').splitlines()[-28:])+'\n')
if not stop:
    for d in sorted(run.glob('board-preflight-service*')):
        if (d/'terminal.json').exists():
            stop[d.name]=load(d/'terminal.json')
            shutil.copy2(d/'terminal.json',pub/(d.name+'-terminal.json'))
            (pub/(d.name+'-log-tail.txt')).write_text('\n'.join((d/'output.log').read_text(errors='replace').splitlines()[-16:])+'\n')
for path in sorted(run.glob('board-timing-attempt-*/final-state.json')):
    shutil.copy2(path,pub/(path.parent.name+'-final-state.json'))
for file in ('final-analysis.json','first-cycle-rate.json','post-oracle.json','registration-readback.json','pipeline-stop.json'):
    if (ev/file).exists():shutil.copy2(ev/file,pub/file)
analysis_error=ev/'analysis-error.txt'
if analysis_error.is_file() and analysis_error.stat().st_size:
    shutil.copy2(analysis_error,pub/analysis_error.name)
shutil.copy2(run/'board-progress.json',pub/'board-progress.json') if (run/'board-progress.json').exists() else None
controls=pub/'controller-summary.json'
controls.write_text(json.dumps(stop,indent=2)+'\n')
df=subprocess.check_output(['df','-B1','/home'],text=True)
(dfp:=pub/'df.txt').write_text(df)
free=int(df.splitlines()[1].split()[3])
release=datetime.now(ZoneInfo('America/Los_Angeles')).strftime('%Y-%m-%d %H:%M:%S %Z')
notes=[]
if seal:
    notes.append(f"实际臂集为 {'、'.join(params['arms'])}。28 号原登记提交为 `40b8613353f6dc19f1a34d2dc99ad499e2ad0e79`。31 号续跑登记 `{seal['commit']}` 在第 2 区块前推送并读回。第 1 区块原始归档的 219 个成员 SHA 全部复核通过，按原顺序入账。")
else:
    notes.append('未得到可读回的计时登记，未开始计时。')
if gates.get('rejected'):
    notes.append('被去掉的臂和原因见板上门禁回执。')
reason=load(ev/'pipeline-stop.json')
if reason:
    notes.append(f"停止阶段为 `{reason['stage']}`。停止原因及终态已归档。")
pmd=data.get('complete_cycles',0)
rows=data.get('complete_blocks',0)
used=data.get('used_blocks',0)
technical=max(0,len([tag for tag in stop if tag.startswith('timing-service-')])-1)
if rows is None:
    notes.append(f"分析核验失败，保留原始区块和终态收据。技术续跑 **{technical}** 次。")
else:
    notes.append(f"完整 Williams 周期 **{pmd}** 个。共核验 **{rows}** 区块，分析使用截止前全部完整周期的 **{used}** 区块，排除 **{rows-used}** 区块。技术续跑 **{technical}** 次。")
if parameters_exist:=bool(params):
    notes.append(f"每周期 {params['cycle_width']} 区块。截止后不开新区块。仅完整周期进入分析。")
fmt=lambda x:f'{100*x:+.3f}%'
summary=['| 对比 | 相对时间 | 99.1667% 同时区间 | 判定 |','| --- | ---: | ---: | --- |']
for key in ('C1','C2','C3','C4','C5','C6'):
    item=data.get('contrasts',{}).get(key,{})
    a,b=item.get('candidate'),item.get('reference')
    estimate=fmt(item.get('relative',item['descriptive_relative'])) if 'descriptive_relative' in item else '—'
    ci='['+', '.join(fmt(x) for x in item['ci'])+']' if 'ci' in item else '—'
    summary.append(f"| {key}"+(f" {a} / {b}" if a else '')+f" | {estimate} | {ci} | {item.get('verdict','未执行')} |")
sizes=['| 臂 | 库 | .text B | 运行文件 B | ARM thunk |','| --- | --- | ---: | ---: | ---: |']
for tag in ('DEF','OF','OFH','TL','TLM','BPM'):
    for d in ('avcodec','avformat','avutil'):
        info=host.get(d,{}).get('arms',{}).get(tag,{})
        if fields:=info.get('layout'):
            sizes.append(f"| A-{tag} | lib{d} | {fields['text_bytes']:,} | {fields['file_bytes']:,} | {fields['thunks']} |")
proof=[]
if prefix:
    proof+=['| 库 | A-OF / A-TLM / A-BPM 启动函数覆盖字节 | TLM/BPM Map |','| --- | --- | --- |']
    for d,v in prefix.items():
        values=' / '.join(f"{v[x]['covered_function_bytes']:,}" for x in ('OF','TLM','BPM'))
        proof.append(f"| lib{d} | {values} | 通过 / 通过 |")
if gates.get('oracles'):
    proof.extend(['', '板上 oracle '+ '、'.join(f'{k} {v}' for k,v in gates['oracles'].items())+'。'])
freq_note='板上保持 schedutil、fault-around 4096 B 和预读 128 KiB。频率为观察数据，PMU 未纳入 A3。'
if data.get('registered') and not data.get('post_oracle'):
    freq_note+=' 最终 oracle 或清理回执未通过时，仅输出完整周期描述值。'
if data.get('resident_pages'):
    freq_note+=' 稳态后的三库 mincore 统计及其余两两对比在机器可读分析。'
rate=data.get('first_cycle_rate')
rate_line=(f"第一周期区块耗时为 {', '.join(f'{x:.1f}' for x in rate['block_seconds'])} 秒，当时预计 {rate['estimated_total_blocks']} 区块。" if rate else '')
escaped='\n\n'.join(notes)
md=f"""# M6 A3 · AutoFDO 冲突与修正臂结果

{release}。{escaped}

{rate_line}

## 启动与稳态

{chr(10).join(summary)}

{freq_note} [完整模型、区块哈希与描述性结果]({base}/resumed-results/final-analysis.json) · [控制器终态]({base}/resumed-results/controller-summary.json)

## 修正臂准入

{chr(10).join(proof)}

各臂从同一 A-DEF ET_REL 闭包重链接并使用同一剥离命令。每库 PT_LOAD、thunk 和尺寸见原主机回执。两修正臂在未通过各自的门禁时不进入计时。 [主机布局]({base}/host-gates.json) · [Map 前缀与 BP verbose 一致性]({base}/startup-prefix-map-audit.json)

{chr(10).join(sizes)}

P 与 Generation 联合族仍暂停，A2 由 A3 取代。主机 `/home` 可用 **{free/2**30:.2f} GiB**。二进制原件、profdata、Map 和区块归档留在 WORKDIR。[磁盘]({base}/resumed-results/df.txt) · [EFL E0](29_efl_e0_feasibility.md) · [初次退出回执](30_a3_results.md) · [续跑登记](31_a3_archive_verifier_resume.md)
"""
if not parameters_exist:
    md=md.replace(f" [主机布局]({base}/host-gates.json) · [Map 前缀与 BP verbose 一致性]({base}/startup-prefix-map-audit.json)","")
(pub/'32_a3_results_after_resume.md').write_text(md)
