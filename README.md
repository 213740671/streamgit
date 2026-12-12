<div align="center">
  <img src="./assets/images/logo.svg" alt="streamgit" />
  <h1>streamgit</h1>
</div>
<p align="center">
  <img alt="Python requirement" src="https://img.shields.io/badge/python-3.11%2B-blue.svg">
</p>
<div align="center">
  简体中文 / <a href="./README_EN.md">English</a>
</div><br>




> 修改声明：本文档已由 streamgit 贡献者修改，更新了项目名称、仓库地址及运行和打包说明。

streamgit 是一个基于 [StreamCap](https://github.com/ihmily/StreamCap) 的多平台直播流录制客户端，使用 FFmpeg 和 StreamGet，支持批量录制、循环监控、定时监控和自动转码等功能。初始开发版本为 `0.1.0`，尚未发布发行版。

原始项目由 Hmily 及上游贡献者开发，采用 [Apache-2.0](./LICENSE) 许可证；本项目保留原始版权、许可证和贡献者署名。

## ✨功能特性

- **运行方式**：Windows/macOS 桌面模式，以及 Web 模式；Linux 请使用 Web 模式。
- **循环监控**：实时监控直播间状态，开播即录。
- **定时任务**：根据设定时间范围检查直播间状态。
- **多种输出格式**：支持 ts、flv、mkv、mov、mp4、mp3、m4a 等格式。
- **自动转码**：录制完成后自动转码为 mp4 格式。
- **消息推送**：支持直播状态推送，及时获取开播通知。

## 📸录制界面

以下为保留的 **StreamCap 上游参考截图**，用于说明界面和录制流程，并非 streamgit 的新版界面截图。

![StreamCap 上游参考界面](./assets/images/example01.png)

## 🛠️快速开始

### 1. 发行与本地构建

本次初始化不发布预构建程序。请按下文从源码运行，或参考[打包说明](./docs/packaging.md)自行构建：

- **Windows**：构建入口为 `dist/streamgit/streamgit.exe`，运行时须保留完整的 `streamgit` 目录及其 `_internal` 子目录。
- **macOS**：构建产物为 `dist/streamgit.app`。

打包工作流成功运行后，Actions 产物名称为 `streamgit-windows` 和 `streamgit-macos`；它们与正式发行版不同。未来如有发行版，将列于 [streamgit Releases](https://github.com/213740671/streamgit/releases)，该页面不表示当前已有可下载的安装包。

### 2.从源代码运行

请先安装 **Python 3.11** 或更高版本，并满足 [pyproject.toml](./pyproject.toml) 及所选依赖的 Python 版本要求。Python 3.10 用户须先升级 Python 并重新创建虚拟环境。

1.**克隆项目代码**：

```bash
git clone https://github.com/213740671/streamgit.git
cd streamgit
```

2.**安装依赖**：

按运行方式选择一组依赖（均已包含 `streamget`）：

依赖基线为 Flet / flet-video **1.0.5**、FastAPI **0.163.2 系列**，并要求包含安全修复的 Starlette。Flet 1.0.5 修复了旧版传入已移除 `openapi_prefix` 参数导致的 Web 启动失败；请安装完整依赖，不要单独降级 FastAPI。最低 Python 版本随 FastAPI 的安全修复提高到 3.11。

```bash
# 桌面端
python -m pip install -r requirements.txt

# 或者 Web 端
python -m pip install -r requirements-web.txt
```

3.**配置运行环境**：

将 `.env.example` 示例配置文件复制为 `.env`（Windows PowerShell 可使用 `Copy-Item .env.example .env`）：

```bash
cp .env.example .env
```

4.**运行程序**：

在Windows和macOS上默认以桌面程序的方式运行，使用以下命令启动程序：

```bash
python main.py
```

Linux请使用web方式运行，修改 `.env` 文件，将 `PLATFORM` 的值改为 `web`，即可以Web方式运行。

或者无需修改配置文件，直接使用以下命令启动

```bash
python main.py --web
```

启动成功后，通过 `http://127.0.0.1:6006` 访问。主机、端口等配置见本地 [`.env.example`](./.env.example)；录制、Cookie、推送和安全登录选项可在程序设置页调整。

如果程序提示缺少 FFmpeg，请访问 FFmpeg 官方下载页面[Download FFmpeg](https://ffmpeg.org/download.html)，下载预编译的 FFmpeg 可执行文件，并配置环境变量。

本轮已验证 Debian FFmpeg **5.1.5、5.1.6、5.1.7** 和 Windows FFmpeg **8.0.1、9.1** 的短时录制与分段；公开 CHZZK 直播已在 8/9 下完成真实短录制与音视频解码。CHZZK 的兼容选项仅用于 URL 路径以 `.m3u8` 结尾的 HLS 输入，并按当前 FFmpeg 实际支持的 `extension_picky` 能力启用，不支持时省略；不要全局设置 `allowed_extensions=ALL`。不外推到全部旧构建、付费/受限房间或长录制恢复；验收证据见 [R01](docs/issue-backlog.md#r01-整轮验收)。

Web 文件预览需单独运行 `python -m app.api.video_stream_service` 并设置 `VIDEO_API_EXTERNAL_URL`。其 URL 应与 Web 页面使用相同协议、相同站点（允许不同端口）；跨站部署请改用同源反向代理。视频 API 默认使用 `CORP: same-site`，仅在浏览器发送不可由页面脚本伪造的 `Sec-Fetch-Site: same-site` 时允许跨端口 IP 播放，并按该请求头区分缓存；不对所有来源开放。视频 API 本身没有登录鉴权，Web 登录不会保护另一端口的录像；不要直接暴露公网，应由反向代理统一鉴权。

## 🐋容器运行

本机无需Python环境运行，在运行命令之前，请确保您的机器上安装了 [Docker](https://docs.docker.com/get-docker/) 和 [Docker Compose](https://docs.docker.com/compose/install/) 

1.**快速启动**

在项目根目录准备好 `.env` 后执行以下命令。Compose 从当前检出代码本地构建 `streamgit:local`，不依赖上游 Docker Hub 镜像：

```bash
docker compose up --build
```

可添加 `-d` 在后台运行。默认时区为 `Asia/Shanghai`，可在 `.env` 中修改。默认 Web 地址为 `http://127.0.0.1:6006`；端口映射和数据挂载见 [docker-compose.yml](./docker-compose.yml)。

2.**停止容器实例**

```bash
docker compose stop
```

3.**单独构建镜像（可选）**

如需不通过 Compose 构建当前代码：

```bash
docker build -t streamgit:local .
```

可选的发布镜像地址为 `ghcr.io/213740671/streamgit`。仅在本仓库的镜像发布工作流成功完成、且对应镜像标签确实存在后才能使用；本次初始化不保证镜像已发布。默认 Compose 配置始终使用本地构建。

## 😺平台与地址示例

平台适配由 `streamget` 提供。以下保留上游平台列表和地址格式示例，并非对各站点当前可用性的逐项验证；站点变更、Cookie、网络条件和依赖版本均可能影响录制。

**国内平台示例**：

抖音、快手、虎牙、斗鱼、B站、小红书、YY、映客、Acfun、Blued、京东、淘宝...

**海外平台示例**：

TikTok、Twitch、PandTV、Soop、Twitcasting、CHZZK、Shopee、Youtube、LiveMe、Flextv(TTingLive)、Popkontv、Bigo...

**示例地址：**

如未特殊备注，默认使用直播间地址录制

```
抖音:
https://live.douyin.com/745964462470 (网页端主播直播间地址)
https://v.douyin.com/iQFeBnt/ (app端主播直播间地址)
https://live.douyin.com/yall1102 (拼接“https://live.douyin.com/”+抖音号, 可支持录制VR直播)
https://v.douyin.com/CeiU5cbX (app端主播主页地址)
https://www.douyin.com/user/MS4wLjABAAAA3kr2yA4aRD-sjf9cx8xkOH8Di3RjktpKcAvqIetpsF0 (网页端主播主页地址)

TikTok:
https://www.tiktok.com/@pearlgaga88/live

快手:
https://live.kuaishou.com/u/yall1102

虎牙:
https://www.huya.com/52333

斗鱼:
https://www.douyu.com/3637778?dyshid=
https://www.douyu.com/topic/wzDBLS6?rid=4921614&dyshid=

YY:
https://www.yy.com/22490906/22490906

B站:
https://live.bilibili.com/320

小红书:
http://xhslink.com/xpJpfM  (一次性地址，暂不支持循环监控)

bigo直播:
https://www.bigo.tv/cn/716418802

buled直播:
https://app.blued.cn/live?id=Mp6G2R

SOOP:
https://play.sooplive.com/yoomingseo/293945591

网易cc:
https://cc.163.com/583946984

千度热播:
https://qiandurebo.com/web/video.php?roomnumber=33333

PandaTV:
https://www.pandalive.co.kr/live/play/bara0109

猫耳FM:
https://fm.missevan.com/live/868895007

Look直播:
https://look.163.com/live?id=65108820&position=3

WinkTV:
https://www.winktv.co.kr/live/play/anjer1004

FlexTV/TTinglive:
https://www.flextv.co.kr/channels/593127/live
https://www.ttinglive.com/channels/593127/live

PopkonTV:
https://www.popkontv.com/live/view?castId=wjfal007&partnerCode=P-00117
https://www.popkontv.com/channel/notices?mcid=wjfal007&mcPartnerCode=P-00117

TwitCasting:
https://twitcasting.tv/c:uonq

百度直播:
https://live.baidu.com/m/media/pclive/pchome/live.html?room_id=9175031377&tab_category

微博直播:
https://weibo.com/l/wblive/p/show/1022:2321325026370190442592

酷狗直播:
https://fanxing2.kugou.com/50428671?refer=2177&sourceFrom=

TwitchTV:
https://www.twitch.tv/gamerbee

LiveMe:
https://www.liveme.com/zh/v/17141543493018047815/index.html

花椒直播:
https://www.huajiao.com/l/345096174  (一次性地址，暂不支持循环监控)

ShowRoom:
https://www.showroom-live.com/room/profile?room_id=480206  (主播主页地址)

Acfun:
https://live.acfun.cn/live/179922

映客直播:
https://www.inke.cn/liveroom/index.html?uid=22954469&id=1720860391070904

音播直播:
https://live.ybw1666.com/800002949

知乎直播:
https://www.zhihu.com/theater/10687?drama_id=2037464603865642996  (直播间地址)

CHZZK:
https://chzzk.naver.com/live/458f6ec20b034f49e0fc6d03921646d2

嗨秀直播:
https://www.haixiutv.com/6095106

VV星球直播:
https://h5webcdn-pro.vvxqiu.com//activity/videoShare/videoShare.html?h5Server=https://h5p.vvxqiu.com&roomId=LP115924473&platformId=vvstar

17Live:
https://17.live/en/live/6302408

浪Live:
https://www.lang.live/en-US/room/3349463

畅聊直播:
https://live.tlclw.com/106188

飘飘直播:
https://m.pp.weimipopo.com/live/preview.html?uid=91648673&anchorUid=91625862&app=plpl

六间房直播:
https://v.6.cn/634435

乐嗨直播:
https://www.lehaitv.com/8059096

花猫直播:
https://h.catshow168.com/live/preview.html?uid=19066357&anchorUid=18895331

Shopee:
https://sg.shp.ee/GmpXeuf?uid=1006401066&session=802458

Youtube(需配置cookie):
https://www.youtube.com/watch?v=cS6zS5hi1w0

淘宝:
https://tbzb.taobao.com/live?liveSource=pc_live.discovery&liveId=563820798126  (一次性地址，暂不支持循环监控)

京东:
https://3.cn/28MLBy-E

Faceit:
https://www.faceit.com/zh/players/Compl1/stream

连接直播:
https://show.lailianjie.com/10000258

咪咕直播:
https://www.miguvideo.com/p/live/120000541321

来秀直播:
https://www.imkktv.com/h5/share/video.html?uid=1845195&roomId=1710496

Picarto:
https://www.picarto.tv/cuteavalanche

心动热播：
https://xcqrkj.com/web/video.php?roomnumber=10394232
```

## 📖文档

- [运行配置示例](./.env.example)
- [本地打包说明](./docs/packaging.md)
- [上游问题任务表与修复计划](./docs/issue-backlog.md)：按任务编号跟踪复现、修复、验证和发布状态。
- [上游 StreamCap Wiki（参考资料）](https://github.com/ihmily/StreamCap/wiki)：仅供了解继承的功能，项目名称、路径及版本信息可能与 streamgit 不同。

## ❤️贡献者

streamgit 的新增贡献可在[本仓库提交记录](https://github.com/213740671/streamgit/commits)中查看。[本仓库贡献者列表](https://github.com/213740671/streamgit/graphs/contributors)也包含保留下来的上游历史贡献。

感谢 [StreamCap 上游贡献者](https://github.com/ihmily/StreamCap/graphs/contributors)的原始工作；以下头像展示的是上游贡献者，而非 streamgit 的独立贡献记录：

<a href="https://github.com/ihmily/StreamCap/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=ihmily/StreamCap" />
</a>

## 📜许可证

streamgit 沿用上游 StreamCap 的 Apache License 2.0，保留原始版权声明。有关详情，请参阅未更改的 [LICENSE](./LICENSE) 文件；来源和修改说明见 [NOTICE](./NOTICE)。

## 🙏特别感谢

特别感谢以下开源项目和技术的支持：

- [flet](https://github.com/flet-dev/flet)
- [FFmpeg](https://ffmpeg.org)
- [streamget](https://github.com/ihmily/streamget)

如果您有问题或建议，请提交到 [streamgit Issues](https://github.com/213740671/streamgit/issues)。
