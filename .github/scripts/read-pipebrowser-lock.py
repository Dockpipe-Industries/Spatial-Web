#!/usr/bin/env python3
"""Expose the committed native PipeBrowser archive for a requested platform."""
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "release"))
from pipebrowser_dependency import read_browser_identity

identity = read_browser_identity(sys.argv[1])
with Path(os.environ["GITHUB_ENV"]).open("a") as output:
    output.write("PIPEBROWSER_URL=" + identity["url"] + "\n")
    output.write("PIPEBROWSER_SHA256=" + identity["sha256"] + "\n")
    sdk = str(Path(os.environ["RUNNER_TEMP"]) / "pipebrowser")
    prefixes = [sdk, os.environ.get("CMAKE_PREFIX_PATH", "")]
    output.write("CMAKE_PREFIX_PATH=" + os.pathsep.join(filter(None, prefixes)) + "\n")
