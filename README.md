<img src="Timecode-Rack.png" alt="Timecode Rack" width="88">

# Timecode Rack

Windows x64 · MTC + LTC monitor and generator · 简体中文 / English / 日本語

[Download Windows x64 installer / 下载安装程序 / インストーラー](https://github.com/async75/Timecode-Rack/releases/tag/v0.3.0)

## 0.3.0 · 主计数器与邮件反馈

- **发送** 打开独立时间码发生器。输入 HH:MM:SS:FF，选择帧率和目标端口。MTC 与 LTC 默认关闭，可单发或双发。开始发送后自动收起设置窗口，主计数器的 TX 行显示发生器时间，RX 行继续监看输入。点击主界面的「停止发送」恢复最新输入。全屏时先按 Esc 返回。重新开始会从设置的起点发送，不跟随输入。
- **MTC** 启动时发送全帧定位，随后连续发送四分之一帧。支持 24、25、29.97 DF、30。合法的 29.97 DF 起点示例为 00:01:00:02。
- **LTC** 支持上述四种帧率以及 23.976、29.97 NDF。48 kHz 立体声设备选左或右声道，另一声道写入静音。默认 −24 dBFS，范围 −48 至 −6 dBFS。只接专用线路，不要送到耳机、音箱或演出扩声总线。
- **双路发送** 以音频回调为时间参考。MIDI 调度、声卡缓冲和设备延迟可能导致两路实际到达时间不同。未进行硬件同步或延迟补偿，演出前请实测。
- **错误反馈** 请填写回复邮箱和问题描述，点击「发送邮件」。回复邮箱与可见的报告经 CueAxis HTTPS 转发服务发往 cueaxis@163.com，不公开提交。默认不含设备名、日志或音频。请勿填写密码。等待回执期间不要退出程序。若服务离线，可复制报告自行发送。

**Send** starts an independent generator. Select outputs and a start position, then press Start. Use a dedicated line for LTC. Never route it to speakers or headphones. TX shows generated time on the main counters. Stop TX restores RX. **Report bug** prepares an editable report. Enter your reply address and click Send email to forward it to cueaxis@163.com through the CueAxis relay. No public issue is created.

**送信** で開始位置と出力先を選択し、送信開始を押します。LTC は専用回線に接続し、スピーカーやヘッドホンに送らないでください。メインカウンターの TX は送信値です。送信停止で RX に戻ります。**不具合報告** では返信先と報告内容を確認し、メール送信を押してください。CueAxis 経由で cueaxis@163.com に送信されます。

## 版本规则

修复 bug 时补丁号加 1，例如 0.2.0 → 0.2.1。新增功能时次版本号加 1 并将补丁号归零，例如 0.2.1 → 0.3.0。同一版本同时包含功能和修复时按新增功能计。预发布状态由 GitHub 标记。

## 快速开始

运行 Setup-x64.exe 结尾的安装包，选择语言和安装目录。默认安装到当前用户目录，支持开始菜单、桌面快捷方式和 Windows 卸载。更新前请退出程序。安装包未签名。

### 旧版便携包

解压整个 Windows 压缩包，保留 _internal 文件夹，运行 Timecode-Rack.exe。无需另装 Python。

- MTC 输入支持正反向 Quarter Frame 和 Full Frame 定位。显示原始时间码，每 8 条 QF 更新一次，不补偿传输延迟。如果本机已配置 CueFlow 的 MIDI 输入，程序会尝试连接该端口。
- LTC 输入选择声卡和左右声道。使用 48 kHz 采集。自动模式判断 24、25、30 和 29.97 DF。23.976 和 29.97 NDF 请手选。
- 超过 400 ms 未收到有效码时读数变暗。F11 或双击读数切换全屏，Esc 退出。
- 界面保留最近 1500 行日志，CSV 最多保留最近 200000 条记录。MIDI 消息最多记录前 256 字节。高负载时输入缓冲区会丢弃最早的数据。

## Windows quick start

Run the unsigned x64 installer and select your language. For older portable releases, extract the complete ZIP and run Timecode-Rack.exe. Keep _internal beside it. Select a MIDI input for MTC or a stereo capture device and channel for LTC. Select fractional non-drop rates manually. F11 toggles full screen. Esc exits full screen.

## 使い方

インストーラーで言語と保存先を選択します。旧ポータブル版では ZIP をすべて展開し、Timecode-Rack.exe を起動します。MTC は MIDI ポート、LTC は録音デバイスとチャンネルを選択してください。23.976 と 29.97 NDF は手動で選択します。F11 で全画面、Esc で戻ります。

## Build and test

Windows x64, Python 3.13. Use a fresh virtual environment.

    python -m pip install -r requirements.txt pyinstaller==6.22.3
    python monitor_check.py
    python check_languages.py
    python test_stability.py
    python test_output.py
    python test_feedback.py
    python make_icon.py
    python -m PyInstaller --noconfirm Timecode-Rack.spec
    ISCC.exe setup.iss

Use Inno Setup 6 with Japanese language support. ChineseSimplified.isl comes from the Inno Setup project.

Preview build. Tests cover simulated signals, noisy LTC, direction, drop-frame boundaries, MIDI interruption, multilingual preferences, full screen and CSV export. Validate the actual audio interface, MIDI driver and show duration before production use.

The Windows build uses dynamically linked Qt / PySide6 6.11.2. Source archives are available at https://download.qt.io/archive/qt/6.11/6.11.2/ and https://download.qt.io/official_releases/QtForPython/pyside6/ . Third-party notices accompany the portable build.
