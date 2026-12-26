#!/usr/bin/env python3
"""Verify the pinned browser archive and publisher authority before extraction."""
import importlib.util
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "release"))
from pipebrowser_dependency import REPOSITORY, read_browser_identity


def verify_attestation(archive, source_sha):
    """Require the owning dev publisher workflow at the exact pinned source."""
    subprocess.run([
        "gh", "attestation", "verify", str(archive), "--repo", REPOSITORY,
        "--signer-workflow", REPOSITORY + "/.github/workflows/browser-sdk.yml",
        "--source-digest", source_sha, "--source-ref", "refs/heads/dev",
    ], check=True, timeout=120, stdout=sys.stderr, stderr=sys.stderr)


def fetch(platform, destination):
    identity = read_browser_identity(platform)
    specification = importlib.util.spec_from_file_location(
        "candidate_fetch", Path(__file__).with_name("fetch-candidate-sdk.py"))
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    module.fetch(identity["url"], identity["sha256"], destination,
        verifier=lambda archive: verify_attestation(archive, identity["source_sha"]))


if __name__ == "__main__":
    fetch(*sys.argv[1:])
