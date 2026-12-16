---
name: todo-video-editor
description: "在本地用命令行预览、打开常驻 H5 预览端、渲染 OpenFilm 项目，并通过预设的图度线上服务生成配音、音乐、音效、图片和视频。做完视频默认只给预览地址，不主动导出 MP4；用户可在网页导出，或明确要求后才渲染。doctor --fix 会自动补齐缺失的 Node、openfilm CLI、ffmpeg/ffprobe、浏览器，并在需要时拉起登录。服务地址和 provider 已由本 skill 预设，用户不用配置。"
version: "0.3.3"
---

# Todo Video Editor

用本机 `openfilm` CLI 完成两类事：

1. **本地 film 预览 / 打开 / 渲染**
2. **通过预设线上服务生成媒体**，`openfilm get tts/music/sfx/image/video` 统一走内置 `platform` provider

桌面端只是 Studio（本地 web 服务）+ 一个 Electron 壳；预览和渲染能力都在 CLI / Studio 里，壳可以不要。

## 前提与固定配置

本机需要 `openfilm` CLI（Node 22.18+ 和 ffmpeg）。脚本默认调用用户目录下的 `bin/openfilm.cmd`（Windows）或 `bin/openfilm`（macOS/Linux）；换机器时先运行 `python scripts/service.py doctor --fix`，它会自动下载缺失的 Node、openfilm CLI、ffmpeg/ffprobe 和绘图浏览器，并写入本机启动脚本。也可用环境变量 `OPENFILM_BIN` 手动指向 openfilm 启动脚本。项目库目录默认 `~/Videos/OpenFilm/Projects`，可用 `OPENFILM_PROJECTS` 覆盖。

本 skill 固定使用：

```text
TODO_PRODUCT_STUDIO_API_URL = https://api.chutuhao.com/api/v1
provider                    = platform
```

**不要让用户输入 API 地址、key 或选服务商。** 如果账号没登录，只做一次登录：

```bash
python scripts/service.py login
```

工具脚本均为 Python 标准库，零第三方依赖：

- `scripts/preview.py`：项目 / 抽帧 / 常驻 H5 预览 / 显式确认后的渲染
- `scripts/service.py`：环境体检与自动修复 / 登录状态 / 能力列表 / 媒体生成

## 本地 film 命令

```bash
python scripts/preview.py projects [limit]                 # 列出有 film.html 的项目
python scripts/preview.py look <项目目录> [时间点]          # 抽帧/接触图 + 双绘检查
python scripts/preview.py open <项目目录或名称>             # 启动/复用常驻 Studio，返回 H5 URL
python scripts/preview.py serve <项目目录或名称>            # 等价于 open
python scripts/preview.py render <项目目录> --confirmed [参数] # 仅在用户明确要导出时使用
```

### 看画面（最常用）

```bash
python scripts/preview.py look "C:/.../项目" "8 30 60"
```

时间参数沿用 `openfilm film look`：

- 单个时间 `8` —— 一帧
- 多个时间 `8 30 60` —— 一张接触图
- 区间 `3-6` —— 该区间 12 帧
- 留空 —— 全片 12 帧接触图

脚本会打印画面信息、双绘一致性结果，并在 `IMAGES:` 后列出图片绝对路径。用看图工具打开这些路径，不要只凭文字描述判断画面。

> 双绘检查是确定性验证：同一时间点画两次必须一致。出现 `✗ different pictures` 说明画面里有非时间因素，要先修再渲染。

### 打开 H5 预览端 / 渲染

做完视频后的默认交付是**预览地址**，不是 MP4：

```bash
python scripts/preview.py open "C:/.../项目"
```

`open` 会启动或复用本地 Studio（`127.0.0.1:4747`），等待 `/api/health` 确认可用后打印：

```text
PREVIEW_URL: ...
PREVIEW_STUDIO: persistent http://127.0.0.1:4747
PREVIEW_KEEP: Studio stays running after this command exits...
EXPORT_HINT: ...
```

