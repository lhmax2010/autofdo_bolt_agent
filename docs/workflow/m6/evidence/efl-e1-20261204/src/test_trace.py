"""Execute the instrumented fixture in the frozen ARM sandbox; verify its journals on the host."""
import json
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
from trace import read_trace

sandbox = json.loads(Path(sys.argv[1]).read_text())
base = Path(sys.argv[2])
sources = '/home/abuild/rpmbuild/SOURCES'
for terminate in (False, True):
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        directory = Path(tmp)
        cmd = sandbox + ['env', 'LD_LIBRARY_PATH='+sources,
                         'M6_E1_TRACE_DIR=/tmp/'+directory.name, sources+'/fixture']
        result = subprocess.run(cmd + (['signal'] if terminate else []))
        assert result.returncode in ((-signal.SIGKILL, 137) if terminate else (0,)), result
        journals = sorted(directory.glob('*.e1'))
        assert len(journals) == 2, journals
        traces = [read_trace(journal) for journal in journals]
        assert sorted(t['count'] for t in traces) == [2, 3], [(j.name,t) for j,t in zip(journals,traces)]
        for trace in traces:
            assert trace['incomplete'] == [] and trace['dropped'] == 0
            keys = {(r['build_id'], r['relative_lr']) for r in trace['rows']}
            assert len(keys) == trace['count'] and all(k for k, _ in keys)
print('PASS ARM normal exit, SIGKILL, child _exit, multithread dedup and build-id')
