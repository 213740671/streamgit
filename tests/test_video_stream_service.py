import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class VideoPreviewPolicyTests(unittest.TestCase):
    def test_resource_policy_preserves_full_range_cached_and_error_responses(self):
        # Import the real API in a separate process with disposable application
        # data. Do not initialize the user's configuration or read their .env.
        script = """
import sys
from pathlib import Path
sys.argv[0] = str(Path.cwd() / "main.py")
from fastapi.testclient import TestClient
from app.api.video_stream_service import app

content = b"0123456789abcdef"
Path("video.mp4").write_bytes(content)
url = "/api/videos?filename=video.mp4"

for site, policy in ((None, "same-site"), ("same-site", "cross-origin"), ("cross-site", "same-site")):
    headers = {"Sec-Fetch-Site": site} if site else {}
    client = TestClient(app, headers=headers)

    def check_policy(response, status):
        assert response.status_code == status, (response.status_code, response.text)
        assert response.headers["cross-origin-resource-policy"] == policy
        assert "sec-fetch-site" in response.headers["vary"].lower()
        assert "access-control-allow-origin" not in response.headers

    full = client.get(url)
    check_policy(full, 200)
    assert full.content == content
    partial = client.get(url, headers={"Range": "bytes=2-5"})
    check_policy(partial, 206)
    assert partial.content == content[2:6]
    assert partial.headers["content-range"] == "bytes 2-5/16"
    assert partial.headers["content-length"] == "4"
    check_policy(client.get(url, headers={"If-None-Match": full.headers["etag"]}), 304)
    invalid_range = client.get(url, headers={"Range": "bytes=99-"})
    check_policy(invalid_range, 416)
    assert invalid_range.headers["content-range"] == "bytes */16"
    check_policy(client.get("/api/videos?filename=missing.mp4"), 404)
    check_policy(client.get("/api/videos?filename=video.mp4&subfolder=.."), 400)
    client.close()
"""
        with tempfile.TemporaryDirectory(prefix="streamgit-video-policy-") as directory:
            env = os.environ.copy()
            env.update(
                CUSTOM_VIDEO_ROOT_DIR=directory,
                PYTHON_DOTENV_DISABLED="1",
                PYTHONPATH=str(Path(__file__).resolve().parents[1]),
            )
            result = subprocess.run(
                [sys.executable, "-c", script],
                cwd=directory,
                env=env,
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
        assert result.returncode == 0, result.stdout + result.stderr


if __name__ == "__main__":
    unittest.main()
