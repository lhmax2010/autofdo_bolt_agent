"""Unattended K4b supervisor; the former GBS chroot is used read-only."""
import argparse
from contextlib import contextmanager
from datetime import datetime
import fcntl
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
RESUME = os.environ.get("K4B_RESUME") == "1"
STATE = HERE/"continuation" if RESUME else HERE
ROOT = HERE.parents[2]
PREVIOUS = HERE.parent / "k2c/gcov"
FROZEN = PREVIOUS / "gbs-root/local/BUILD-ROOTS/scratch.armv7l.0"
OLD_SRC = PREVIOUS / "gbs-root/local/sources/tizen_unified_standard/rpi4-linux-kernel-6.12.80-0"
OLD_NAME = "K-AFDO-GCOV.prof"
NAME = "K-AFDO-GCOV-LOO.prof"
SHA = "3e9bede8a33d5faf12bf839062a576b18b40caff731dbfaff0e613f4d788bc21"
OLD_SHA = "23693afab064fa7ebac233346446db7a647627c3c24f3bfb7b84dc3a90c02fa9"
BASE_SHA = "0fac5de6a63091d141ad1cd3ed9d9e92b8dde708"
TIP = "3a2602c3e12c11c4bf32f2415b02fdf8fe1ee75a"
START = datetime.fromisoformat("2026-12-03T21:00:00-08:00").timestamp()
GIB = 1024**3
VARIANTS = ("arm-rpi4", "arm-rpi4-rt")
SANDBOX_TREE = Path("/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80")
REL_TREE = Path("home/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80")
BUILDS = HERE / "runs"
CGROUP = Path("/sys/fs/cgroup") / Path("/proc/self/cgroup").read_text().strip().split("::",1)[1].lstrip("/")


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def json_read(path):
    return json.loads(path.read_text())


def save(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(content, indent=2, sort_keys=True) + "\n")
    tmp.replace(path)


def read_text(command, **kwargs):
    return subprocess.run(command, text=True, capture_output=True, check=True, **kwargs).stdout


def state_file():
    return STATE / "terminal.json"


def heartbeat(phase, **data):
    row = dict(time=datetime.now().astimezone().isoformat(timespec="seconds"),
               epoch=time.time(), phase=phase, **data)
    save(STATE / "heartbeat.json", row)
    with (STATE / "events.jsonl").open("a") as stream:
        stream.write(json.dumps(row, sort_keys=True) + "\n")
    print(json.dumps(row, sort_keys=True), flush=True)


def sample():
    memory = Path("/proc/meminfo").read_text()
    io = Path("/proc/pressure/io").read_text()
    return dict(mem_available=int(re.search(r"^MemAvailable:\s+(\d+)", memory, re.M)[1]) * 1024,
                io_full_avg60=float(re.search(r"^full .*avg60=([\d.]+)", io, re.M)[1]),
                disk_available=shutil.disk_usage(HERE).free, memory_peak=int((CGROUP/"memory.peak").read_text()),
                memory_events=(CGROUP/"memory.events").read_text().strip())


def other_builds():
    own_cgroup = Path("/proc/self/cgroup").read_text()
    found = []
    for proc in Path("/proc").iterdir():
        if not proc.name.isdecimal():
            continue
        try:
            name = (proc/"comm").read_text().strip()
            if name not in ("gbs", "rpmbuild", "depanneur"):
                continue
            if (proc/"stat").read_text().rsplit(")",1)[1].split()[0] == "Z":
                continue
            if (proc/"cgroup").read_text() != own_cgroup:
                found.append(dict(pid=int(proc.name), name=name))
        except (OSError, IndexError):
            pass
    return found


def resources_ready(values):
    return values["mem_available"] >= 10*GIB and values["io_full_avg60"] <= 20


