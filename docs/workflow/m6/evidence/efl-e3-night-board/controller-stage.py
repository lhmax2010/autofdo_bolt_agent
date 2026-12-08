from boardio import *
from contextlib import contextmanager
from statistics import mean,stdev,median
import math,random,traceback
from itertools import permutations
sys.path.insert(0,str(E2/'model'))
from afdo_wf.layout_inference import critical,launch_power
ARMS=['DEF','OF-ALL','TLM-ALL']; WIDTH=6; AA=12; N=24; HOLD=['Calendar','Slider']
base=load(E2/'publication/evidence/efl-e2-formal-20261204/scenes.json')
STATE=D/'state';DOC=D/'publication';PUB=DOC/'evidence/efl-e3-night-board'
def platform(b):
    if b.identity()!=load(STATE/'open.json')['boot']:raise Stop('board boot identity changed')
    if b.rpc('cat /sys/block/mmcblk0/queue/read_ahead_kb; cat /sys/devices/system/cpu/cpu3/cpufreq/scaling_governor').splitlines()!=['128','schedutil']:raise Stop('PLAT assertions')
    for raw in base['system_sha256']:
        if b.rpc('sha256sum '+q(raw[66:])).strip()!=raw:raise Stop('system EFL module mismatch')
@contextmanager
def setup(label,arms):
    if time.time()+180>=CUT:raise Stop('timing cutoff / cleanup reserve')
    b=Board(label)
    try:
        platform(b)
        for name,arm in arms:b.deploy(name,arm)
        b.helper('sync-private',E1/'efl/frame/sync-private')
        for name,_ in arms:b.rpc('cd '+q(b.path+'/'+name)+' && '+q(b.path+'/sync-private')+' $(find lib -type f)')
        b.helper('steady',T/'efl-e3-host-20261208/output/steady/steady_pmu')
        yield b
    finally:
        b.close()
def attempt_id():
    return str(time.time_ns())[-12:]
def simple(b,name,case,window,tag,expected=None):
    steady=case=='steady'
    if time.time()+180>=CUT:raise Stop('timing cutoff / cleanup reserve')
    round_key=re.match(r'^(aa|formal)-(\d+)-',tag)
    progress(round_key[1] if round_key else 'qualification',block=int(round_key[2]) if round_key else None,round=tag)
    r=b.round(tag,name,case,window,mode='steady' if steady else 'frame',cold=True)
    if r['ok'] and steady:r['ok']=r['oracle']=='f085b054' and r.get('cycles',0)>0 and r.get('instructions',0)>0
    if r['ok'] and not steady:r['ok']=r['system_efl']==base['system_efl']['Button'] and (expected is None or expected==r['private_efl'])
    r['source']=str(b.local/'rounds'/tag)
    return r
def verified(b,name,case,window,tag,expected=None):
    for retry in range(2):
        r=simple(b,name,case,window,tag+'-'+str(retry),expected)
        if r['ok']:
            r['retry']=retry
            if sha(Path(r['source'])/'receipts.tar.gz')!=r['archive']['archive_sha256']:raise Stop('returned round digest '+tag)
            return r
        b.event(technical_failure=tag,status=r['app_status'])
    folder=Path(r['source']);log=folder/'app.log'
    signed=dict(tag=tag,scene=case,arm=name,status=r['app_status'],cold_zero=r.get('cold_zero'),archive=r['archive'],app_tail=log.read_text(errors='replace')[-1800:] if log.is_file() else '',measurement=(folder/'steady').read_text(errors='replace')[-600:] if (folder/'steady').is_file() else None)
    write(STATE/'failed-check.json',signed)
    write(PUB/'failed-check.json',signed)
    raise Stop('repeated round gate '+tag+'; app='+str(r['app_status'])+'; '+signed['app_tail'][-200:]+'; local receipts='+r['source'])
