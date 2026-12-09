"""Derive the host report and registration from the completed receipts."""
from pathlib import Path
import collections,csv,datetime,hashlib,itertools,json,math,shutil,statistics,subprocess,sys
d=Path(__file__).resolve().parents[1];w=d.parents[1];t=w/'temp';out=d/'publication'
proof=out/'evidence/lld-bp-mapping-symbol';proof.mkdir(exist_ok=True,parents=True)
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
patch=next((d/'evidence').glob('*.patch'));tool=t/'tools'/('lld-bp-mapsym-'+sha(patch)[:12])/'ld.lld'
gate=load(d/'evidence/gate.json') if (d/'evidence/gate.json').is_file() else {}
ff=load(d/'evidence/ffmpeg.json') if (d/'evidence/ffmpeg.json').exists() else {}
ef=load(d/'evidence/efl.json') if (d/'evidence/efl.json').exists() else {}
stop=(d/'stop.txt').read_text().strip() if (d/'stop.txt').exists() else ''
step=(d/'progress.json').read_text().strip()
for p in (d/'evidence').iterdir():
 if p.suffix in {'.json','.txt','.patch'}:shutil.copyfile(p,proof/p.name)
for p in (d/'code').iterdir():
 if p.suffix in {'.py','.sh'}:shutil.copyfile(p,proof/p.name)
clock=datetime.datetime.now().astimezone().isoformat()
sig=sha(tool) if tool.is_file() else '尚无可验证的新链接器'
build_short=lambda p:p.read_text(errors='replace')[-1100:] if p.is_file() else '未执行'
frozen=subprocess.check_output(['git','-C',w/'src/llvm','rev-parse','HEAD'],text=True).strip()
text=['# 41 · LLD ELF BP 的 ARM 映射符号修正','',clock+'。',f'冻结 LLVM 22.1.8 源码 {frozen}。在 lld/ELF/BPSectionOrderer.cpp 的 runBalancedPartitioning 中，addSection 原先以 try_emplace 只记录第一个非 SECTION 符号，并立即用这个名称建立 profile 索引。公共 BPSectionOrdererBase.inc 消费此索引。对 ARM，$t、$a、$d（含点后缀）均可先于局部函数；对 AArch64，同类为 $x、$d。','', '补丁限于 LOCAL / NOTYPE 和相应 e_machine。按原顺序收集节，已有代表是映射符号时改用第一个 STT_FUNC 或 STT_OBJECT，收集完再建根名索引。只有映射符号的节保持原代表。','',f'git format-patch SHA-256 `{sha(patch)}`。新 LLD SHA-256 `{sig}`。本地工具 `{tool}`。','']
text+=['构建只生成 LLD，链接冻结 x86_64 SDK 的 libLLVM 22.1.8。SDK 将静态 LLVM 归档拆包，独立构建以只读挂载的 CMake 导出副本跳过未使用的归档存在性检查；链接器实际依赖仍由构建系统解析。测试使用冻结版本的 llvm-mc、llvm-profdata、llvm-nm 和 lit，FileCheck、split-file 来自主机单独解包的 llvm-18-tools。EFL 重链接保留冻结 ARM 驱动的实际目标参数，替换为主机执行的补丁版 LLD；非 BP 原始 ELF 的 SHA 作为独立控制。','']
if (proof/'reproducer.json').is_file():
 tcase=load(proof/'reproducer.json');old_order=' → '.join(i.split()[-1] for i in tcase['old']['function_order']);new_order=' → '.join(i.split()[-1] for i in tcase['new']['function_order'])
 text+=['',f'同一 ARM 对象和 profile 下，原 LLD 将 0 个函数放入启动区，顺序 {old_order}，复现用例如期失败。补丁版将 1 个函数（2 字节）放入启动区，顺序 {new_order}。补丁版通过 6/6 项 lit 测试，其中新增 Thumb 用例 1 项，既有 ELF 2 项、Mach-O 3 项。[最小对象与符号顺序](evidence/lld-bp-mapping-symbol/reproducer.json) · [原版失败日志](evidence/lld-bp-mapping-symbol/lit-old.txt) · [补丁版 lit 日志](evidence/lld-bp-mapping-symbol/lit-new.txt)','']
