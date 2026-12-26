"""Offline release-admission and pre-extraction publisher verification cases."""
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipebrowser_dependency import PLATFORMS, REPOSITORY, read_browser_identity
from projection_dependencies import read_projection_lock
from test_publish_sdk import projection_lock_fixture


def native_fixture():
    source = "a" * 40
    return {
        "schema": 1, "product": "PipeBrowserSDK", "version": "0.2.0", "qt_version": "6.10.3",
        "source_repository": REPOSITORY, "source_sha": source,
        "release": {"repository": REPOSITORY, "tag": "browser-sdk-0.2.0-staging." + source},
        "platforms": {platform: {"artifact": {
            "name": "PipeBrowserSDK-0.2.0-" + platform + ".tar.gz",
            "sha256": "c" * 64, "size_bytes": 1024,
        }} for platform in PLATFORMS},
    }


def load_script(name):
    path = Path(__file__).resolve().parents[2] / ".github/scripts" / (name + ".py")
    specification = importlib.util.spec_from_file_location(name.replace("-", "_"), path)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


class BrowserAdmissionTests(unittest.TestCase):
    def test_exact_tag_and_platform_are_required(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "pipebrowser.lock.json"
            valid = native_fixture()
            path.write_text(json.dumps(valid))
            self.assertIn("linux-amd64.tar.gz", read_browser_identity("linux-amd64", path)["url"])
            for field, value in [
                ("tag", "arbitrary-" + "a" * 40),
                ("name", "PipeBrowserSDK-0.2.0-windows-amd64.tar.gz"),
            ]:
                changed = copy.deepcopy(valid)
                if field == "tag":
                    changed["release"][field] = value
                else:
                    changed["platforms"]["linux-amd64"]["artifact"][field] = value
                path.write_text(json.dumps(changed))
                with self.assertRaises(ValueError):
                    read_browser_identity("linux-amd64", path)

    def test_projection_browser_must_equal_native_matrix(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            native = directory / "pipebrowser.lock.json"
            native.write_text(json.dumps(native_fixture()))
            dependencies, _ = projection_lock_fixture()
            dependencies["PipeBrowser"] = read_browser_identity("linux-amd64", native)
            path = directory / "projection-dependencies.lock.json"
            lock = {"schema": 1, "qt_version": "6.10.3", "platform": "linux-amd64", "dependencies": dependencies}
            path.write_text(json.dumps(lock))
            read_projection_lock(path)
            for field in ["sha256", "url", "source_sha"]:
                changed = copy.deepcopy(lock)
                changed["dependencies"]["PipeBrowser"][field] = {
                    "sha256": "d" * 64,
                    "url": dependencies["PipeBrowser"]["url"].replace("linux-amd64", "linux-arm64"),
                    "source_sha": "b" * 40,
                }[field]
                path.write_text(json.dumps(changed))
                with self.subTest(field=field), self.assertRaises(ValueError):
                    read_projection_lock(path)

    def test_missing_browser_and_malformed_projection_fail_admission(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "projection-dependencies.lock.json"
            dependencies, _ = projection_lock_fixture()
            del dependencies["PipeBrowser"]
            lock = {"schema": 1, "qt_version": "6.10.3", "platform": "linux-amd64", "dependencies": dependencies}
            path.write_text(json.dumps(lock))
            with self.assertRaises(ValueError):
                read_projection_lock(path)
            lock["dependencies"]["ForgePipe"]["sha256"] = "invalid"
            path.write_text(json.dumps(lock))
            with self.assertRaises(ValueError) as caught:
                read_projection_lock(path)

    def test_attestation_requires_exact_publisher_and_source(self):
        module = load_script("fetch-pipebrowser-sdk")
        with patch.object(module.subprocess, "run") as run:
            module.verify_attestation(Path("archive.tar.gz"), "a" * 40)
            command = run.call_args.args[0]
            self.assertEqual(command[command.index("--source-ref") + 1], "refs/heads/dev")
            self.assertEqual(command[command.index("--source-digest") + 1], "a" * 40)
            self.assertEqual(command[command.index("--signer-workflow") + 1],
                REPOSITORY + "/.github/workflows/browser-sdk.yml")

    def test_projection_pack_produces_bound_metadata_after_relocation_proof(self):
        path = Path(__file__).resolve().parents[1] / "pack-sdk.py"
        specification = importlib.util.spec_from_file_location("projection_pack", path)
        module = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(module)
        dependencies, identity = projection_lock_fixture()
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            sdk = directory / "sdk"
            header = sdk / "include/SpatialWeb/Projection/SpatialWebBrowser.h"
            header.parent.mkdir(parents=True)
            header.write_text("// Installed projection fixture.\n")
            output = directory / "output"
            with patch.object(module, "read_projection_lock", return_value=(dependencies, identity)), \
                    patch.object(module, "compiler_identity", return_value={"id": "GNU", "version": "11.4.0"}), \
                    patch.object(module.subprocess, "run") as run:
                module.pack(sdk, output, "projection", "linux-amd64", "a" * 40, directory / "build")
            self.assertEqual(run.call_count, 3)
            metadata = json.loads((output / "sdk-release.json").read_text())
            self.assertEqual(metadata["dependencies"], dependencies)
            self.assertEqual(metadata["dependency_lock"], identity)
            archive = output / metadata["archive"]["name"]
            self.assertEqual(module.digest(archive), metadata["archive"]["sha256"])
            self.assertEqual(metadata["checks"][-1], "relocated-external-consumer-compile-link-run")

    def test_digest_and_attestation_failure_prevent_extraction(self):
        module = load_script("fetch-candidate-sdk")
        content = io.BytesIO()
        with tarfile.open(fileobj=content, mode="w:gz") as archive:
            info = tarfile.TarInfo("payload.txt")
            info.size = 4
            archive.addfile(info, io.BytesIO(b"test"))
        payload = content.getvalue()
        for invalid_digest in [True, False]:
            with self.subTest(invalid_digest=invalid_digest), tempfile.TemporaryDirectory() as temporary:
                destination = Path(temporary) / "sdk"
                digest = "a" * 64 if invalid_digest else hashlib.sha256(payload).hexdigest()
                with patch.object(module.urllib.request, "urlopen", return_value=io.BytesIO(payload)), \
                        patch.object(module.tarfile, "open") as extract:
                    def reject(archive):
                        raise subprocess.CalledProcessError(1, ["gh", "attestation", "verify"])

                    with self.assertRaises((SystemExit, subprocess.CalledProcessError)):
                        module.fetch("https://example.invalid/sdk.tar.gz", digest, str(destination), reject)
                    extract.assert_not_called()
                    self.assertFalse((destination / "payload.txt").exists())


if __name__ == "__main__":
    unittest.main()
