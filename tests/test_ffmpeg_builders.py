import contextlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import urlsplit


class _FixtureServer(ThreadingHTTPServer):
    def __init__(self, assets):
        self.assets = assets
        self.requests = []
        self.request_lock = threading.Lock()
        super().__init__(("127.0.0.1", 0), _FixtureHandler)


class _FixtureHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        request_url = urlsplit(self.path)
        origin = self.headers.get("Origin")
        with self.server.request_lock:
            self.server.requests.append((self.path, origin))
        if request_url.path.startswith("/protected/") and origin != "https://fixture.invalid":
            self.send_error(403)
            return
        asset = self.server.assets.get(request_url.path)
        if asset is None:
            self.send_error(404)
            return
        with asset.open("rb") as source:
            self.send_response(200)
            content_type = "application/vnd.apple.mpegurl" if asset.suffix == ".m3u8" else "application/octet-stream"
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(asset.stat().st_size))
            self.end_headers()
            # A rejected HLS segment may be closed before its body is consumed.
            with contextlib.suppress(BrokenPipeError, ConnectionResetError):
                shutil.copyfileobj(source, self.wfile)

    def log_message(self, _format, *_args):
        return


class FFmpegBuilderRecordingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        binary = os.environ.get("FFMPEG_TEST_BIN") or shutil.which("ffmpeg")
        if not binary:
            raise unittest.SkipTest("Install FFmpeg or set FFMPEG_TEST_BIN to run recording regressions")
        cls.ffmpeg = shutil.which(binary) or str(Path(binary).resolve())
        cls.ffprobe = os.environ.get("FFPROBE_TEST_BIN") or str(
            Path(cls.ffmpeg).with_name("ffprobe" + Path(cls.ffmpeg).suffix)
        )
        cls.process_env = os.environ.copy()
        for name in (
            "http_proxy",
            "https_proxy",
            "all_proxy",
            "no_proxy",
            "HTTP_PROXY",
            "HTTPS_PROXY",
            "ALL_PROXY",
            "NO_PROXY",
            "FFREPORT",
        ):
            cls.process_env.pop(name, None)
        cls.temp_dir = tempfile.TemporaryDirectory(prefix="streamgit-ffmpeg-")
        cls.addClassCleanup(cls.temp_dir.cleanup)
        cls.root = Path(cls.temp_dir.name)

        # Import the real factory without executing app startup, installing UI
        # dependencies, or accessing the user's configuration and log folders.
        package_name = "_streamgit_ffmpeg_builders_regression"
        package_path = Path(__file__).resolve().parents[1] / "app" / "core" / "media" / "ffmpeg_builders"
        spec = importlib.util.spec_from_file_location(
            package_name, package_path / "__init__.py", submodule_search_locations=[str(package_path)]
        )
        cls.builders = importlib.util.module_from_spec(spec)
        sys.modules[package_name] = cls.builders
        cls.addClassCleanup(cls._unload_builders, package_name)
        spec.loader.exec_module(cls.builders)
        cls.base_module = importlib.import_module(package_name + ".base")

        version = cls._run([cls.ffmpeg, "-version"])
        assert version.returncode == 0, version.stderr
        print(f"\nFFmpeg recording regressions: {version.stdout.splitlines()[0]}")
        source = cls.root / "source.mp4"
        fixture = cls._run(
            [
                cls.ffmpeg,
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=64x48:rate=10",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=440:sample_rate=44100",
                "-t",
                "0.6",
                "-c:v",
                "libx264",
                "-threads",
                "1",
                "-preset",
                "ultrafast",
                "-g",
                "2",
                "-bf",
                "0",
                "-sc_threshold",
                "0",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-ac",
                "2",
                "-movflags",
                "+faststart",
                str(source),
            ]
        )
        assert fixture.returncode == 0, fixture.stderr
        hls_dir = cls.root / "hls"
        hls_dir.mkdir()
        playlist = hls_dir / "original.m3u8"
        hls_fixture = cls._run(
            [
                cls.ffmpeg,
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(source),
                "-map",
                "0",
                "-c",
                "copy",
                "-f",
                "hls",
                "-hls_time",
                "0.2",
                "-hls_playlist_type",
                "vod",
                "-hls_segment_type",
                "fmp4",
                "-hls_fmp4_init_filename",
                "init.m4s",
                "-hls_segment_filename",
                str(hls_dir / "part_%03d.m4v"),
                str(playlist),
            ],
            cwd=hls_dir,
        )
        assert hls_fixture.returncode == 0, hls_fixture.stderr
        cls.source = source
        cls.assets = {"/source.mp4": source, "/protected/source.mp4": source}
        original_manifest = playlist.read_text(encoding="utf-8")
        parts = sorted(hls_dir.glob("part_*.m4v"))
        for extension in ("m4v", "m4s", "avi"):
            manifest = hls_dir / f"{extension}.m3u8"
            manifest_lines = []
            for line in original_manifest.splitlines():
                if line.startswith("#EXT-X-MAP:"):
                    line = line.replace("init.m4s", "init.m4s?type=hls&filetype=.m4s")
                elif line and not line.startswith("#"):
                    line = line.replace(".m4v", f".{extension}") + f"?type=hls&filetype=.{extension}"
                manifest_lines.append(line)
            manifest.write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")
            for prefix in (f"/hls-{extension}", f"/protected/hls-{extension}"):
                cls.assets[f"{prefix}/playlist.m3u8"] = manifest
                cls.assets[f"{prefix}/init.m4s"] = hls_dir / "init.m4s"
                for part in parts:
                    cls.assets[f"{prefix}/{part.stem}.{extension}"] = part

        # extension_picky=0 must not silently replace the separate local-file
        # allowed_extensions security boundary with allowed_extensions=ALL.
        for part in parts:
            part.with_suffix(".bin").hardlink_to(part)
        cls.blocked_playlist = hls_dir / "blocked.m3u8"
        cls.blocked_playlist.write_text(original_manifest.replace(".m4v", ".bin"), encoding="utf-8")

        cls.server = _FixtureServer(cls.assets)
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, kwargs={"poll_interval": 0.05})
        cls.server_thread.start()
        cls.addClassCleanup(cls._stop_server)
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def _unload_builders(cls, package_name):
        for name in tuple(sys.modules):
            if name == package_name or name.startswith(package_name + "."):
                del sys.modules[name]

    @classmethod
    def _stop_server(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.server_thread.join()

    @classmethod
    def _run(cls, command, timeout=8, cwd=None):
        return subprocess.run(
            command,
            cwd=cwd or cls.root,
            env=cls.process_env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )

    def _record(self, output_dir, format_type, segment_record=False, **kwargs):
        output_dir.mkdir()
        suffix = f"_%03d.{format_type}" if segment_record else f".{format_type}"
        full_path = output_dir / ("#fixture_recording" + suffix)
        builder = self.builders.create_builder(
            format_type,
            record_url=kwargs.pop("record_url", self.base_url + "/source.mp4"),
            segment_record=segment_record,
            segment_time="0.35",
            full_path=str(full_path),
            **kwargs,
        )
        command = builder.build_command()
        command[0] = self.ffmpeg
        # These finite fixtures need no wall-clock pacing. Keep every other
        # generated option so input/output parsing and muxing remain exercised.
        command.remove("-re")
        result = self._run(command)
        return result, sorted(output_dir.iterdir())

    def _assert_recording(self, result, files, format_type, segment_record=False, expect_split=True):
        assert result.returncode == 0, result.stderr
        assert files, result.stderr
        if segment_record:
            if expect_split:
                assert len(files) >= 2, f"No segment split: {files}\n{result.stderr}"
            expected_names = [f"#fixture_recording_{index:03d}.{format_type}" for index in range(len(files))]
        else:
            expected_names = [f"#fixture_recording.{format_type}"]
        assert [file.name for file in files] == expected_names
        audio_codecs = {"mp3": "mp3", "wav": "pcm_s16le", "wma": "wmav2"}
        format_names = {
            "ts": "mpegts",
            "mkv": "matroska",
            "mp4": "mp4",
            "mov": "mov",
            "nut": "nut",
            "flv": "flv",
            "mp3": "mp3",
            "m4a": "m4a",
            "wav": "wav",
            "aac": "aac" if segment_record else "m4a",
            "wma": "asf",
        }
        is_video = format_type in ("ts", "mkv", "mp4", "mov", "nut", "flv")
        video_frames = 0
        audio_frames = 0
        for file in files:
            probe = self._run(
                [
                    self.ffprobe,
                    "-v",
                    "error",
                    "-count_frames",
                    "-show_entries",
                    "stream=codec_type,codec_name,width,height,nb_read_frames:format=format_name,duration",
                    "-of",
                    "json",
                    str(file),
                ]
            )
            assert probe.returncode == 0, probe.stderr
            media = json.loads(probe.stdout)
            assert format_names[format_type] in media["format"]["format_name"].split(","), media
            assert float(media["format"]["duration"]) > 0, media
            streams = media["streams"]
            assert {stream["codec_type"] for stream in streams} == ({"video", "audio"} if is_video else {"audio"})
            for stream in streams:
                frame_count = int(stream["nb_read_frames"])
                assert frame_count > 0, media
                if stream["codec_type"] == "video":
                    assert stream["codec_name"] == "h264", media
                    assert (stream["width"], stream["height"]) == (64, 48), media
                    video_frames += frame_count
                else:
                    assert stream["codec_name"] == audio_codecs.get(format_type, "aac"), media
                    audio_frames += frame_count
        assert audio_frames > 0
        if is_video:
            # Six known source frames must survive EOF and every segment split,
            # without replaying finite HTTP resources as if they were endless.
            assert video_frames == 6, f"Expected all six source frames, got {video_frames}"

    def test_factory_records_every_format_with_and_without_segmentation(self):
        formats = ("ts", "mp4", "mkv", "mov", "nut", "flv", "mp3", "m4a", "wav", "aac", "wma")
        with tempfile.TemporaryDirectory(dir=self.root, prefix="recording output 录制 ") as directory:
            for format_type in formats:
                for segment_record in (False, True):
                    with self.subTest(format_type=format_type, segment_record=segment_record):
                        result, files = self._record(
                            Path(directory) / f"{format_type}-{segment_record}", format_type, segment_record
                        )
                        self._assert_recording(result, files, format_type, segment_record)

    def test_headers_and_proxy_reach_the_http_input(self):
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            result, files = self._record(
                Path(directory) / "proxy",
                "mp4",
                record_url="http://streamgit-fixture.invalid/protected/source.mp4?next=playlist.m3u8",
                headers="origin:https://fixture.invalid",
                proxy=self.base_url,
                platform_key="chzzk",
            )
            self._assert_recording(result, files, "mp4")
            with self.server.request_lock:
                requests = tuple(self.server.requests)
            assert any(
                urlsplit(url).hostname == "streamgit-fixture.invalid" and origin == "https://fixture.invalid"
                for url, origin in requests
            ), requests

    def test_chzzk_non_hls_local_input_is_not_given_http_or_hls_options(self):
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            result, files = self._record(
                Path(directory) / "local",
                "ts",
                record_url=str(self.source),
                headers="origin:https://fixture.invalid",
                proxy="http://streamgit-fixture.invalid:1",
                platform_key="chzzk",
            )
            self._assert_recording(result, files, "ts")

    def test_chzzk_fmp4_m4v_and_m4s_hls_record_complete_media(self):
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            for extension, format_type, segment_record in (("m4v", "ts", False), ("m4s", "mkv", True)):
                with self.subTest(extension=extension):
                    result, files = self._record(
                        Path(directory) / extension,
                        format_type,
                        segment_record,
                        record_url=(
                            f"http://streamgit-fixture.invalid/protected/hls-{extension}/playlist.m3u8?fixture=hls"
                        ),
                        headers="origin:https://fixture.invalid",
                        proxy=self.base_url,
                        platform_key="chzzk",
                    )
                    self._assert_recording(result, files, format_type, segment_record)

    def test_older_ffmpeg_without_hls_option_omits_chzzk_override(self):
        base = self.base_module
        base._supports_hls_extension_picky.cache_clear()
        unsupported_help = subprocess.CompletedProcess(
            args=[self.ffmpeg, "-hide_banner", "-h", "demuxer=hls"],
            returncode=0,
            stdout="Demuxer hls [HLS demuxer]:\\n",
            stderr="",
        )
        try:
            with mock.patch.object(base.subprocess, "run", return_value=unsupported_help) as run:
                builder = self.builders.create_builder(
                    "ts",
                    record_url=self.base_url + "/hls-m4v/playlist.m3u8",
                    full_path=str(self.root / "legacy.ts"),
                    platform_key="chzzk",
                )
                command = builder.build_command()
            assert "-extension_picky" not in command
            run.assert_called_once()
        finally:
            base._supports_hls_extension_picky.cache_clear()

    def test_other_platform_keeps_hls_demuxer_extension_matching(self):
        base = self.base_module
        base._supports_hls_extension_picky.cache_clear()
        extension_picky = base._supports_hls_extension_picky(self.ffmpeg)
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            result, files = self._record(
                Path(directory) / "strict",
                "ts",
                record_url=self.base_url + "/hls-avi/playlist.m3u8",
                platform_key="twitch",
            )
            if extension_picky:
                assert result.returncode != 0, result.stderr
                assert "mismatches allowed extensions" in result.stderr, result.stderr
                assert not any(file.stat().st_size for file in files), files
            else:
                # Builds without extension_picky (such as upstream FFmpeg
                # 5.1.6) retain their previous HLS extension matching behavior.
                self._assert_recording(result, files, "ts")

    def test_chzzk_keeps_local_hls_allowed_extensions_boundary(self):
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            result, files = self._record(
                Path(directory) / "blocked",
                "ts",
                record_url=str(self.blocked_playlist),
                platform_key="chzzk",
            )
            assert result.returncode != 0, result.stderr
            assert "blocked for security reasons" in result.stderr, result.stderr
            assert not any(file.stat().st_size for file in files), files

    def test_http_missing_input_fails_without_recording_or_reconnecting(self):
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            result, files = self._record(
                Path(directory) / "missing",
                "ts",
                record_url=self.base_url + "/missing.m3u8",
            )
            assert result.returncode != 0, result.stderr
            assert "404" in result.stderr, result.stderr
            assert not any(file.stat().st_size for file in files), files

    def test_custom_bitrate_keeps_video_recording_and_segmentation(self):
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            for segment_record in (False, True):
                with self.subTest(segment_record=segment_record):
                    result, files = self._record(
                        Path(directory) / str(segment_record),
                        "mp4",
                        segment_record,
                        video_bitrate=160,
                    )
                    # Segment cuts remain keyframe-aligned; transcoding's
                    # default GOP is longer than this subsecond input.
                    self._assert_recording(result, files, "mp4", segment_record, expect_split=False)


if __name__ == "__main__":
    unittest.main()
