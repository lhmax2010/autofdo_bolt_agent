"""Recover only prior A3-owned board paths after a technical controller exit."""
from datetime import datetime
from pathlib import Path
import json
import re
import shlex
import sys
import time

from afdo_wf.common import require, save, sha256
from board import lease, root, run, stop_time
from board_assets import NAMES, REMOTE, TMP, Session, observe

attempt=int(sys.argv[1])
prior=run/f'board-timing-attempt-{attempt}'
recovery=run/f'board-recovery-{attempt}'
recovery.mkdir()
with lease(min(stop_time,time.time()+300),'A3-technical-cleanup'):
    session=Session(root,recovery)
    session.connect_if_needed()
    state=observe(session.board)
    journal_path=prior/'cleanup-journal.json'
    try:
        if not journal_path.is_file():
            require(state['uid']=='5001','recovery requires known initial UID')
            require(session.sh(f'test ! -e {REMOTE} && test ! -e {TMP}')=='','unexpected A3 paths')
        else:
            journal=json.loads(journal_path.read_text())
            session.baseline=journal['previous']
            require(session.baseline and session.baseline['uid']=='5001','initial cleanup UID was not verified')
            require({**state,'uid':'5001'}==session.baseline,'recovery only on the same PLAT boot')
            if not session.board.root_state():
                session.board.root(True)
            no_jobs=f"ps -eo pid,args | awk -v prefix='{REMOTE}/' 'index($0,prefix) && index($0,\"round.sh\") && $0 !~ /awk/ {{print}}'"
            require(not session.sh(no_jobs).strip(),'prior board workload is still active')
            def owned(path):
                return path==REMOTE or path==TMP or path.startswith((REMOTE+'/',TMP+'/'))
            require(all(owned(path) for path in (*journal['owned'],*journal['created'],*journal['generated'])),
                    'recovery journal contains an unrelated path')
            session.owned=journal['owned']
            session.created=journal['created']
            session.data=set(journal['generated'])
            for path in sorted(session.data):
                if path.endswith('.tar'):
                    raise ValueError('an unfinished board tar requires manual ownership verification')
                session.pull_generated(path)
            for path,digest in session.owned.items():
                word=shlex.quote(path)
                session.sh(f'test ! -e {word} || {{ test "$(sha256sum {word})" = "{digest}  {path}" && rm -- {word}; }}')
            for path in reversed(session.created):
                word=shlex.quote(path)
                session.sh(f'test ! -e {word} || rmdir {word}')
            require(session.sh(f'test ! -e {REMOTE} && test ! -e {TMP}')=='','prior deployment remains')
    finally:
        if session.board.root_state():
            session.board.root(False)
        after=observe(session.board)
        require(after==(session.baseline or state),'A3 recovery platform restore differs')
        save(recovery/'final-state.json',dict(before=state,after=after))