@contextmanager
def admission(name):
    deadline = time.monotonic() + 8*3600
    resource_deadline = None
    if time.time() < START:
        raise RuntimeError("heavy work before the registered time")
    with (ROOT/"temp/host-gbs.lock").open("r") as lock:
        while time.monotonic() < deadline:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                if resource_deadline is not None and time.monotonic() >= resource_deadline:
                    raise TimeoutError(f"{name}: resource wait reached three hours")
                heartbeat(name, status="waiting_shared_host_lock", **sample())
                time.sleep(60)
                continue
            try:
                values, active = sample(), other_builds()
                ready = resources_ready(values) and values["disk_available"] >= 50*GIB and not active
                heartbeat(name, status="admission_passed" if ready else "waiting_resources",
                          other_builds=active, **values)
                if ready:
                    yield
                    return
                if resource_deadline is None:
                    resource_deadline = time.monotonic() + 3*3600
                if time.monotonic() >= resource_deadline:
                    raise TimeoutError(f"{name}: resource wait reached three hours")
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)
            time.sleep(min(600, max(1, min(deadline, resource_deadline)-time.monotonic())))
    raise TimeoutError(f"{name}: shared host lock wait reached eight hours")


def frozen_args():
    old = PREVIOUS / "logs/build.log"
    with old.open(errors="replace") as log:
        line = next(row for row in log if "+ exec rpmbuild " in row)
    argv = shlex.split(line.split("+ exec ", 1)[1])
    script = next(row for row in (FROZEN/".build.command").read_text().splitlines() if row.startswith("exec "))
    assert argv == shlex.split(script)[1:], "frozen build command disagrees with build log"
    assert argv[0] == "rpmbuild" and argv[-2:] == ["-ba", "/home/abuild/rpmbuild/SOURCES/linux-rpi.spec"]
    assert argv.count(f"kernel_autofdo_profile {OLD_NAME}") == 1
    updated = [arg.replace(OLD_NAME, NAME) for arg in argv]
    assert [(a,b) for a,b in zip(argv,updated,strict=True) if a!=b] == [
        (f"kernel_autofdo_profile {OLD_NAME}", f"kernel_autofdo_profile {NAME}")]
    return argv, updated


def bwrap(run=None, more=(), chdir="/home/abuild"):
    argv = ["/usr/bin/bwrap", "--die-with-parent", "--unshare-user", "--unshare-pid",
            "--unshare-net", "--unshare-uts", "--hostname", "linhao-linux", "--uid", "1000",
            "--gid", "1000", "--ro-bind", str(FROZEN), "/", "--dev", "/dev", "--proc", "/proc",
            "--clearenv", "--setenv", "HOME", "/home/abuild", "--setenv", "USER", "abuild",
            "--setenv", "LOGNAME", "abuild", "--setenv", "PATH", "/sbin:/usr/sbin:/bin:/usr/bin",
            "--setenv", "CLANG_NO_LIBDIR_SUFFIX", "1", "--setenv", "SUSE_IGNORED_RPATHS", "/etc/ld.so.conf",
            "--setenv", "LANG", "C", "--setenv", "LC_ALL", "C", "--chdir", chdir]
    if run:
        for src, target in (("home", "/home/abuild"), ("tmp", "/tmp"), ("var-tmp", "/var/tmp")):
            argv += ["--bind", str(run/src), target]
        sources = str(run/"home/rpmbuild/SOURCES")
        argv += ["--ro-bind", sources, "/home/abuild/rpmbuild/SOURCES"]
    return [*argv, *map(str, more), "--"]


def rpmdb(sandbox):
    req = ["%{NAME} %{VERSION} %{RELEASE} %{ARCH} %{SHA256HEADER}\n"]
    installed = read_text([*sandbox, "/usr/bin/rpm", "-qa", "--qf", *req]).splitlines()
    expected = json_read(ROOT/"temp/kernel-afdo-k1/base-0fac5de6/dependencies/installed-matched-04.json")
    assert len(installed) == len(expected) == 130
    assert set(installed) == {f"{x['installed']} {x['rpm_header_sha256']}" for x in expected}
    return sorted(installed)


