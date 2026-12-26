#!/usr/bin/env python3
"""Expose the committed native PipeBrowser archive for a requested platform."""
import json
import os
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[2]
lock = json.loads((root / "release/pipebrowser.lock.json").read_text())
if (lock.get("schema") != 1 or lock.get("product") != "PipeBrowserSDK"
        or lock.get("version") != "0.2.0" or lock.get("qt_version") != "6.10.3"
        or lock.get("source_repository") != "Dockpipe-Industries/dockpipe-packages"
        or not re.fullmatch(r"[0-9a-f]{40}", lock.get("source_sha", ""))):
    raise ValueError("PipeBrowser requires an exact published native SDK identity")
release = lock["release"]
tag = release["tag"]
if (release["repository"] != lock["source_repository"]
        or not re.fullmatch(r"[A-Za-z0-9._-]+", tag) or lock["source_sha"] not in tag):
    raise ValueError("PipeBrowser release must bind the owning source revision")
artifact = lock["platforms"][sys.argv[1]]["artifact"]
if (not re.fullmatch(r"PipeBrowserSDK-0\.2\.0-[a-z0-9-]+\.tar\.gz", artifact["name"])
        or not re.fullmatch(r"[0-9a-f]{64}", artifact["sha256"])):
    raise ValueError("PipeBrowser archive identity is invalid")
url = "https://github.com/" + release["repository"] + "/releases/download/" + tag + "/" + artifact["name"]
with Path(os.environ["GITHUB_ENV"]).open("a") as output:
    output.write("PIPEBROWSER_URL=" + url + "\n")
    output.write("PIPEBROWSER_SHA256=" + artifact["sha256"] + "\n")
    sdk = str(Path(os.environ["RUNNER_TEMP"]) / "pipebrowser")
    prefixes = [sdk, os.environ.get("CMAKE_PREFIX_PATH", "")]
    output.write("CMAKE_PREFIX_PATH=" + os.pathsep.join(filter(None, prefixes)) + "\n")