这是**常驻预览服务**：命令退出后 Studio 仍继续运行，不要在交付预览前关闭它，也不要用临时 `python -m http.server` 之类的一次性服务替代。脚本固定设置 `OPENFILM_NO_BROWSER=1`，不让 CLI 自动弹外部网页编辑器；只把 URL 给用户或交给内置预览面板。用户可以在网页里自行导出，也可以再明确要求 agent 渲染。

只有用户明确说“导出 / 渲染 / 要 MP4”时，才运行：

```bash
python scripts/preview.py render "C:/.../项目" --confirmed --fps 30 --loudness -14
```

`render` 没有 `--confirmed` 会直接拒绝执行，防止做完视频后误导出 MP4。

## 线上服务命令

```bash
python scripts/service.py doctor [--project <目录>]
python scripts/service.py doctor --fix [--project <目录>] [--no-login]
python scripts/service.py fix [--project <目录>] [--no-login]
python scripts/service.py update --check
python scripts/service.py update
python scripts/service.py status
python scripts/service.py login
python scripts/service.py models
python scripts/service.py get <verb> [openfilm media get 参数]
```

### 环境体检（开始前先跑这个）

```bash
python scripts/service.py doctor
python scripts/service.py doctor --project "C:/.../项目"
```

`doctor` 不登录、不下载、不生成媒体、不扣额度，会检查：

- Python 版本
- openfilm CLI 路径
- openfilm runtime：Node、ffmpeg、ffprobe、浏览器、数据目录等
- 固定服务地址 `/studio/capabilities`
- Studio 是否运行
- 登录态 / platform key 是否可供 skill 使用
- 项目目录是否有 `film.html`
- WorkBuddy / OpenFilm installed 技能位置

输出 `doctor: OK` 才能认为环境完整。输出 `doctor: NEEDS ACTION` 时运行：

```bash
python scripts/service.py doctor --fix [--project <目录>]
```

`doctor --fix` / `fix` 会自动做这些事：

- 缺 Node：下载 Node LTS 到 `~/.todo-video-editor/runtime/node`
- 缺 openfilm CLI：`npm install -g openfilm@latest`，必要时写入 `~/bin/openfilm.cmd` 启动脚本
- 缺 ffmpeg / ffprobe：下载 FFmpeg 到 `~/.todo-video-editor/runtime`
- 缺绘图浏览器：调用 `openfilm open` 触发首次下载（约 100 MB）
- 技能安装位置缺失：同步到 WorkBuddy 与 OpenFilm installed
- platform key 缺失或被桌面端封存：自动拉起 skill 登录流程，等待用户在浏览器授权

不能自动修复的项目会保留在最终 doctor 报告里：服务不可达、项目没有 `film.html`、数据目录不可写、登录超时等。加 `--no-login` 可以只修运行时、不拉起登录。

### 更新 skill 本体

更新和安装运行时是两件事：

```bash
python scripts/service.py update --check   # 只检查远端有没有新版本
python scripts/service.py update           # 明确更新 skill 本体
```

`update --check` 读取更新 manifest，对比本地 `SKILL_VERSION` 和远端 `version`，不会改文件。

`update` 在发现新版本时会：

- 下载 manifest 指向的 zip / tar.gz / 本地目录包
- 找到包里的 `SKILL.md` 根目录
- 先备份当前四处副本到 `~/.todo-video-editor/backups/`
- 覆盖工作源、WorkBuddy、OpenFilm installed、library 四处
- 最后自动跑 `doctor --fix --no-login`

更新源用以下任一方式配置，优先级从高到低：

1. 命令行：`--manifest <URL或路径>`
2. 环境变量：`TODO_VIDEO_EDITOR_UPDATE_MANIFEST`
3. `.source.json` 的 `update.manifest`

manifest 格式：

```json
{
  "name": "todo-video-editor",
  "version": "0.3.2",
  "package": "https://example.com/todo-video-editor-v0.3.2.zip"
}
```

`package` 也可以写相对路径、`file://` 目录、tar.gz 或 zip。发布时把 `.source.json` 的 `update.manifest` 填成真实地址即可；未配置时 `update --check` 会明确失败，不会假装成功。

### 检查状态

```bash
python scripts/service.py status
```

输出：

- 固定服务地址
- openfilm CLI 是否可用
- Studio 是否运行
- 账号登录状态 / platform key 是否已连接（不打印 key）
- `/studio/capabilities` 是否可达、服务端开放了哪些 verbs

