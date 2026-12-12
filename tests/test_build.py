import argparse
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import build


class FletArchiveCompatibilityTests(unittest.TestCase):
    def test_pyinstaller_collects_flet_web_static_runtime(self):
        args = argparse.Namespace(
            bundle_ffmpeg=False,
            bundle_node=False,
            clean=False,
            target_arch=None,
        )

        command = build.pyinstaller_command(args, "windows")

        collect_data_index = command.index("--collect-data")
        assert command[collect_data_index + 1] == "streamget"
        assert command[collect_data_index + 2 : collect_data_index + 4] == ["--collect-data", "flet_web"]
        assert "flet_video" not in command

    def test_upgrade_ignores_unversioned_and_other_version_clients(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            name = "flet-windows.zip"
            root.joinpath(name).write_bytes(b"legacy client")
            root.joinpath("windows").mkdir()
            root.joinpath("windows", name).write_bytes(b"old platform cache")

            def download(url, destination):
                version = url.split("/download/v", 1)[1].split("/", 1)[0]
                Path(destination).write_bytes(version.encode())

            with (
                patch.object(build, "FLET_ARCHIVE_DIR", root),
                patch.object(build, "get_flet_version", return_value="0.85.3") as version,
                patch.object(build.urllib.request, "urlretrieve", side_effect=download),
            ):
                old = build.prepare_flet_archive("windows", False)
                version.return_value = "1.0.5"
                current = build.prepare_flet_archive("windows", False)
                assert current.joinpath(name).read_bytes() == b"1.0.5"
                assert old.joinpath(name).read_bytes() == b"0.85.3"
                assert root.joinpath("windows", name).read_bytes() == b"old platform cache"
                assert root.joinpath(name).read_bytes() == b"legacy client"

    def test_refresh_replaces_only_current_version_archive(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            old = root / "macos" / "0.85.3" / "flet-macos.tar.gz"
            old.parent.mkdir(parents=True)
            old.write_bytes(b"old client")
            current = root / "macos" / "1.0.5" / "flet-macos.tar.gz"
            current.parent.mkdir(parents=True)
            current.write_bytes(b"stale current client")

            def download(_url, destination):
                Path(destination).write_bytes(b"refreshed client")

            with (
                patch.object(build, "FLET_ARCHIVE_DIR", root),
                patch.object(build, "get_flet_version", return_value="1.0.5"),
                patch.object(build.urllib.request, "urlretrieve", side_effect=download),
            ):
                build.prepare_flet_archive("macos", True)
                assert current.read_bytes() == b"refreshed client"
                assert old.read_bytes() == b"old client"


if __name__ == "__main__":
    unittest.main()