def version_info(sandbox):
    output = read_text([*sandbox, "/bin/bash", "-ec",
                        "id -u; uname -m; clang --version; rpm --version; ld.lld --version"])
    assert output.splitlines()[:2] == ["1000", "armv7l"]
    assert "clang version 22.1.8" in output and "LLD 22.1.8" in output
    return output


def preflight_metadata(repo):
    old_check = json_read(PREVIOUS/"logs/result.json")
    assert old_check["source_tip"] == TIP and old_check["profile_sha256"] == OLD_SHA
    source_repo = ROOT/"temp/kernel-afdo-k1/k1e/source"
    subprocess.run(["git", "-C", source_repo, "merge-base", "--is-ancestor", BASE_SHA, TIP], check=True)
    oldbin = repo/"docs/kernel/autofdo/evidence/31-k2b/profiles"/OLD_NAME
    bottle = repo/"docs/kernel/autofdo/evidence/39-k4a"/NAME
    assert digest(oldbin) == OLD_SHA and digest(bottle) == SHA
    old, new = frozen_args()
    return dict(board_source=BASE_SHA, tip=TIP, old_sha256=OLD_SHA, new_sha256=SHA,
                candidate_path=str(bottle), original_profile_path=str(oldbin),
                prior_rpmbuild=old, candidate_rpmbuild=new)


def prepare_inputs(meta):
    # Leave the exact historical source export read-only and prepare each run
    # in a fresh writable package workspace.
    source_names = ("linux-rpi.spec", "linux-kernel-6.12.80.tar.xz", "linux-rpi.manifest", "baselibs.conf")
    spec_dir = FROZEN/"home/abuild/rpmbuild/SOURCES"
    inputs = {name:digest(OLD_SRC/name) for name in source_names}
    assert inputs == {name:digest(spec_dir/name) for name in source_names}
    meta["sources"] = inputs
    meta["rpmdb"] = rpmdb(bwrap())
    meta["tools"] = version_info(bwrap())
    meta["build_command_sha256"] = digest(FROZEN/".build.command")
    meta["profile_environment_sha256"] = {name:digest(FROZEN/"etc"/name) for name in ("profile", "profile.d/buildsystem.sh")}
    meta["rpm_user_config_sha256"] = {name:digest(FROZEN/"home/abuild"/name)
                                      for name in (".rpmmacros", ".rpmrc")}
    for cfg in VARIANTS:
        command_receipt = PREVIOUS/"artifacts"/cfg/".config"
        assert command_receipt.is_file()
    meta["compression"] = "gzip"
    cfg = PREVIOUS/"artifacts/arm-rpi4/.config"
    assert "CONFIG_KERNEL_GZIP=y\n" in cfg.read_text()
    save(HERE/"input-lock.json", meta)


def prepare_run(name, meta):
    run = BUILDS / name
    run.mkdir(parents=True)
    for p in ("home/rpmbuild/SOURCES", "home/rpmbuild/BUILD", "home/rpmbuild/BUILDROOT",
              "home/rpmbuild/RPMS", "home/rpmbuild/SRPMS", "home/rpmbuild/SPECS", "tmp", "var-tmp"):
        (run/p).mkdir(parents=True)
    for name, checksum in meta["rpm_user_config_sha256"].items():
        shutil.copy2(FROZEN/"home/abuild"/name, run/"home"/name)
        assert digest(run/"home"/name) == checksum
    for name, checksum in meta["sources"].items():
        dst = run/"home/rpmbuild/SOURCES"/name
        shutil.copy2(OLD_SRC/name, dst)
        assert digest(dst) == checksum
    shutil.copy2(meta["candidate_path"], run/"home/rpmbuild/SOURCES"/NAME)
    assert digest(run/"home/rpmbuild/SOURCES"/NAME) == SHA
    old, new = meta["prior_rpmbuild"], meta["candidate_rpmbuild"]
    recipe = "/home/abuild/rpmbuild/SOURCES/linux-rpi.spec"
    args = lambda a: [key for i,key in enumerate(a[1:-2],1) if key not in ("--nosignature",)]
    for label, supplied in (("old",old),("loo",new)):
        rendered = read_text([*bwrap(run), "/usr/bin/rpmspec", "-P", *args(supplied), recipe])
        (run/f"{label}.expanded.spec").write_text(rendered)
    old_text = (run/"old.expanded.spec").read_text()
    new_text = (run/"loo.expanded.spec").read_text()
    assert OLD_NAME in old_text and old_text.replace(OLD_NAME, NAME) == new_text
    save(run/"invocation.json", dict(command=[*bwrap(run), "/usr/bin/" + new[0], *new[1:]],
                                     acquired_input_lock_sha256=digest(HERE/"input-lock.json"),
                                     frozen_recipe_diff_profile_name_only=True))
    return run