如果状态显示 `sealed (desktop app only)`，说明凭据是桌面端封存的；由 skill 自己启动的 CLI Studio 读不到它，需要运行一次 `service.py login`，让 skill 拿到可用的本地登录态。

### 登录

```bash
python scripts/service.py login
```

会启动本地 Studio，并走官方设备登录。用户只需在浏览器完成一次授权，之后不再配置 key。`doctor --fix` 在检测到 key 缺失或桌面端封存时会自动调用这个流程；登录页仍需用户在浏览器完成授权，skill 会自动等待结果。

### 看服务端开放了哪些媒体能力

```bash
python scripts/service.py models
```

这会启动本地 Studio，并从 `platform` provider 读取当前 verbs/models。服务端通过 `/studio/capabilities` 动态下发能力；skill 不写死模型列表。Studio 能读到桌面登录封存的 key，所以这里的状态比纯 CLI 列表准确。

### 生成媒体

在项目目录内运行：

```bash
python scripts/service.py get voice
python scripts/service.py get tts --text "你好，这是测试" --voice "voice_id" --out assets/audio/vo/test.mp3
python scripts/service.py get music --prompt "科技感背景音乐" --sec 15 --out assets/audio/music/bgm.mp3
python scripts/service.py get sfx --prompt "清脆提示音" --sec 2 --out assets/audio/sfx/tip.mp3
python scripts/service.py get image --prompt "产品海报" --ratio 16:9 --out assets/image/poster.png
```

如果不在项目目录：

```bash
python scripts/service.py get --project "C:/.../项目" tts --text "你好" --voice "voice_id"
```

脚本会强制追加 `--via platform`，忽略用户传入的其他 `--via`。

## 硬规则

- 预览时不要让 CLI 打开外部浏览器：两个脚本都固定 `OPENFILM_NO_BROWSER=1`。
- 做完视频默认先 `preview.py open` 给常驻预览地址；不要主动 `render` 或导出 MP4。用户可在网页自行导出，只有明确要求导出时才 `preview.py render --confirmed`。
- 预览服务必须保持常驻；命令退出后不要停止 Studio，不要改用一次性临时 HTTP 服务。交付前确认 `PREVIEW_STUDIO: persistent` 和 `/api/health` 可用。
- `look` 返回绝对路径，直接用看图工具打开；不要凭文字描述画面。
- 任何生成媒体或排查环境前，先运行 `service.py doctor`；`doctor: NEEDS ACTION` 时运行 `doctor --fix`，复检通过前不要继续生成媒体。
- 更新 skill 本体只用 `service.py update`；不要用 `doctor --fix` 假装更新，它只同步本机已有副本，不拉取远端新版。
- 生成媒体必须先确认服务状态；`fix` 会自动拉起登录，登录未完成就停止，不要假装成功。
- 不要让用户配置 API 地址、key、provider 或模型列表；地址和 provider 已固定，模型由服务端 capabilities 下发。
- 媒体生成可能消耗平台额度。除非用户明确同意，不要给 `openfilm media get` 传 `--yes`。
- 没装 openfilm 时先运行 `doctor --fix`；自动修复仍失败时脚本返回明确错误和 127，不要伪造预览或生成成功。
- 这个 skill 不直接改 `film.html` 画面结构；生成媒体后，按 OpenFilm 正常流程把结果接入时间线。

## 覆盖场景

- 用户说“看看项目效果” → `preview.py look`。
- 用户说“做完了 / 给我预览 / 我要在时间轴上调” → `preview.py open`，返回常驻预览地址，不导出 MP4。
- 用户说“导出 / 渲染视频 / 我要 MP4” → 先确认这是明确导出意图，再 `preview.py render --confirmed`。
- 用户不知道项目在哪 → `preview.py projects`。
- 用户说“配音 / 生成音乐 / 音效 / 生图 / 抠图 / 转写 / 翻译 / 搜素材” → `service.py get ...`。
- 用户说“为什么没连上 / 要配置什么” → `service.py status`；缺失时 `service.py login`，不要让用户填服务商配置。
