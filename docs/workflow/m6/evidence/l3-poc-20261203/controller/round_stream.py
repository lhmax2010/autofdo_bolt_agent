"""Report a board round at the boundary marker without polling the board."""
import re
import selectors
import subprocess
import time

ROUND = re.compile(rb"^@@ round=([1-9][0-9]*) scene=(\S+) arm=(\S+) place=(\S+)")


def sdb_runner(argv, *, capture_output, timeout, on_round):
    if argv[3] != "shell" or "bash /opt/afdo_agent/work/m6-l3-resume-20261202/timing.sh" not in argv[4]:
        return subprocess.run(argv, capture_output=capture_output, timeout=timeout)
    chunks = {"stdout": bytearray(), "stderr": bytearray()}
    deadline = time.monotonic() + timeout
    pending = b""
    with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
        try:
            with selectors.DefaultSelector() as stream:
                stream.register(child.stdout, selectors.EVENT_READ, "stdout")
                stream.register(child.stderr, selectors.EVENT_READ, "stderr")
                while stream.get_map():
                    left = deadline - time.monotonic()
                    if left <= 0:
                        raise subprocess.TimeoutExpired(argv, timeout)
                    for key, _ in stream.select(left):
                        chunk = key.fileobj.read1(8192)
                        if not chunk:
                            stream.unregister(key.fileobj)
                            continue
                        chunks[key.data].extend(chunk)
                        if key.data == "stdout":
                            rows = (pending + chunk).split(b"\n")
                            pending = rows.pop()
                            for row in rows:
                                if match := ROUND.match(row):
                                    number, scene, arm, placement = (value.decode("ascii") for value in match.groups())
                                    on_round(int(number), scene, arm, placement)
            code = child.wait(timeout=max(0, deadline - time.monotonic()))
        except BaseException:
            child.kill()
            raise
    return subprocess.CompletedProcess(argv, code, bytes(chunks["stdout"]), bytes(chunks["stderr"]))
