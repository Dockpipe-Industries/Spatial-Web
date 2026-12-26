"""Admission of the exact published native PipeBrowser SDK matrix."""
import json
from pathlib import Path
import re

REPOSITORY = "Dockpipe-Industries/dockpipe-packages"
PLATFORMS = {"linux-amd64", "linux-arm64", "darwin-amd64", "darwin-arm64", "windows-amd64"}
LOCK_PATH = Path(__file__).resolve().parent / "pipebrowser.lock.json"


def read_browser_identity(platform, path=LOCK_PATH):
    """Return one exact archive identity; reject malformed or incomplete matrices."""
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 64 << 10:
        raise ValueError("PipeBrowser requires a bounded regular native SDK lock")

    lock = json.loads(path.read_bytes())
    if (lock.get("schema") != 1 or lock.get("product") != "PipeBrowserSDK"
            or lock.get("version") != "0.2.0" or lock.get("qt_version") != "6.10.3"
            or lock.get("source_repository") != REPOSITORY
            or not re.fullmatch(r"[0-9a-f]{40}", lock.get("source_sha", ""))):
        raise ValueError("PipeBrowser requires an exact published native SDK identity")

    release = lock.get("release", {})
    expected_tag = "browser-sdk-0.2.0-staging." + lock["source_sha"]
    if release.get("repository") != REPOSITORY or release.get("tag") != expected_tag:
        raise ValueError("PipeBrowser requires the exact owning source release tag")

    platforms = lock.get("platforms", {})
    if not isinstance(platforms, dict) or set(platforms) != PLATFORMS or platform not in PLATFORMS:
        raise ValueError("PipeBrowser requires its complete native platform matrix")

    for identity, entry in platforms.items():
        artifact = entry.get("artifact", {})
        if (artifact.get("name") != "PipeBrowserSDK-0.2.0-" + identity + ".tar.gz"
                or not re.fullmatch(r"[0-9a-f]{64}", artifact.get("sha256", ""))
                or type(artifact.get("size_bytes")) is not int
                or not 0 < artifact["size_bytes"] <= 512 << 20):
            raise ValueError("PipeBrowser archive must bind its exact native platform")

    artifact = platforms[platform]["artifact"]
    return {
        "version": "0.2.0",
        "url": "https://github.com/" + REPOSITORY + "/releases/download/" + expected_tag + "/" + artifact["name"],
        "sha256": artifact["sha256"],
        "source_repository": REPOSITORY,
        "source_sha": lock["source_sha"],
    }