def qualify():
    result=STATE/'qual.json'
    if result.exists():return
    diag=[];windows={};private={};steady=[]
    with setup('qual-'+attempt_id(),[(a,a) for a in ARMS]) as b:
        choices=[[('Flip','flip'),('Flip 2','flip2'),('Flip To','flip-to')],[('Panes','panes'),('Panes Flush','panes'),('Panes Left Fold','panes')]]
        for idx,group in enumerate(choices+[[(k,v)] for k,v in CASES.items()]):
            for opt,(case,window) in enumerate(group):
                maps=None;accepted=True
                for pos,a in enumerate(ARMS):
                    for rep in range(2 if idx<2 else 1):
                        tag=f'qual-{idx}-{opt}-{pos}-{rep}'
                        r=simple(b,a,case,window,tag,maps)
                        diag.append(dict(arm=a,scene=case,ok=r['ok'],tag=tag,source=r['source'],status=r['app_status'],archive=r['archive']['archive_sha256']))
                        write(STATE/'qualification-attempts.json',diag)
                        if not r['ok']:
                            accepted=False;break
                        maps=r['private_efl']
                    if not accepted:break
                if accepted:
                    windows[case]=window;private[case]=maps;break
            else:raise Stop('no stable candidate in '+str(group))
        write(STATE/'frame-gates.json',dict(windows=windows,private=private))
        for a in ARMS:steady.append(verified(b,a,'steady','','qual-steady-'+a))
        for r in steady:
            if r.get('cross_install_efl') or not any(n.startswith('libevas.so.') for n in r.get('private_efl',[])):
                raise Stop('steady renderer mapping unavailable or wrong installation: '+r['source'])
        if any(r['private_efl']!=steady[0]['private_efl'] or r['system_efl']!=steady[0]['system_efl'] for r in steady):
            raise Stop('steady renderer providers differ across arms')
        write(PUB/'steady-qualification.json',[{k:r[k] for k in ('arm','private_efl','system_efl','oracle','archive')} for r in steady])
        write(result,dict(windows=windows,private=private,train=list(CASES)[:6],hold=[*HOLD,*list(windows)[:2]],steady=steady))
def raw_block(b,idx,order,windows,scene_private,tag):
    cases=list(windows);off=(idx-1)%len(cases);cases=cases[off:]+cases[:off]
    rows=[];platform(b)
    for pos,arm in enumerate(order):
        for c,case in enumerate([*cases,'steady']):
            r=verified(b,arm,case,windows.get(case,''),f'{tag}-{idx}-{pos}-{c}',scene_private.get(case))
            r.update(block=idx,position=pos);rows.append(r)
    return rows
def getrows(file):
    j=load(file)
    if sha(j['file'])!=j['sha256']:raise Stop('sealed block changed '+str(file))
    return load(j['file'])
def block_receipt(mode,cycle,idx,b,order,sc):
    rec=STATE/mode/f'{idx:02}.json'
    if rec.exists():getrows(rec);return
    rows=raw_block(b,idx,order,sc['windows'],sc['private'],mode)
    raw=b.local/f'block-{idx}.json';write(raw,rows)
    if time.time()>=CUT:raise Stop('timing cutoff')
    write(rec,dict(block=idx,cycle=cycle,file=str(raw),sha256=sha(raw),completed=now()))
def orders(names,cycles,seed):
    rng=random.Random(seed);out=[]
    for i in range(cycles):
        six=list(permutations(names));rng.shuffle(six);out+=six
    return out
def aa():
    sc=load(STATE/'qual.json');names=['AA','AB','AC'];seq=orders(names,2,20261208)
    for cycle in range(2):
        ids=range(cycle*6+1,cycle*6+7)
        if all((STATE/'aa'/f'{i:02}.json').exists() for i in ids):continue
        with setup(f'aa-{cycle}-'+attempt_id(),[(a,'DEF') for a in names[::1 if not cycle else -1]]) as b:
            for i in ids:block_receipt('aa',cycle+1,i,b,seq[i-1],sc)
