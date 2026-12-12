<div align="center">
  <img src="./assets/images/logo.svg" alt="streamgit" />
  <h1>streamgit</h1>
</div>
<p align="center">
  <img alt="Python requirement" src="https://img.shields.io/badge/python-3.11%2B-blue.svg">
</p>
<div align="center">
  English / <a href="./README.md">Chinese</a>
</div><br>



> Modification notice: streamgit contributors modified this document to update project branding, repository links, and run/build instructions.

streamgit is a multi-platform live stream recording client based on [StreamCap](https://github.com/ihmily/StreamCap), using FFmpeg and StreamGet. It supports batch recording, loop monitoring, scheduled monitoring, and automatic transcoding. Its initial development version is `0.1.0`; no release has been published.

The original project was developed by Hmily and the upstream contributors under [Apache-2.0](./LICENSE). This project retains the original copyright, license, and contributor attribution.

## ✨Features

- **Runtime Modes**: Desktop mode on Windows/macOS and Web mode; use Web mode on Linux.
- **Loop Monitoring**: Real-time monitoring of live stream status. Recording starts immediately when a stream goes live.
- **Scheduled Tasks**: Checks live stream status within a set time range.
- **Multiple Output Formats**: Supports ts, flv, mkv, mov, mp4, mp3, m4a, and other formats.
- **Automatic Transcoding**: Automatically transcodes recorded files to mp4 format after recording.
- **Message Push**: Supports live stream status push notifications to keep you informed of live status.

## 📸Recording Interface

The image below is a retained **upstream StreamCap reference screenshot**, illustrating the interface and recording workflow. It is not a screenshot of the newly branded streamgit app.

![Upstream StreamCap reference interface](./assets/images/example02.jpg)

## 🛠️Quick Start

### 1. Releases and Local Builds

This initial setup does not publish prebuilt programs. Run from source as described below, or follow the [packaging guide](./docs/packaging_en.md) to build locally:

- **Windows**: The entry point is `dist/streamgit/streamgit.exe`. Keep the complete `streamgit` directory, including `_internal`, when running it.
- **macOS**: The build output is `dist/streamgit.app`.

Successful packaging workflow runs use the Actions artifact names `streamgit-windows` and `streamgit-macos`; these are separate from formal releases. Any future releases will be listed at [streamgit Releases](https://github.com/213740671/streamgit/releases). That destination does not imply that installers are currently available.

### 2. Running from Source Code

Install **Python 3.11** or later, satisfying the Python requirements in [pyproject.toml](./pyproject.toml) and the selected dependencies. Python 3.10 users must upgrade Python and recreate their virtual environment first.

1.**Clone the Project Code**:

```bash
git clone https://github.com/213740671/streamgit.git
cd streamgit
```

2.**Install Dependencies**:

Choose one dependency set for your runtime mode (both already include `streamget`):

The dependency baseline is Flet / flet-video **1.0.5**, the **FastAPI 0.163.2 series**, and a security-patched Starlette. Flet 1.0.5 fixes Web startup failures caused by forwarding the removed `openapi_prefix` argument. Install the complete dependency set instead of downgrading FastAPI separately. The FastAPI security fix raises the minimum Python version to 3.11.

```bash
# For desktop
python -m pip install -r requirements.txt

# Or for web
python -m pip install -r requirements-web.txt
```

3.**Configure the Runtime Environment**：

Copy the `.env.example` sample configuration file to `.env` (in Windows PowerShell, use `Copy-Item .env.example .env`):

```bash
cp .env.example .env
```

4.**Run the Program**:

On Windows and macOS, the program runs as a desktop application by default. Use the following command to start the program:

```bash
python main.py
```

On Linux, please run in web mode. Modify the `.env` file and change the value of `PLATFORM` to `web` to run in web mode.

Alternatively, you can start it without modifying the configuration file by using the following command:

```bash
python main.py --web
```

After successful startup, access it via `http://127.0.0.1:6006`. Host and port options are documented in the local [`.env.example`](./.env.example); recording, cookie, notification, and secure login options are available in the app's Settings page.

If the program prompts that FFmpeg is missing, please visit the FFmpeg official download page [Download FFmpeg](https://ffmpeg.org/download.html) to download the precompiled FFmpeg executable files and configure the environment variables.

Short recordings and segmentation have been verified with FFmpeg **8.0.1 and 9.1**. The CHZZK extension compatibility option applies only to HLS input URLs whose path ends in `.m3u8`. Older builds must include `extension_picky` (for example, the 5.1.7 security backport; 5.1.6 lacks it). Other older builds and authorized live rooms have not been verified. Do not set `allowed_extensions=ALL` globally.

Web file preview requires `python -m app.api.video_stream_service` and `VIDEO_API_EXTERNAL_URL`. Use the same scheme and site as the Web UI; a different port is supported. Use a same-origin reverse proxy for cross-site deployments. The API defaults to `CORP: same-site`; cross-port IP playback is allowed only when the browser sends the script-forbidden `Sec-Fetch-Site: same-site` header, with cache variation on that header. It does not allow every origin. The video API has no login authentication, and Web login does not protect recordings on the other port. Do not expose it directly to the Internet; enforce authentication at the reverse proxy.

## 🐋Docker Running

No Python environment is required on your local machine. Before running the commands, ensure that you have installed [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/install/).

1.**Quick Start**

Prepare `.env` in the project root and run the following command. Compose builds the current checkout locally as `streamgit:local`; it does not depend on the upstream Docker Hub image:

```bash
docker compose up --build
```

Add `-d` to run in the background. The default timezone is `Asia/Shanghai` and can be changed in `.env`. The default Web address is `http://127.0.0.1:6006`; see [docker-compose.yml](./docker-compose.yml) for port mappings and data mounts.

2.**Stop Container Instances**:

```bash
docker compose stop
```

3.**Build the Image Separately (Optional)**:

To build the current checkout without Compose:

```bash
docker build -t streamgit:local .
```

The optional publication destination is `ghcr.io/213740671/streamgit`. Use it only after this repository's image publication workflow succeeds and the required image tag actually exists; this initial setup does not guarantee a published image. The default Compose configuration always uses the local build.

## 😺 Platforms and URL Examples

Platform adapters are provided by `streamget`. The inherited platform list and URL formats below are reference examples, not a fresh verification of every site's current availability. Site changes, cookies, network conditions, and dependency versions can affect recording.

**Domestic Platform Examples**:
Douyin, Kuaishou, Huya, Douyu, Bilibili, RedNote, YY, Inke, Acfun, Blued, JD, Taobao, ...

**International Platform Examples**:
TikTok, Twitch, PandTV, Soop, Twitcasting, CHZZK, Shopee, YouTube, LiveMe, Flextv, Popkontv, Bigo, ...

**Example URLs**:  

If no specific note is provided, the live stream room URL is used for recording by default.

```
Douyin:
https://live.douyin.com/745964462470 (live page link from web)
https://v.douyin.com/iQFeBnt/ (live page link from app )
https://live.douyin.com/yall1102 (Link+unique ID, support recording VR live)
https://v.douyin.com/CeiU5cbX  (Anchor's homepage URL)
https://www.douyin.com/user/MS4wLjABAAAA3kr2yA4aRD-sjf9cx8xkOH8Di3RjktpKcAvqIetpsF0 (Anchor's homepage URL from web)

TikTok:
https://www.tiktok.com/@pearlgaga88/live

Kuaishou:
https://live.kuaishou.com/u/yall1102

Huya:
https://www.huya.com/52333

Douyu:
https://www.douyu.com/3637778?dyshid=
https://www.douyu.com/topic/wzDBLS6?rid=4921614&dyshid=

YY:
https://www.yy.com/22490906/22490906

BiliBili:
https://live.bilibili.com/320

ReadNote:
(One-time use URLs, not supported for loop monitoring)
http://xhslink.com/xpJpfM

Bigo:
https://www.bigo.tv/cn/716418802

Blued:
https://app.blued.cn/live?id=Mp6G2R

SOOP:
https://play.sooplive.com/yoomingseo/293945591

Netease CC:
https://cc.163.com/583946984

Qiandurebo:
https://qiandurebo.com/web/video.php?roomnumber=33333

PandaTV:
https://www.pandalive.co.kr/live/play/bara0109

MaoerFM:
https://fm.missevan.com/live/868895007

Look Live:
https://look.163.com/live?id=65108820&position=3

WinkTV:
https://www.winktv.co.kr/live/play/anjer1004

FlexTV:
https://www.flextv.co.kr/channels/593127/live

PopkonTV:
https://www.popkontv.com/live/view?castId=wjfal007&partnerCode=P-00117
https://www.popkontv.com/channel/notices?mcid=wjfal007&mcPartnerCode=P-00117

TwitCasting:
https://twitcasting.tv/c:uonq

Baidu Live:
https://live.baidu.com/m/media/pclive/pchome/live.html?room_id=9175031377&tab_category

Weibo Live:
https://weibo.com/l/wblive/p/show/1022:2321325026370190442592

Kugou Live:
https://fanxing2.kugou.com/50428671?refer=2177&sourceFrom=

TwitchTV:
https://www.twitch.tv/gamerbee

LiveMe:
https://www.liveme.com/zh/v/17141543493018047815/index.html

Huajiao Live:
(One-time use URLs, not supported for loop monitoring)
https://www.huajiao.com/l/345096174

ShowRoom:
https://www.showroom-live.com/room/profile?room_id=480206  (Anchor's homepage URL)

Acfun:
https://live.acfun.cn/live/179922

Inke:
https://www.inke.cn/liveroom/index.html?uid=22954469&id=1720860391070904

Yinbo:
https://live.ybw1666.com/800002949

Zhihu:
https://www.zhihu.com/theater/10687?drama_id=2037464603865642996  (Live Page link)

CHZZK:
https://chzzk.naver.com/live/458f6ec20b034f49e0fc6d03921646d2

Haixiu Live:
https://www.haixiutv.com/6095106

VVXqiu:
https://h5webcdn-pro.vvxqiu.com//activity/videoShare/videoShare.html?h5Server=https://h5p.vvxqiu.com&roomId=LP115924473&platformId=vvstar

17Live:
https://17.live/en/live/6302408

Lang Live:
https://www.lang.live/en-US/room/3349463

PiaoPiao Live:
https://m.pp.weimipopo.com/live/preview.html?uid=91648673&anchorUid=91625862&app=plpl

Six Room Live:
https://v.6.cn/634435

Lehai Live:
https://www.lehaitv.com/8059096

Catshow Live:
https://h.catshow168.com/live/preview.html?uid=19066357&anchorUid=18895331

Shopee:
https://sg.shp.ee/GmpXeuf?uid=1006401066&session=802458

Youtube:
(Requires configuring cookies)
https://www.youtube.com/watch?v=cS6zS5hi1w0

Taobao:
https://tbzb.taobao.com/live?liveSource=pc_live.discovery&liveId=563820798126 (One time address，not support loop monitoring)

JD:
https://3.cn/28MLBy-E

Faceit:
https://www.faceit.com/zh/players/Compl1/stream

Lianjie:
https://show.lailianjie.com/10000258

Migu:
https://www.miguvideo.com/p/live/120000541321

Laixiu:
https://www.imkktv.com/h5/share/video.html?uid=1845195&roomId=1710496

Picarto:
https://www.picarto.tv/cuteavalanche

Xindongrebo：
https://xcqrkj.com/web/video.php?roomnumber=10394232
```

## 📖Documentation

- [Runtime configuration example](./.env.example)
- [Local packaging guide](./docs/packaging_en.md)
- [Upstream issue backlog and repair plan (Chinese)](./docs/issue-backlog.md): track reproduction, fixes, verification, and releases by stable task ID.
- [Upstream StreamCap Wiki (reference only)](https://github.com/ihmily/StreamCap/wiki): useful for inherited features, but project names, paths, and version details may differ from streamgit.

## ❤️Contributors

New streamgit contributions can be reviewed in [this repository's commit history](https://github.com/213740671/streamgit/commits). [This repository's contributor list](https://github.com/213740671/streamgit/graphs/contributors) also includes the retained upstream history.

Thanks to the [upstream StreamCap contributors](https://github.com/ihmily/StreamCap/graphs/contributors) for the original work. The following image credits upstream contributors, not a separate streamgit contribution record:

<a href="https://github.com/ihmily/StreamCap/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=ihmily/StreamCap" />
</a>

## 📜License

streamgit retains StreamCap's Apache License 2.0 and original copyright notices. See the unchanged [LICENSE](./LICENSE) file for the license and [NOTICE](./NOTICE) for source attribution and modification notices.

## 🙏Special Thanks

Special thanks to the following open-source projects and technologies for their support:

- [flet](https://github.com/flet-dev/flet)
- [FFmpeg](https://ffmpeg.org)
- [streamget](https://github.com/ihmily/streamget)

Please submit questions or suggestions to [streamgit Issues](https://github.com/213740671/streamgit/issues).