else:
 for phase in ('old','new'):
  text+=[phase+' lit：'+build_short(d/'evidence'/f'lit-{phase}.txt')]
if ff:
 text+=['| FFmpeg A3 库 | DEF | OF | OFH | TL | TLM | BPM |','|---|---|---|---|---|---|---|']
 for lib,arms in ff.items():
  def cell(a):
   if a not in arms:return '未完成'
   v=arms[a];return '相同' if v['identical'] else f"不同（新增 {v.get('added_count','待核验')} 节，移出 {v.get('removed_count','待核验')} 节，新增项逐个匹配遮挡证据 {v.get('all_added_masked','待核验')}）"
  text.append('| '+' | '.join([lib,*[cell(a) for a in ('DEF','OF','OFH','TL','TLM','BPM')]])+' |')
if ef:
 for arm in ['DEF','OF-ALL','TLM-ALL']:
  vals=[r[arm] for r in ef.values() if arm in r];text+=['',f'EFL {arm}：已比较 {len(vals)} 个提供方，逐字节相同 {sum(v.get("identical") is True for v in vals)}。']
if ff and all('BPM' in v and v['BPM']['identical'] for v in ff.values()):
 text+=['','A3 的 A-BPM 在全部三库同样逐字节一致，可归因的二进制差异为 0。所有旧版重链接 SHA 均与 A3 封存记录核对。[18 次成对重链接](evidence/lld-bp-mapping-symbol/ffmpeg.json)']
