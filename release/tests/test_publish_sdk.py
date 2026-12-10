import importlib.util
import json
import os
from pathlib import Path
import tempfile
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import unittest
from unittest.mock import patch


def projection_lock_fixture():
    dependencies = {}
    for product, repository in [("SpatialPipe", "SpatialPipe"), ("SpatialPipeScene", "SpatialPipe"), ("ForgePipe", "forgepipe")]:
        source_sha = "a" * 40 if product != "ForgePipe" else "b" * 40
        dependencies[product] = {
            "version": "0.1.0",
            "url": "https://github.com/Dockpipe-Industries/dockpipe/releases/download/sdk-" + source_sha + "/sdk.tar.gz",
            "sha256": "c" * 64,
            "source_repository": "Dockpipe-Industries/" + repository,
            "source_sha": source_sha,
        }
    return dependencies, {"name": "projection-dependencies.lock.json", "sha256": "d" * 64}


def load_publisher(name):
    path = Path(__file__).resolve().parents[1] / ("publish-" + name + "-sdk.py")
    specification = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    if name == "projection":
        # Producer guard tests remain offline and do not require Projection admission.
        module.read_projection_lock = projection_lock_fixture
    return module


class CandidatePublisherTests(unittest.TestCase):
    source_sha = "a" * 40

    def fixture(self, module, directory):
        for platform, stem in module.STEMS.items():
            archive = directory / (stem + ".tar.gz")
            archive.write_bytes(b"bounded-qualified-fixture")
            inventory = directory / ("sdk-files.json" if len(module.PLATFORMS) == 1 else stem + ".files.json")
            inventory.write_text('{"schema":1,"files":[]}')
            metadata = {
                "schema": 1,
                "product": "SpatialWebProjectionSDK" if len(module.PLATFORMS) == 1 else "SpatialWebBrowserSDK",
                "version": "0.1.0" if len(module.PLATFORMS) == 1 else "0.2.0",
                "platform": platform,
                "qt_version": "6.10.3",
                "source_repository": module.REPOSITORY,
                "source_sha": self.source_sha,
                "source_state": "committed-snapshot",
                "runtime_bundled": False,
                "compiler": {"id": "GNU", "version": "11.4.0"},
                "abi": {"cxx_standard": 17},
                "msvc_runtime": "dynamic-release-/MD" if platform == "windows-amd64" else None,
                "archive": {"name": archive.name, "size_bytes": archive.stat().st_size, "sha256": module.digest(archive)},
                "file_manifest": {"name": inventory.name, "sha256": module.digest(inventory)},
                "checks": ["sdk-component-install", "focused-browser-tests", "relocated-external-consumer-compile-link-run"],
            }
            if len(module.PLATFORMS) == 1:
                metadata["dependencies"], metadata["dependency_lock"] = module.read_projection_lock()
            (directory / ("sdk-release.json" if len(module.PLATFORMS) == 1 else stem + ".release.json")).write_text(json.dumps(metadata))

    def test_complete_binary_matrix_and_projection_acceptance(self):
        for variant in ["browser", "projection"]:
            module = load_publisher(variant)
            with tempfile.TemporaryDirectory() as temporary:
                directory = Path(temporary)
                self.fixture(module, directory)
                assets = module.validate(directory, self.source_sha)
                self.assertEqual(len(assets), len(module.PLATFORMS) * 3)
                with self.assertRaises(ValueError):
                    module.validate(directory, "b" * 40)
                archive = next(directory.glob("*.tar.gz"))
                archive.write_bytes(b"tampered")
                with self.assertRaises(ValueError):
                    module.validate(directory, self.source_sha)

    def test_projection_rejects_changed_transitive_dependency(self):
        module = load_publisher("projection")
        for field in ["sha256", "source_sha", "url"]:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as temporary:
                directory = Path(temporary)
                self.fixture(module, directory)
                receipt = directory / "sdk-release.json"
                metadata = json.loads(receipt.read_text())
                metadata["dependencies"]["SpatialPipeScene"][field] = "changed"
                receipt.write_text(json.dumps(metadata))
                with self.assertRaises(ValueError):
                    module.validate(directory, self.source_sha)
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            self.fixture(module, directory)
            receipt = directory / "sdk-release.json"
            metadata = json.loads(receipt.read_text())
            metadata["dependency_lock"]["sha256"] = "b" * 64
            receipt.write_text(json.dumps(metadata))
            with self.assertRaises(ValueError):
                module.validate(directory, self.source_sha)

    def test_projection_lock_rejects_missing_source_and_mismatched_runtime(self):
        from projection_dependencies import read_projection_lock
        dependencies, _ = projection_lock_fixture()
        for changed_field in ["source_sha", "sha256", "source_repository"]:
            with self.subTest(field=changed_field), tempfile.TemporaryDirectory() as temporary:
                lock = {"schema": 1, "qt_version": "6.10.3", "platform": "linux-amd64",
                    "dependencies": json.loads(json.dumps(dependencies))}
                lock["dependencies"]["SpatialPipeScene"][changed_field] = "invalid"
                path = Path(temporary) / "projection-dependencies.lock.json"
                path.write_text(json.dumps(lock))
                with self.assertRaises(ValueError):
                    read_projection_lock(path)

    def test_missing_platform_and_static_windows_runtime_rejected(self):
        module = load_publisher("browser")
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            self.fixture(module, directory)
            receipt = directory / (module.STEMS["windows-amd64"] + ".release.json")
            metadata = json.loads(receipt.read_text())
            metadata["msvc_runtime"] = "static-/MT"
            receipt.write_text(json.dumps(metadata))
            with self.assertRaises(ValueError):
                module.validate(directory, self.source_sha)
            receipt.unlink()
            with self.assertRaises(ValueError):
                module.validate(directory, self.source_sha)

    def test_browser_rejects_previous_abi_receipt(self):
        module = load_publisher("browser")
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            self.fixture(module, directory)
            self.assertIn("SpatialWebBrowserSDK-0.2.0-linux-amd64.tar.gz", module.ASSETS)
            receipt = directory / "SpatialWebBrowserSDK-0.2.0-linux-amd64.release.json"
            metadata = json.loads(receipt.read_text())
            metadata["version"] = "0.1.0"
            receipt.write_text(json.dumps(metadata))
            with self.assertRaises(ValueError):
                module.validate(directory, self.source_sha)

    def test_existing_assets_and_tag_never_replaced(self):
        module = load_publisher("browser")
        assets = {"sdk.tar.gz": {"size": 3, "digest": "sha256:" + "a" * 64}}
        release = {"tag_name": "candidate", "target_commitish": self.source_sha,
            "prerelease": True, "assets": [{"name": "sdk.tar.gz", "size": 4, "digest": "sha256:" + "b" * 64}]}
        with self.assertRaises(ValueError):
            module.verify_release(release, "candidate", self.source_sha, assets)
        with self.assertRaises(ValueError):
            module.verify_tag({"target": {"__typename": "Commit", "oid": "b" * 40}}, self.source_sha)

    def test_wrong_dispatch_has_no_network_or_mutation(self):
        module = load_publisher("browser")
        with patch.dict(os.environ, {"GITHUB_EVENT_NAME": "pull_request"}, clear=True), patch.object(module, "run") as run:
            with self.assertRaises(ValueError):
                module.publish(Path("unused"))
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
