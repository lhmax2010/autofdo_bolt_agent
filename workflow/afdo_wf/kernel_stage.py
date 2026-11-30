"""Run a kernel stage producer and retain its verified GBS build artifacts."""

import argparse
from pathlib import Path
import subprocess
import warnings

from .build_retention import (
    checked_path, close_build, gbs_tree, git_referenced_files, kernel_files,
    thin_archive_files, verify_external, verify_thin_layout,
)
from .common import json_load, require, save, sha256

VARIANTS = ("arm-rpi4", "arm-rpi4-rt")


def finish(workspace, tree, artifacts, acceptance, destination, receipt):
    artifact_root = checked_path(artifacts, workspace)
    acceptance = checked_path(acceptance, workspace)
    receipt = checked_path(receipt, workspace)
    require(not receipt.exists(), "retention receipt already exists")
    require(not any(path.is_relative_to(tree) for path in (artifact_root, acceptance, receipt)),
            "kernel acceptance and artifacts must be outside BUILD")
    binding = {"path": str(acceptance), "sha256": sha256(acceptance)}
    try:
        tree, _ = gbs_tree(tree, workspace)
        manifest = json_load(acceptance)
        require(manifest.get("status") == "complete" and manifest["build_tree"] == str(tree),
                "acceptance receipt does not identify a completed BUILD")
        variants = manifest["variants"]
        require(set(variants) == set(VARIANTS), "both kernel variants must be accepted")
        expected = {}
        choices = {}
        outputs = []
        for name, item in variants.items():
            output = checked_path(tree / item["output"], workspace)
            require(output.is_relative_to(tree) and output.name == name,
                    "invalid variant output directory")
            relative = output.relative_to(tree)
            outputs.append(relative)
            files = item["files"]
            require(files["vmlinux"]["sha256"] and files["vmlinux"]["build_id"],
                    "kernel vmlinux SHA and build ID are required")
            for path, identity in files.items():
                source = checked_path(output / path, workspace)
                require(source.is_relative_to(output), "variant artifact outside its output")
                expected[str(source.relative_to(tree))] = identity
                choices[str(source.relative_to(tree))] = [artifact_root / name / path]
        products = manifest.get("retained_products", {})
        require(products, "missing retained RPM/module/other product manifest")
        for path, digest in products.items():
            verify_external(workspace / path, digest, tree, workspace)

        references = git_referenced_files(tree, workspace)
        for path, digest in manifest.get("link_inputs", {}).items():
            source = checked_path(tree / path, workspace)
            require(source.is_relative_to(tree), "link input outside BUILD")
            references.add(source)
            expected[path] = {"sha256": digest}

        def selection(path, entries):
            return thin_archive_files(kernel_files(path, entries, outputs) | references, path, workspace)

        return close_build(workspace, tree, destination, receipt, selection, accepted=binding,
                           expected=expected, choices=choices,
                           cutoff_ns=acceptance.stat().st_mtime_ns, verify_archive=verify_thin_layout)
    except (KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError) as error:
        outcome = dict(status="warning", accepted=binding, deleted_bytes=0, files=[], error=str(error))
        save(receipt, outcome)
        warnings.warn("Kernel BUILD retention: " + str(error), stacklevel=2)
        return outcome


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--build-tree", type=Path, required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    parser.add_argument("--acceptance", type=Path, required=True)
    parser.add_argument("producer", nargs=argparse.REMAINDER, help="kernel stage command following --")
    args = parser.parse_args(argv)
    workspace = args.workspace.absolute()
    acceptance = checked_path(workspace / args.acceptance, workspace)
    artifacts = checked_path(workspace / args.artifacts, workspace)
    command = args.producer
    if command[:1] == ["--"]:
        command = command[1:]
    if not command or acceptance.exists():
        parser.error("supply the stage command and a fresh acceptance receipt")
    status = subprocess.run(command, cwd=workspace, check=False).returncode
    if status != 0:
        return status if status > 0 else 128 - status
    try:
        finish(workspace, workspace / args.build_tree, artifacts, acceptance,
               artifacts / "build-retained", artifacts / "build-retention.json")
    except Exception as error:
        warnings.warn("Kernel BUILD retention: " + str(error), stacklevel=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
