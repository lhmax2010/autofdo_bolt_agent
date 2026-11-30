"""Preserve accepted GBS evidence before reclaiming an exact BUILD directory."""

from collections import Counter
from pathlib import Path
import os
import re
import shutil
import stat
import subprocess
import tempfile
import time
import warnings

from .common import json_load, require, save, sha256
from .host_build import active_builds

KERNEL_REQUIRED = (
    "vmlinux", "System.map", ".config", "Module.symvers", "modules.order",
    "modules.builtin", "arch/arm/boot/zImage", "arch/arm/boot/Image",
)
KERNEL_MAPS = {"vmlinux.map", "link.map", "modules.builtin.modinfo"}
FFMPEG_NAMES = {".config", "config.mak", "config.log", "config.h", "config_components.h"}
KERNEL_DATA = (".dtb", ".dtbo", ".ko", ".ko.xz", ".ko.zst", ".gcno", ".gcda")
PROFILE_DATA = (".prof", ".profdata", ".profraw", ".extbinary")


def checked_path(path, workspace):
    """Check ancestors before dereferencing any member of the workspace."""
    path, workspace = Path(path), Path(workspace)
    require(path.is_absolute() and path.is_relative_to(workspace)
            and ".." not in path.parts, "path outside WORKDIR: " + str(path))
    for item in reversed((path, *path.parents)):
        if item.is_relative_to(workspace):
            require(not item.is_symlink(), "symlink path: " + str(item))
    return path


def gbs_tree(path, workspace):
    path = checked_path(path, workspace)
    parts = path.relative_to(workspace).parts
    require(parts.count("BUILD-ROOTS") == 1 and path.name == "BUILD", "not an exact GBS BUILD directory")
    i = parts.index("BUILD-ROOTS")
    require(i >= 2 and parts[i - 1] == "local" and len(parts) > i + 2
            and parts[i + 1].startswith("scratch.")
            and parts[i + 2:] == ("home", "abuild", "rpmbuild", "BUILD"),
            "unexpected GBS BUILD layout")
    scratch = workspace.joinpath(*parts[:i + 2])
    return path, scratch.parent.parent.parent


def check_mounts(path):
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        name = re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), line.split()[4])
        require(not Path(name).is_relative_to(path), "mount at or below " + str(path))


def check_git(path, workspace):
    for directory in path.parents:
        if not directory.is_relative_to(workspace):
            break
        if not (directory / ".git").exists():
            continue
        marker = checked_path(directory / ".git", workspace)
        if marker.is_file():
            label, _, name = marker.read_text().strip().partition(": ")
            require(label == "gitdir" and (directory / name).resolve().is_relative_to(workspace),
                    "Git metadata is outside WORKDIR")
        argv = ["git", "-C", str(directory), "ls-files", "-z", "--", str(path.relative_to(directory))]
        require(not subprocess.check_output(argv), "Git tracks files under " + str(path))


def check_processes(path, buildroot, proc=Path("/proc")):
    # The GBS command may run outside its chroot while holding the build root.
    for row in active_builds(proc):
        argv = row["argv"] or []
        require(str(buildroot) not in " ".join(argv)
                and not Path(row["cwd"] or "/").is_relative_to(buildroot),
                "active GBS process uses " + str(buildroot))
    lsof = subprocess.run(["lsof", "-nP", "-Fpn"], capture_output=True, text=True, timeout=60)
    require(lsof.returncode in (0, 1), "lsof failed: " + lsof.stderr.strip())
    for line in lsof.stdout.splitlines():
        if line.startswith("n/"):
            target = Path(line[1:].removesuffix(" (deleted)"))
            require(not target.is_relative_to(path), "open file or cwd: " + str(target))
    own = parent_pids(proc) | {os.getpid()}
    for process in proc.iterdir():
        if not process.name.isdecimal():
            continue
        try:
            args = (process / "cmdline").read_bytes().decode(errors="replace").split("\0")
        except OSError:
            args = []
        text = " ".join(args)
        if str(path) in text:
            require(int(process.name) in own,
                    "process argv refers to BUILD: " + str(process.name))
        descriptors = process / "fd"
        try:
            entries = tuple(descriptors.iterdir())
        except OSError:
            entries = ()
        for entry in (process / "cwd", process / "exe", *entries):
            try:
                target = Path(os.readlink(entry).removesuffix(" (deleted)"))
            except OSError:
                continue
            require(not target.is_relative_to(path), "process uses " + str(target))