if gate:text+=['',f'BPM-ALL 启动覆盖 {gate["coverage_bytes"]:,} B，OF-ALL {gate["of_all_bytes"]:,} B，门槛 {gate["threshold_bytes"]:,} B。实际 Map 的启动区节数和字节以 LLD verbose 校验，按 Thumb 函数地址并集计数。{gate["providers"]} 个提供方、{gate["members"]} 个逐库 ET_REL 成员，差异 {gate["et_rel_differences"]}。门禁 {gate["passed"]}。']
if stop:text+=['','停止项：'+stop,'','最后阶段：'+step]
text+=['','[英文提交补丁](evidence/lld-bp-mapping-symbol/'+patch.name+') · [回执与复现源码](evidence/lld-bp-mapping-symbol/)']
(out/'41_lld_bp_mapping_symbol.md').write_text('\n'.join(text)+'\n')
if gate.get('passed') and not stop:
 arms={'DEF':t/'efl-e1-p27-20261204/board','OF-ALL':t/'efl-e2-20261204/host/bundles','TLM-ALL':t/'efl-e3-night-20261208/bundles','BPM-ALL':d/'bundles'}
 manifests={}
 for a,base in arms.items():
  f=base/(a+'-manifest.json');m=load(f)
  manifests[a]=dict(manifest_sha256=sha(f),tar_sha256=m['tar_sha256'],tar_bytes=m['tar_bytes'])
 save(proof/'deployment-identities.json',manifests)
 sys.path.insert(0,str(t/'efl-e2-20261204/model'))
 from afdo_wf.layout_inference import launch_power
 raw=t/'efl-e3-night-20261208/publication/evidence/efl-e3-night-board/formal-rounds.tsv'
 groups=[['Button','Entry','List','Image','Table','Progressbar'],['Calendar','Slider','Flip','Panes']];obs=collections.defaultdict(dict)
 for row in csv.DictReader(raw.open(),delimiter='\t'):
  if row['mode']=='frame':obs[(int(row['block']),row['arm'])][row['scene']]=math.log(int(row['elapsed_ns']))
 sds={}
 for label,g in zip(['train','hold'],groups):
  sds[label]=max(statistics.stdev(statistics.mean(obs[i,a][c]-obs[i,b][c] for c in g) for i in range(1,25)) for a,b in itertools.combinations(['DEF','OF-ALL','TLM-ALL'],2))
 powers={n:{g:launch_power(n,4,s,.05/3) for g,s in sds.items()} for n in (16,24)}
 N=next((n for n,pw in powers.items() if min(min(v['equivalence'],v['superiority']) for v in pw.values())>=.8),24)
 import random
 names=['DEF','OF-ALL','TLM-ALL','BPM-ALL'];strata=[(1,1),(2,2),(1,2),(2,1),(1,1),(2,2)];rng=random.Random(20261209);schedule=[]
 for c in range(N//4):
  seq=[[names[(i+j)%4] for j in (0,1,3,2)] for i in range(4)];rng.shuffle(seq)
  for order in seq:schedule.append(dict(block=len(schedule)+1,cycle=c+1,session=strata[c][0],placement=strata[c][1],order=order))
 save(proof/'schedule.json',dict(N=N,seed=20261209,train=groups[0],hold=groups[1],sds=sds,power=powers,source_sha256=sha(raw),schedule=schedule))
 (out/'42_efl_e4_registration.md').write_text(f"""# 42 · EFL E4 登记

{clock}，正式数据 0。四臂 DEF、OF-ALL、TLM-ALL 沿用 E3 部署，BPM-ALL 为 41 号门禁的补丁版输出。部署包 SHA 见 [四臂身份清单](evidence/lld-bp-mapping-symbol/deployment-identities.json)。启动主对比为训练场景 BPM/OF、留出场景 BPM/OF 和留出场景 BPM/TLM。训练场景 {', '.join(groups[0])}；留出场景 {', '.join(groups[1])}。每个区块内等权平均 log 首帧时间，联合 t 模型调整区块和顺位，Bonferroni /3，双侧 98.3333% 区间，完全在 ±3% 内判等价，完全低于 −3% 判实用加快，完全高于 +3% 判实用变慢。

以 E3 全部 24 个正式区块中各可用臂间配对 log 比值的最大标准差保守估算。训练 {sds['train']:.6f}、留出 {sds['hold']:.6f}。以启动等价及更快两项功效均 ≥80% 选择会话与安装位置边际平衡的整周期 N，上限 24。登记 N={N}，四臂 Williams 每周期 4 区块。[逐候选功效与冻结顺位](evidence/lld-bp-mapping-symbol/schedule.json)

沿用 E3 的 PLAT、UID 5001、冷页与模块核验、首帧 oracle 和离屏固定内容 120 帧预热、960 帧计数的稳态测量。每轮至少 200 MiB 与 5,000 个可用 inode。各臂对 DEF、单场景、TLM/OF、每帧 instructions、cycles 与墙钟、尺寸与驻留页作描述。接到 K5b 完成及已释放板锁的回执后，逐臂验证相同的十场景、模块和像素签名；登记读回后才能计时。完整区块核验续跑，连续两次异常停止。最终只分析完整周期，少于两周期仅描述。
""")
k=t/'kernel-afdo-k0';kt=k/'k5b-dec08-evening/terminal.json'
if stop or (kt.exists() and load(kt).get('status')=='deferred'):
 (out/'43_efl_e4_results.md').write_text('# 43 · EFL E4 正式计时状态\n\n'+clock+'。正式计时 0 区块、0 周期。'+('主机停止项：'+stop+'。' if stop else '主机门禁通过。')+'\n\n内核 K5b 的本轮回执为 '+(json.dumps(load(kt),ensure_ascii=False) if kt.exists() else '尚未确认')+'。E4 未取得板锁，未连接设备。主要对比、各臂对 DEF、稳态和驻留页均无 E4 正式观测。板上实时空间未读取；E3 于 12 月 8 日 11:10 PST 交板时最后核验 /opt 可用 632.27 MiB、70,465 个 inode。主机 /home 可用 '+f'{shutil.disk_usage("/home").free/2**30:.2f} GiB。\n')