def register():
    if (STATE/'registered.json').exists():return
    sc=load(STATE/'qual.json');pairs=[];durations={s:[] for s in [*sc['windows'],'steady']}
    for i in range(1,AA+1):
        rr=getrows(STATE/'aa'/f'{i:02}.json');v={}
        for row in rr:durations[row['scene']].append(row['wall_seconds'])
        for a in ('AA','AB'):
            per={r['scene']:r for r in rr if r['arm']==a};s=per['steady']
            v[a]={g:mean(math.log(per[c]['elapsed_ns']) for c in sc[g]) for g in ('train','hold')}
            v[a].update({c:math.log(per[c]['elapsed_ns']) for c in sc['windows']})
            v[a].update({k:math.log(s[k]/960) for k in ('cycles','instructions','elapsed_ns')})
        pairs.append({k:v['AB'][k]-v['AA'][k] for k in v['AA']})
    sd={k:stdev(r[k] for r in pairs) for k in pairs[0]}
    def half(n):return {k:100*math.expm1(critical(n-1,.05/6)*sd[k]/math.sqrt(n)) for k in ('cycles','instructions')}
    seq=orders(ARMS,4,20261209)
    reg=dict(at=now(),arms=ARMS,train=sc['train'],hold=sc['hold'],windows=sc['windows'],N=N,AA_blocks=AA,aa_half_percent=half(AA),projected_half_percent=half(N),sd=sd,power=launch_power(N,3,sd['hold'],.05/3),blocks=[dict(block=i+1,cycle=i//6+1,session=i//6%2+1,placement=i//12+1,arms=o) for i,o in enumerate(seq)],cutoff='2026-12-09T03:00:00-08:00')
    reg['steady_elf_sha256']=sha(T/'efl-e3-host-20261208/output/steady/steady_pmu')
    reg['controller_sources']={f.name:sha(f) for f in Path(__file__).parent.glob('*.py')}
    reg['aa_paired_log_variance']={k:x*x for k,x in sd.items()}
    reg['aa_median_round_seconds']={k:median(v) for k,v in durations.items()}
    reg['aa_block_receipts']=[load(p) for p in sorted((STATE/'aa').glob('*.json'))]
    reg['private_modules']=sc['private'];reg['system_modules']=base['system_sha256']
    reg['host_gate_commit']=load(D/'readback-f1218388.json')['commit']
    write(PUB/'schedule.json',reg);write(PUB/'AA-pairs.json',pairs);write(PUB/'qualification.json',load(STATE/'qualification-attempts.json'))
    txt=f"""# 37 · EFL E3 正式登记

{reg['at']}。三臂 DEF、OF-ALL、修正 TLM-ALL 已通过板上首帧、模块身份与稳态像素/PMU 门禁。训练场景 {', '.join(sc['train'])}；留出场景 {', '.join(sc['hold'])}。A/A 12 区块，以相同 DEF 的 AA/AB 私有副本配对对数差估计方差，AC 为第三个 Williams 顺位对照。稳态同时半宽（%）实测 {half(AA)}，24 区块预计 {half(N)}。

正式 N=24。三臂奇数 Williams 每周期六个序列。两个会话 × 两种安装位置各纳入一个完整周期，24 是上限 32 以内唯一满足四层完整周期的区块数。以区块截距、臂与顺位的联合 t 模型拟合；区块内场景 log 值等权。主要对比为四留出场景 TLM-ALL / OF-ALL（±3% 等价），稳态 OF-ALL / DEF 及 TLM-ALL / DEF（+1% 非劣）。Bonferroni /3，双侧同时水平 98.3333%；每个稳态对比再在 cycles 与 instructions 两分量内分摊，各双侧 99.1667%，两上界都小于 +1% 才判非劣。墙钟为辅助。稳态均按 960 帧归一。

每轮核验私有映射、冷页、平台、像素/首帧 oracle 和归档；封口前只做健康检查。03:00 PST 前结束，控制器预留至少 180 秒做清理；只分析已核验的完整周期，少于两周期只描述。异常从最后一个已核验区块后恢复，连续两次异常停止。训练、各留出、墙钟、尺寸、驻留页和各臂对 DEF 单列。[顺位・A/A](evidence/efl-e3-night-board/schedule.json) · [主机修正](37c_efl_e3_bpm_fix.md)
"""
    (DOC/'37_efl_e3_registration.md').write_text(txt)
    subprocess.run([sys.executable,'-B',D/'publish.py','Register E3 three-arm Williams trial after verified board A/A'],check=True)
    write(STATE/'registered.json',reg)
def formal():
    reg=load(STATE/'registered.json');sc=load(STATE/'qual.json')
    for cycle in range(1,5):
        blocks=[r for r in reg['blocks'] if r['cycle']==cycle]
        if all((STATE/'formal'/f"{r['block']:02}.json").exists() for r in blocks):continue
        with setup(f'c{cycle}-'+attempt_id(),[(a,a) for a in ARMS[::1 if blocks[0]['placement']==1 else -1]]) as b:
            for spec in blocks:block_receipt('formal',cycle,spec['block'],b,spec['arms'],sc)

if __name__=='__main__':
    try:{'qual':qualify,'aa':aa,'register':register,'formal':formal}[sys.argv[1]]()
    except Stop as ex:
        write(STATE/'check-stop.json',dict(at=now(),error=str(ex),stage=sys.argv[1]));raise