def group_signal(process, signum):
    try:
        os.killpg(process.pid, signum)
    except ProcessLookupError:
        if process.poll() is None:
            raise


def guarded_process(name, command, logfile):
    started = time.monotonic()
    suspended = None
    low = 0
    with logfile.open("w") as stream:
        with subprocess.Popen(command, start_new_session=True, stdin=subprocess.DEVNULL,
                              stdout=stream, stderr=subprocess.STDOUT) as process:
            try:
                while process.poll() is None:
                    values = sample()
                    low = low+1 if values["mem_available"] < 6*GIB else 0
                    if low >= 2 or values["disk_available"] < 20*GIB:
                        raise RuntimeError(f"{name}: hard runtime resource protection")
                    if not resources_ready(values) and suspended is None:
                        group_signal(process, signal.SIGSTOP)
                        suspended = time.monotonic()
                        heartbeat(name, status="runtime_wait_paused_own_process", pid=process.pid, **values)
                    if suspended is not None and resources_ready(values):
                        group_signal(process, signal.SIGCONT)
                        heartbeat(name, status="runtime_resumed", pause_s=time.monotonic()-suspended, **values)
                        suspended = None
                    if suspended is not None and time.monotonic()-suspended >= 3*3600:
                        raise TimeoutError(f"{name}: runtime resource wait reached three hours")
                    heartbeat(name, status="paused" if suspended is not None else "running",
                              log_bytes=logfile.stat().st_size, pid=process.pid, **values)
                    try:
                        process.wait(timeout=30)
                    except subprocess.TimeoutExpired:
                        pass
            finally:
                if process.poll() is None:
                    group_signal(process, signal.SIGCONT)
                    group_signal(process, signal.SIGTERM)
                    try:
                        process.wait(timeout=30)
                    except subprocess.TimeoutExpired:
                        group_signal(process, signal.SIGKILL)
                        process.wait()
    return dict(exit=process.returncode, wall_s=time.monotonic()-started, resources=sample())


def run_one(name, meta):
    with admission(name):
        run = prepare_run(name, meta)
        entry = json_read(run/"invocation.json")
        command = entry["command"]
        assert command[-1] == "/home/abuild/rpmbuild/SOURCES/linux-rpi.spec"
        log = run/"build.log"
        values = guarded_process(name, command, log)
        if values["exit"] == 0:
            with log.open(errors="replace") as stream:
                values["profile_sha_printed"] = any(SHA in line and f"/SOURCES/{NAME}" in line for line in stream)
        save(run/"result.json", values)
        if values["exit"] or not values.get("profile_sha_printed"):
            raise RuntimeError(f"{name} did not pass rpmbuild/profile SHA: {values}")
        # Stop before repeating if configuration, tool arguments or image size disagree.
        import verify
        verify.compare_build(run, PREVIOUS)
    return run


def interrupted(signum, _frame):
    raise RuntimeError(f"supervisor interrupted by signal {signum}")


