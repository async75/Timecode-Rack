<img src="Timecode-Rack.png" alt="Timecode Rack" width="88">

# Timecode Rack

Windows x64 · MTC + LTC monitor · 简体中文 / English / 日本語

[Download Windows x64 installer / 下载安装程序 / インストーラー](https://github.com/async75/Timecode-Rack/releases/tag/v0.1.0-beta.2)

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
    python make_icon.py
    python -m PyInstaller --noconfirm Timecode-Rack.spec
    ISCC.exe setup.iss

Use Inno Setup 6 with Japanese language support. ChineseSimplified.isl comes from the Inno Setup project.

Preview build. Tests cover simulated signals, noisy LTC, direction, drop-frame boundaries, MIDI interruption, multilingual preferences, full screen and CSV export. Validate the actual audio interface, MIDI driver and show duration before production use.

The Windows build uses dynamically linked Qt / PySide6 6.11.2. Source archives are available at https://download.qt.io/archive/qt/6.11/6.11.2/ and https://download.qt.io/official_releases/QtForPython/pyside6/ . Third-party notices accompany the portable build.