def parent_pids(proc):
    parents = set()
    pid = os.getppid()
    while pid > 1:
        parents.add(pid)
        try:
            pid = int((proc / str(pid) / "stat").read_text().rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            break
    return parents


def tree_snapshot(path, cutoff_ns):
    def error(exc):
        raise exc

    records = {}
    device = path.stat().st_dev
    require(shutil.rmtree.avoids_symlink_attacks, "platform lacks symlink-safe tree removal")
    require(os.access(path.parent, os.W_OK | os.X_OK), "BUILD parent cannot be modified")
    for current, dirs, files in os.walk(path, followlinks=False, onerror=error):
        directory = Path(current)
        for item in (directory, *(directory / name for name in dirs + files)):
            s = item.lstat()
            require(item.name != ".git" and s.st_dev == device, "nested Git or filesystem boundary: " + str(item))
            require(max(s.st_mtime_ns, s.st_ctime_ns) <= cutoff_ns, "recent write: " + str(item))
            if stat.S_ISDIR(s.st_mode):
                require(s.st_uid == os.geteuid() and os.access(item, os.W_OK | os.X_OK),
                        "directory needs administrative privileges: " + str(item))
            records[item.relative_to(path).as_posix()] = (
                s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_blocks,
                s.st_nlink, s.st_mtime_ns, s.st_ctime_ns, s.st_uid,
            )
    return records


def unique_allocated(entries):
    counts = Counter((e[0], e[1]) for e in entries.values() if not stat.S_ISDIR(e[2]))
    sizes = {}
    directories = 0
    for device, inode, mode, _, blocks, links, *_ in entries.values():
        if stat.S_ISDIR(mode):
            directories += blocks * 512
        elif counts[device, inode] == links:
            sizes[device, inode] = blocks * 512
    return directories + sum(sizes.values())


def elf_identity(path):
    notes = subprocess.check_output(["readelf", "-nW", str(path)], text=True)
    ids = set(re.findall(r"Build ID:\s*([0-9a-fA-F]+)", notes))
    require(len(ids) == 1, "missing or ambiguous ELF build ID: " + str(path))
    return next(iter(ids)).lower()


def kernel_files(tree, entries, variants):
    required = {str(Path(output) / name) for output in variants for name in KERNEL_REQUIRED}
    require(required <= entries.keys(), "missing kernel retention members: " + ", ".join(sorted(required - entries.keys())))
    result = {tree / path for path in required}
    for relative, row in entries.items():
        if not stat.S_ISREG(row[2]):
            continue
        name = Path(relative).name
        if (name in KERNEL_MAPS or name.startswith("modules.builtin.")
                or name.endswith(KERNEL_DATA + PROFILE_DATA)
                or re.search(r"vmlinux.*(?:order|\.cmd|\.lds)$", name)
                or "symbol-order" in name):
            result.add(tree / relative)
    return result


def git_referenced_files(tree, workspace):
    """Resolve file paths found in committed text at the current and fetched tips."""
    prefix = str(tree.relative_to(workspace)) + "/"
    git = ["git", "-C", str(workspace)]
    tips = subprocess.check_output([*git, "for-each-ref", "--format=%(objectname)", "refs/remotes/origin"],
                                   text=True).splitlines()
    revisions = ["HEAD", *sorted(set(tips))]
    matches = subprocess.run([*git, "grep", "-I", "-h", "-F", "-e", prefix, *revisions, "--"],
                             capture_output=True, text=True, errors="replace", check=False)
    require(matches.returncode in (0, 1), "Git reference scan failed: " + matches.stderr.strip())
    references = set()
    for line in matches.stdout.splitlines():
        # Includes workspace-absolute and workspace-relative spellings. Ignore
        # directory names used as command working directories.
        for match in re.finditer(re.escape(prefix) + r"([^\s\"'<>|;,)]*)", line):
            path = checked_path(tree / match[1].rstrip("]:."), workspace)
            if path.is_file():
                references.add(path)
    return references


def workflow_files(tree, entries):
    return {
        tree / path for path, row in entries.items()
        if stat.S_ISREG(row[2]) and (
            Path(path).name in FFMPEG_NAMES
            or path.endswith(PROFILE_DATA + (".opt.yaml", ".opt.yml", ".map"))
        )
    }


def thin_archive_files(paths, tree, workspace):
    """Keep thin members in archive-relative layout for link replay."""
    result = set(paths)
    pending = list(paths)
    while pending:
        archive = pending.pop()
        if not archive.name.endswith(".a"):
            continue
        with checked_path(archive, workspace).open("rb") as stream:
            if stream.read(8) != b"!<thin>\n":
                continue
        listing = subprocess.check_output(["ar", "t", str(archive)], text=True)
        for name in listing.splitlines():
            member = Path(name)
            if not member.is_absolute():
                member = archive.parent / member
            require(member.is_relative_to(tree), "thin member outside BUILD: " + str(member))
            checked_path(member, workspace)
            if member not in result:
                result.add(member)
                pending.append(member)
    return result


def verify_thin_layout(files, workspace):
    retained = {workspace / item["source"]: workspace / item["retained"] for item in files}
    for source, archive in retained.items():
        if not archive.name.endswith(".a"):
            continue
        with archive.open("rb") as stream:
            if stream.read(8) != b"!<thin>\n":
                continue
        members = subprocess.check_output(["ar", "t", str(archive)], text=True).splitlines()
        for name in members:
            member = archive.parent / name
            relative = member.relative_to(archive.parent)
            require(retained.get(source.parent / relative) == member,
                    "thin archive member did not relocate: " + str(member))


def preserve_file(source, choices, workspace, expected):
    checked_path(source, workspace)
    require(source.is_file(), "referenced file missing: " + str(source))
    digest = sha256(source)
    require(not expected.get("sha256") or digest == expected["sha256"], "receipt SHA mismatch: " + str(source))
    build_id = None
    if source.name == "vmlinux" or expected.get("build_id"):
        build_id = elf_identity(source)
        require(not expected.get("build_id") or build_id == expected["build_id"],
                "receipt build ID mismatch: " + str(source))
        if source.name == "vmlinux":
            sections = subprocess.check_output(["readelf", "-SW", str(source)], text=True)
            require(re.search(r"\.(?:z?debug_info)\s", sections), "vmlinux lacks debug info: " + str(source))
    destination = None
    for candidate in choices:
        checked_path(candidate, workspace)
        if candidate.is_file() and candidate.stat().st_size == source.stat().st_size:
            if os.path.samestat(source.stat(), candidate.stat()) or sha256(candidate) == digest:
                destination = candidate
                break
    copied = 0
    if destination is None:
        destination = choices[-1]
        require(not destination.exists(), "archive destination conflict: " + str(destination))
        destination.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=".retain-", dir=destination.parent)
        os.close(fd)
        temp = Path(temporary)
        try:
            shutil.copy2(source, temp)
            require(sha256(temp) == digest, "copy SHA mismatch: " + str(source))
            with temp.open("rb") as stream:
                os.fsync(stream.fileno())
            os.link(temp, destination)
            copied = destination.stat().st_blocks * 512
            directory = os.open(destination.parent, os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        finally:
            temp.unlink(missing_ok=True)
    return dict(source=str(source.relative_to(workspace)), retained=str(destination.relative_to(workspace)),
                sha256=digest, build_id=build_id, expected=expected, copied_bytes=copied)


def close_build(workspace, tree, destination, receipt, selection, *, accepted,
                expected=None, choices=None, cutoff_ns=None, apply=True, verify_archive=None):
    """Run a nonfatal retention transaction after acceptance."""
    workspace = Path(workspace).resolve()
    receipt = checked_path(receipt, workspace)
    require(not receipt.is_relative_to(Path(tree)), "retention receipt is inside BUILD")
    outcome = dict(status="warning", accepted=accepted, build_tree=str(tree),
                   files=[], deleted_bytes=0, copied_bytes=0)
    try:
        tree, buildroot = gbs_tree(tree, workspace)
        destination = checked_path(destination, workspace)
        require(not destination.is_relative_to(tree) and not receipt.is_relative_to(tree),
                "archive must be outside BUILD")
        require(accepted, "missing accepted-stage receipt binding")
        cutoff_ns = time.time_ns() - 86400 * 10**9 if cutoff_ns is None else cutoff_ns
        check_mounts(tree)
        check_git(tree, workspace)
        check_processes(tree, buildroot)
        before = tree_snapshot(tree, cutoff_ns)
        selected = sorted(set(selection(tree, before)) | {tree / path for path in (expected or {})})
        require(selected, "empty retention set")
        for source in selected:
            require(source.is_relative_to(tree), "retention item outside BUILD")
            relative = source.relative_to(tree)
            locations = list((choices or {}).get(relative.as_posix(), ())) + [destination / relative]
            require(all(not candidate.is_relative_to(tree) for candidate in locations),
                    "retention destination is inside BUILD")
            result = preserve_file(source, locations, workspace, (expected or {}).get(relative.as_posix(), {}))
            outcome["files"].append(result)
            outcome["copied_bytes"] += result["copied_bytes"]
        if verify_archive:
            verify_archive(outcome["files"], workspace)
        require(tree_snapshot(tree, cutoff_ns) == before, "BUILD changed during retention")
        check_mounts(tree)
        check_git(tree, workspace)
        check_processes(tree, buildroot)
        outcome.update(status="prepared", reclaimable_bytes=unique_allocated(before))
        save(receipt, outcome)
        if apply:
            shutil.rmtree(tree)
            require(not tree.exists(), "BUILD removal was incomplete")
            outcome.update(status="deleted", deleted_bytes=outcome["reclaimable_bytes"])
    except (OSError, ValueError, subprocess.SubprocessError, RuntimeError) as error:
        outcome.update(status="warning", error=str(error))
        warnings.warn("BUILD retention: " + str(error), stacklevel=2)
    save(receipt, outcome)
    return outcome


def verify_external(path, expected, tree, workspace):
    path = checked_path(path, workspace)
    require(not path.is_relative_to(tree), "retained product still in BUILD: " + str(path))
    require(sha256(path) == expected, "retained product SHA mismatch: " + str(path))


def workflow_tree(variant, workspace):
    scratch = checked_path(variant["scratch"], workspace)
    tree, _ = gbs_tree(scratch / "home/abuild/rpmbuild/BUILD", workspace)
    source = checked_path(variant["build_source"], workspace)
    require(source.is_relative_to(tree), "build source does not belong to the variant BUILD")
    return tree


def workflow_retention(workspace, stage, out, store, detail):
    """Archive package build inputs after their final workflow consumer."""
    if stage not in ("build", "rebuild"):
        return
    warnings_recorded = []
    if stage == "build":
        variants = [detail]
        generation = detail.get("generation")
        if generation and generation.get("object_index"):
            variants.append(generation)
        elif generation:
            warnings_recorded.append(dict(variant="PGOGEN", status="warning",
                error=generation.get("object_index_warning", "PGOGEN attribution still needs BUILD")))
    else:
        variants = list(detail.get("variants", {}).values())
        if not variants:
            variants = [detail["base_repeat"], detail["candidate"]]
    acceptance = store.path(stage)
    binding = {"stage": stage, "path": str(acceptance), "sha256": sha256(acceptance)}
    manifests = []
    deleted_bytes = 0
    for variant in variants:
        name = variant["variant"]
        archive = out / "build-retention" / name
        receipt = archive / "receipt.json"
        try:
            tree = workflow_tree(variant, workspace)
            if not tree.exists():  # An earlier accepted cleanup has already reclaimed it.
                continue
            require(variant["rpms"] and variant["artifacts"], "missing retained RPM or ELF manifest")
            if name == "PGOGEN":
                lock = variant["object_index"]
                verify_external(lock["path"], lock["sha256"], tree, workspace)
                require(Path(lock["path"]).is_file() and json_load(lock["path"]),
                        "empty PGOGEN object index")
            for rpm in variant["rpms"]:
                verify_external(rpm["path"], rpm["sha256"], tree, workspace)
            for elf in variant["artifacts"].values():
                for path, digest in (("path", "sha256"), ("debug_path", "debug_sha256")):
                    verify_external(elf[path], elf[digest], tree, workspace)
                    require(elf_identity(elf[path]) == elf["build_id"], "retained ELF build ID mismatch")
            references = git_referenced_files(tree, workspace)
            bound = {Path(p) for p in json_load(acceptance)["outputs"] if Path(p).is_relative_to(tree)}
            require(not bound, "accepted receipt still requires a BUILD file at its original path")
            outcome = close_build(workspace, tree, archive / "artifacts", receipt,
                                  lambda path, entries: workflow_files(path, entries) | references,
                                  accepted=binding, cutoff_ns=acceptance.stat().st_mtime_ns)
            deleted_bytes += outcome["deleted_bytes"]
        except (KeyError, OSError, ValueError, subprocess.SubprocessError) as error:
            save(receipt, dict(status="warning", accepted=binding, files=[], deleted_bytes=0, error=str(error)))
            warnings.warn("BUILD retention: " + str(error), stacklevel=2)
        manifests.append(dict(variant=name, path=str(receipt), sha256=sha256(receipt)))
    save(out / "build-retention.json", dict(accepted=binding, manifests=manifests, deleted_bytes=deleted_bytes, warnings=warnings_recorded))
