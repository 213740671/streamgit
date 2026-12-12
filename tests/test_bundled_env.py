import asyncio
import importlib.util
import os
import plistlib
import shutil
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import ModuleType
from unittest.mock import AsyncMock, patch

import flet_desktop
import flet_desktop.version

# Load the launcher without importing app, which initializes persistent user data.
_spec = importlib.util.spec_from_file_location(
    "streamgit_bundled_env",
    Path(__file__).resolve().parents[1] / "app" / "core" / "runtime" / "bundled_env.py",
)
bundled_env = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bundled_env)


class BundledClientCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="streamgit-bundled-client-")
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.home = self.root / "home"
        self.package = self.root / "_internal" / "flet_desktop" / "app"
        self.package.mkdir(parents=True)
        self.version = flet_desktop.version.version
        self.enterContext(patch.object(sys, "frozen", True, create=True))
        self.enterContext(patch.object(sys, "_MEIPASS", str(self.root / "_internal"), create=True))
        self.enterContext(patch.object(bundled_env.platform, "system", return_value="Windows"))
        self.enterContext(patch.object(Path, "home", return_value=self.home))
        self.enterContext(patch.object(flet_desktop, "get_package_bin_dir", return_value=str(self.package)))
        self.enterContext(patch.object(flet_desktop, "get_artifact_filename", return_value="flet-windows.zip"))
        self.enterContext(
            patch.dict(
                os.environ,
                {
                    "FLET_DESKTOP_FLAVOR": "full",
                    "FLET_VIEW_PATH": "",
                    # Any unintended runtime download must fail locally, never reach the network.
                    "FLET_CLIENT_URL": (self.root / "no-download.zip").as_uri(),
                },
            )
        )

    def write_client_archive(self, files):
        with zipfile.ZipFile(self.package / "flet-windows.zip", "w") as archive:
            for name, content in files.items():
                archive.writestr(name, content)

    def write_stale_client(self, version, content):
        client = self.home / ".flet" / "client" / f"flet-desktop-full-{version}" / "flet"
        client.mkdir(parents=True)
        client.joinpath("flet.exe").write_bytes(content)
        return client

    def test_bundled_archive_overrides_old_and_unbundled_clients(self):
        old_client = self.write_stale_client("0.85.3", b"old client")
        unbundled_client = self.write_stale_client(self.version, b"unbundled client")
        self.write_client_archive({"flet/flet.exe": b"packaged current client"})
        os.environ["FLET_VIEW_PATH"] = str(old_client)

        bundled_env.setup_bundled_flet_view()

        selected = Path(os.environ["FLET_VIEW_PATH"])
        assert selected.joinpath("flet.exe").read_bytes() == b"packaged current client"
        assert selected.parent.parent == self.home / ".flet" / "client"
        assert selected.parent.name.startswith(f"flet-desktop-full-{self.version}-")
        assert old_client.joinpath("flet.exe").read_bytes() == b"old client"
        assert unbundled_client.joinpath("flet.exe").read_bytes() == b"unbundled client"

    def test_missing_archive_cannot_launch_an_inherited_client(self):
        old_client = self.write_stale_client("0.85.3", b"old client")
        os.environ["FLET_VIEW_PATH"] = str(old_client)

        try:
            bundled_env.setup_bundled_flet_view()
        except FileNotFoundError as exc:
            message = str(exc)
        else:
            raise AssertionError("An inherited client must not replace the missing bundled archive")
        assert "Bundled Flet desktop archive not found" in message

    def test_archive_without_executable_is_rejected(self):
        old_client = self.write_stale_client("0.85.3", b"old client")
        os.environ["FLET_VIEW_PATH"] = str(old_client)
        self.write_client_archive({"flet/data/placeholder": b"incomplete client"})

        try:
            bundled_env.setup_bundled_flet_view()
        except FileNotFoundError as exc:
            message = str(exc)
        else:
            raise AssertionError("An incomplete bundled archive must not launch an inherited client")
        assert "Bundled Flet desktop executable not found" in message

    def test_macos_bundle_cannot_reuse_a_different_client_with_the_same_sdk_version(self):
        source = self.root / "source" / "Flet.app"
        contents = source / "Contents"
        contents.joinpath("MacOS").mkdir(parents=True)
        contents.joinpath("MacOS", "flet").write_bytes(b"packaged current client")
        contents.joinpath("Resources").mkdir()
        contents.joinpath("Resources", "AppIcon.icns").write_bytes(b"original icon")
        framework = contents / "Frameworks" / "Example.framework"
        versioned_framework = framework / "Versions" / "A"
        versioned_framework.mkdir(parents=True)
        versioned_framework.joinpath("Example").write_bytes(b"framework binary")
        symlinks_supported = False
        if os.name != "nt":
            try:
                (framework / "Versions" / "Current").symlink_to("A")
                (framework / "Example").symlink_to("Versions/Current/Example")
                symlinks_supported = True
            except OSError:
                shutil.rmtree(framework)
        with contents.joinpath("Info.plist").open("wb") as file:
            plistlib.dump(
                {
                    "CFBundleExecutable": "flet",
                    "CFBundleIdentifier": "dev.flet",
                    "CFBundleName": "Flet",
                    "CFBundleIconName": "AppIcon",
                },
                file,
            )
        with tarfile.open(self.package / "flet-macos.tar.gz", "w:gz") as archive:
            archive.add(source, arcname=source.name)

        runtime_paths = ModuleType("app.core.runtime.paths")
        runtime_paths.user_data_dir = self.root / "user-data"
        runtime_paths.resource_dir = self.root / "resources"
        app_package = ModuleType("app")
        app_package.__path__ = []
        core_package = ModuleType("app.core")
        core_package.__path__ = []
        runtime_package = ModuleType("app.core.runtime")
        runtime_package.__path__ = []
        app_package.core = core_package
        core_package.runtime = runtime_package
        runtime_package.paths = runtime_paths
        icon = runtime_paths.resource_dir / "assets" / "icons" / "Appicon.icns"
        icon.parent.mkdir(parents=True)
        icon.write_bytes(b"streamgit icon")
        stale = runtime_paths.user_data_dir / "flet_client" / self.version / "streamgit Flet.app"
        shutil.copytree(source, stale)
        stale.joinpath("Contents", "MacOS", "flet").write_bytes(b"wrong client")
        os.environ["FLET_VIEW_PATH"] = str(stale.parent)
        self.enterContext(patch.object(flet_desktop, "open_flet_view", flet_desktop.open_flet_view))
        self.enterContext(patch.object(flet_desktop, "open_flet_view_async", flet_desktop.open_flet_view_async))

        with (
            patch.object(bundled_env.platform, "system", return_value="Darwin"),
            patch.object(flet_desktop, "get_artifact_filename", return_value="flet-macos.tar.gz"),
            patch.dict(
                sys.modules,
                {
                    "app": app_package,
                    "app.core": core_package,
                    "app.core.runtime": runtime_package,
                    "app.core.runtime.paths": runtime_paths,
                },
            ),
            patch.object(shutil, "which", return_value=None),
            patch("subprocess.Popen") as launch,
        ):
            bundled_env.setup_bundled_flet_view()
            bundled_env.patch_macos_flet_launcher()
            flet_desktop.open_flet_view("tcp://127.0.0.1:8550", None, True)
            sync_executable = Path(launch.call_args.args[0][0])
            with patch("asyncio.create_subprocess_exec", new_callable=AsyncMock) as async_launch:
                process, pid_file = asyncio.run(flet_desktop.open_flet_view_async("tcp://127.0.0.1:8550", None, True))
                assert process is async_launch.return_value
                assert Path(async_launch.await_args.args[0]) == sync_executable
                assert async_launch.await_args.args[1] == "tcp://127.0.0.1:8550"
                assert isinstance(pid_file, str)

        executable = sync_executable
        target = executable.parents[2]
        assert executable.read_bytes() == b"packaged current client"
        if symlinks_supported:
            framework = target / "Contents" / "Frameworks" / "Example.framework"
            assert (framework / "Example").is_symlink()
            assert (framework / "Versions" / "Current").is_symlink()
        assert target.name == "streamgit Flet.app"
        assert target.parent.parent == runtime_paths.user_data_dir / "flet_client"
        assert target.parent.name.startswith(f"flet-desktop-full-{self.version}-")
        assert stale.joinpath("Contents", "MacOS", "flet").read_bytes() == b"wrong client"
        assert target.joinpath("Contents", "Resources", "AppIcon.icns").read_bytes() == b"streamgit icon"
        with target.joinpath("Contents", "Info.plist").open("rb") as file:
            identity = plistlib.load(file)
        assert identity["CFBundleIdentifier"] == "io.github.213740671.streamgit.flet"
        assert identity["CFBundleName"] == "streamgit"
        assert "CFBundleIconName" not in identity
        cached_source = self.home / ".flet" / "client" / target.parent.name / "Flet.app"
        assert cached_source.joinpath("Contents", "Resources", "AppIcon.icns").read_bytes() == b"original icon"


if __name__ == "__main__":
    unittest.main()
