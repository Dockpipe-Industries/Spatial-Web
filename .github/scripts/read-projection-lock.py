#!/usr/bin/env python3
"""Admit public, immutable dependency URLs only after the owner commits their lock."""
import argparse
import os
from pathlib import Path


import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "release"))
from projection_dependencies import read_projection_lock


def read_lock(path):
    dependencies, _ = read_projection_lock(path)
    environment = {}
    for product, prefix in [("PipeBrowser", "PIPEBROWSER"), ("SpatialPipe", "SPATIALPIPE"), ("SpatialPipeScene", "SCENE"), ("ForgePipe", "FORGEPIPE")]:
        environment[prefix + "_URL"] = dependencies[product]["url"]
        environment[prefix + "_SHA256"] = dependencies[product]["sha256"]
    return environment


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args()
    path = Path(__file__).resolve().parents[2] / "release/projection-dependencies.lock.json"
    environment = read_lock(path)
    if arguments.check:
        with Path(os.environ["GITHUB_OUTPUT"]).open("a") as output:
            output.write("ready=true\n")
    else:
        with Path(os.environ["GITHUB_ENV"]).open("a") as output:
            for key, value in environment.items():
                output.write(key + "=" + value + "\n")
