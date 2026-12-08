"""Spelling-preserving IRPGO naming for exact, provider-local trace bindings."""
def ir_name(symbol,binding,source):
    if not symbol or symbol.startswith(('$t','$a','$d')) or any(c in symbol for c in ';,\r\n'):
        raise ValueError('not a representable traced function: '+symbol)
    if binding=='LOCAL':
        if not source or any(c in source for c in ';,\r\n'):raise ValueError('missing or ambiguous compilation unit: '+symbol)
        return source+';'+symbol
    return symbol

def text_profile(runs):
    if not runs or not all(runs):raise ValueError('empty training trace')
    lines=[':ir',':temporal_prof_traces',str(len(runs)),str(len(runs))]
    for run in runs:lines.extend(['1',', '.join(run)])
    for n in sorted(set().union(*map(set,runs))):lines.extend(['',n,'0','1','0'])
    return '\n'.join(lines)+'\n'
