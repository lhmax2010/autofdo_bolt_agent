from hostlink import *
from map_proof import map_entries,root,audit
from convert import ir_name,text_profile
from collections import defaultdict,Counter
from bisect import bisect_right
from functools import lru_cache
import tempfile,shutil
from config import B,E0,load,disk
old=W/'temp/efl-e3-resume-20261208'
prev=load(old/'evidence/providers.json');expected=published('lists.json')
def syms(path):
    cmd=subprocess.check_output(['readelf','-sW',path],text=True)
    for l in cmd.splitlines():
        s=l.split()
        if len(s)>=8 and s[0].endswith(':') and s[0][:-1].isdigit():yield s
@lru_cache(maxsize=8)
def objtab(label):
    name,_,member=label.partition('(')
    f=E0/'materialized4'/os.path.normpath(name).lstrip('/') if name.startswith('/') else B/name
    if member:
        member=member[:-1]
        with f.open('rb') as stream:thin=stream.read(8)==b'!<thin>\n'
        if thin:f=f.parent/member
        else:
            tmp=output/'tmp/member.o'
            tmp.write_bytes(subprocess.check_output(['ar','p',f,member]));f=tmp
    table=list(syms(f));files=[s[7] for s in table if s[3]=='FILE'];byname=defaultdict(list);bysec=defaultdict(list)
    for s in table:
        if s[6].isdigit() and s[3]!='SECTION':
            byname[s[7]].append(s);bysec[s[6]].append(s)
    return byname,bysec,files
def profile_call(folder,args):
    cmd=sandbox(folder)+['/usr/bin/llvm-profdata',*args]
    subprocess.run(cmd,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
def act():
    miss=[];summ={};targets=load(e2/'host/provider-targets.json')
    for provider,t in targets.items():
        disk();key=dirkey(provider);src=e2/'host/lists'/key
        if 'profile_sha256' not in expected['providers'][provider]:continue
        write(ROOT/'host-progress.json',dict(stage='classify and regenerate',provider=provider,at=now()))
        dest=output/key;dest.mkdir(exist_ok=True);frozen=old/'output'/key
        plain=(src/'traces.txt').read_text().splitlines();runs=[plain[5+i*2].split(', ') for i in range(int(plain[2]))]
        traced=set().union(*map(set,runs));of=(src/'OF-ALL.txt').read_text().splitlines()
        text=map_entries(frozen/'link.map')['.text'];starts=[s['addr'] for s in text]
        prefix=next((s['input_sections'] for s in prev[provider]['sections'] if s['output_section']=='.text'),0)
        names=Functions(frozen/'linked.elf').names;byaddr=defaultdict(set);byroot=defaultdict(set)
        for name,(a,z) in names.items():byaddr[a].add(name);byroot[root(name)].add(name)
        canonical={};lost=[];meta={}
        # Order by member to avoid repeatedly reading large objects.
        for name in sorted(traced|set(of),key=lambda n:text[bisect_right(starts,names[n][0])-1]['section'].split(':(')[0]):
            a,z=names[name];i=bisect_right(starts,a)-1;entry=text[i];member=entry['section'].split(':(')[0]
            bn,bs,files=objtab(member)
            rows=[s for s in bn.get(name,[]) if s[3]=='FUNC']
            if len(rows)!=1:raise ValueError((provider,name,member,'ambiguous input symbol',rows))
            s=rows[0];candidates=bs[s[6]];funcs=[r for r in candidates if r[3]=='FUNC']
            globals_=[r for r in candidates if r[4]!='LOCAL']
            first=(globals_ or candidates)[0];file=files[0] if len(set(files))==1 else ''
            canonical[name]=ir_name(name,s[4],file)
            if name not in of or (i<prefix and a+z<=entry['addr']+entry['size']):continue
            tags=[]
            if re.search(r'(^|_)e(fl|o)_|_elm_|_eo_',name):tags.append('EFL/Eo命名')
            if '.llvm.' in name:tags.append('.llvm.')
            if '.cold' in name:tags.append('.cold')
            if '.__uniq.' in name:tags.append('.__uniq.')
            if re.fullmatch(r'[A-Za-z_]\w*',name) and not name.startswith('_Z'):tags.append('C普通名')
            if len(byaddr[a])>1:tags.append('同地址别名')
            if s[4]=='LOCAL' and len(byroot[root(name)])>1:tags.append('同根static')
            relation=('trace中缺失' if name not in traced else 'ARM映射符优先' if first[7].startswith(('$t','$d','$a')) else '代表符号异名' if root(first[7])!=root(name) else '同根或其他未排序原因')
            lost.append((a,a+z))
            miss.append(dict(provider=provider,name=name,bytes=z,start=a,binding=s[4],visibility=s[5],tags=tags,trace=name in traced,representative=first[7],cause=relation,input=member,source=file,object_section=s[6],aliases=sorted(byaddr[a]-{name}),icf='no --icf in frozen link',irpgoname=canonical[name]))
        newruns=[[canonical[n] for n in run] for run in runs]
        (dest/'corrected.txt').write_text(text_profile(newruns));base='/var/tmp/'+key+'/'
        profile_call(dest,['merge','--num-threads=1','--temporal-profile-trace-reservoir-size='+str(len(runs)),base+'corrected.txt','-o',base+'temporal.profdata'])
        profile_call(dest,['order',base+'temporal.profdata','-o',base+'llvm-order.txt'])
        ordered=[l.strip() for l in (dest/'llvm-order.txt').read_text().splitlines() if l.strip() and not l.lstrip().startswith('#')]
        assert set(ordered)==traced and len(ordered)==len(traced),(key,'order names')
        (dest/'TLM-ALL.txt').write_text(''.join(x+'\n' for x in ordered))
        log=relink(key,t,dest,dest,True)
        detail=audit(dest/'linked.elf',dest/'link.map',ordered,log)
        oldlist=(src/'TLM-ALL.txt').read_text().splitlines()
        summ[provider]=dict(**detail,changed_ranks=sum(a!=b for a,b in zip(oldlist,ordered)),names=len(ordered),profile=sha(dest/'temporal.profdata'),list_sha=sha(dest/'TLM-ALL.txt'),old_profile=sha(src/'temporal.profdata'),runs=len(runs),prefix_insertions=sum(';' in x for x in canonical.values()),missing_of_bytes=union_bytes(lost))
    write(evidence/'lost.json',miss);write(evidence/'corrected.json',summ)
if __name__=='__main__':
    with host():act()