def main(repo):
    meta = preflight_metadata(repo)
    if state_file().exists() or (BUILDS.exists() and not RESUME):
        raise RuntimeError("existing run or terminal receipt; refusing an automatic duplicate")
    unit_id = {"uid":os.getuid(), "memory_max":int((CGROUP/"memory.max").read_text()),
               "nice":os.getpriority(os.PRIO_PROCESS, 0),
               "ionice":read_text(["ionice", "-p", str(os.getpid())]).strip()}
    assert unit_id == {"uid":1000, "memory_max":6*GIB, "nice":19, "ionice":"idle"}
    save(STATE/"schedule.json", dict(not_before="2026-12-03T21:00:00-08:00", unit=unit_id,
                                    min_mem=10*GIB, max_io_full_avg60=20, rootless=True))
    while time.time() < START:
        heartbeat("schedule", status="waiting_start", starts_after_s=START-time.time())
        time.sleep(max(1,min(60, START-time.time())))
    if RESUME:
        prior = json_read(HERE/"terminal.json")
        expected = "No such file or directory: '" + str(PREVIOUS/"build.log") + "'"
        assert prior["status"] == "STOP" and expected in prior["error"]
        first = BUILDS/"first"
        prior_first = json_read(first/"result.json")
        assert prior_first["exit"] == 0 and prior_first["profile_sha_printed"]
        assert not (BUILDS/"repeat").exists() and not (first/"build-check.json").exists()
        frozen = json_read(HERE/"input-lock.json")
        assert all(frozen[k] == v for k,v in meta.items())
        meta = frozen
        save(STATE/"resume-receipt.json", {"previous_terminal_sha256":digest(HERE/"terminal.json"),
                                         "previous_first_result_sha256":digest(first/"result.json"),
                                         "previous_commit":(HERE/"published.txt").read_text().strip(),
                                         "repair":"warning parser historical log corrected to logs/build.log",
                                         "first_build_reused":True})
        with admission("recheck-first"):
            import verify
            verify.compare_build(first, PREVIOUS)
    else:
        BUILDS.mkdir()
        with admission("freeze-inputs"):
            prepare_inputs(meta)
        first = run_one("first", meta)
    repeat = run_one("repeat", meta)
    with admission("audit"):
        result = guarded_process("audit", [sys.executable,"-u",str(HERE/"verify.py"),str(repo)],
                                 STATE/"audit.log")
        save(STATE/"audit-step.json", result)
        if result["exit"] != 0:
            raise RuntimeError(f"audit command exited {result['exit']}; see audit.log")
    audit = json_read(STATE/"audit.json")
    assert audit["reproducibility"]["equal"] and audit["consumption"]["complete"]
    save(state_file(), dict(status="complete", at=time.time()))
    heartbeat("terminal", status="complete")


def launch(repo):
    for sig in (signal.SIGTERM,signal.SIGINT):
        signal.signal(sig,interrupted)
    try:
        main(repo)
    except BaseException as exc:
        if not state_file().exists():
            save(state_file(), dict(status="STOP", error=str(exc) or repr(exc), at=time.time()))
        import traceback
        traceback.print_exc()
        heartbeat("terminal", status="STOP", error=str(exc))
    publish = subprocess.run([sys.executable, "-u", str(HERE/"publish.py"), str(repo)], check=False)
    if publish.returncode:
        save(STATE/"publish-state.json", dict(status="STOP", exit=publish.returncode))
    terminal = json_read(state_file())
    return 0 if terminal["status"] == "complete" and publish.returncode == 0 else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("--probe", action="store_true")
    args = parser.parse_args()
    args.repo = args.repo.resolve()
    if args.probe:
        meta = preflight_metadata(args.repo)
        print(version_info(bwrap()))
        assert len(rpmdb(bwrap())) == 130
        print("130 frozen RPM headers matched. Prior rpmbuild argv differs only at profile macro.")
    else:
        STATE.mkdir(parents=True,exist_ok=True)
        with (STATE/"supervisor.lock").open("w") as own:
            fcntl.flock(own, fcntl.LOCK_EX | fcntl.LOCK_NB)
            sys.exit(launch(args.repo))
