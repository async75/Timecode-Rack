<p align="center"><img src="Timecode-Rack.png" alt="Timecode Rack" width="80"></p>

<h1 align="center">Timecode Rack</h1>

<p align="center">
  <strong>MTC / LTC 时间码监视器与发生器</strong><br>
  MTC &amp; LTC monitor and generator for Windows<br>
  MTC・LTC タイムコードモニター兼ジェネレーター
</p>

<p align="center">
  <a href="#zh">简体中文</a> · <a href="#en">English</a> · <a href="#ja">日本語</a>
</p>

<p align="center">
  <a href="https://github.com/async75/Timecode-Rack/releases/download/v0.5.0/Timecode-Rack-0.5.0-Setup-x64.exe"><strong>下载 · Download · ダウンロード　Windows x64　v0.5.0</strong></a><br>
  <a href="https://github.com/async75/Timecode-Rack/releases/tag/v0.5.0">发行说明 · Release notes · リリースノート</a>
  &nbsp;·&nbsp; <a href="https://github.com/async75/Timecode-Rack/releases/download/v0.5.0/SHA256SUMS.txt">SHA-256</a>
</p>

![Timecode Rack displaying MTC and LTC at 25 fps](monitor.png)

<p align="center"><sub>模拟输入 · Simulated inputs · 模擬入力　/　25 fps</sub></p>

<a id="zh"></a>
## 简体中文

Timecode Rack 在同一窗口显示 MIDI 时间码（MTC）和音频时间码（LTC）。演出前可以用它向灯光台或播放系统发送测试码，排查线路时可以对照两路读数、帧率和 LTC 输入电平。

### 开始使用

1. 退出旧版，运行 Windows x64 安装程序。无需安装 Python。安装包未签名，可用上方 SHA-256 文件校验。
2. **接收**　选择 MIDI 输入端口，点击「开始监听」。选择声卡输入和左右声道，点击「启动 LTC」。超过 400 毫秒未解出有效码，读数变暗并保留最后一帧。
3. **发送**　点击「发送」，设置起点、帧率和目标端口。TX 行显示发生器时间，RX 行继续显示输入。点击「停止发送」恢复接收显示。发生器独立运行，不跟随输入。
4. **监看**　按 F11 或双击读数切换全屏，Esc 返回。CSV 可导出最近 20 万条记录。

**LTC 仅接专用线路，请勿接入耳机、音箱或扩声总线。** 自动模式下，23.976 和 29.97 NDF 需手动选择。设备缓冲和 MIDI 调度会影响实际到达时间，演出前请用现场设备验证。

### ASIO 音频接口

安装声卡厂商提供的 64 位 ASIO 驱动。在 LTC 输入旁或发送窗口点击 **ASIO**，选择设备和一个物理通道。采样率与缓冲由驱动管理。更改驱动设置或连接设备后请重启软件。收发共用同一 ASIO 驱动时，请先启动接收，再启动发送，切换到双工时接收可能短暂中断。输出仅接专用线路。

### 错误反馈

点击「错误反馈」，填写回复邮箱和复现步骤。程序默认附上本次运行最近 300 条诊断事件，包括收发状态、帧率变化、跳码和错误类型。可刷新预览或取消勾选。附件不包含设备名、邮箱、本机路径、原始 MIDI 消息或音频。

点击「发送邮件」后，回复邮箱、报告和所选附件通过 CueAxis 转发到 **cueaxis@163.com**。请先检查报告正文。服务离线时可复制报告自行发邮件。

<a id="en"></a>
## English

Timecode Rack displays MIDI Time Code (MTC) and Linear Timecode (LTC) in one Windows application. Send a test cue to a lighting console or playback system, then compare incoming timecodes, frame rates and LTC levels during soundcheck.

### Quick start

1. Close the previous version and run the unsigned x64 installer. Python is bundled. Use the SHA-256 link above to verify the download.
2. **Receive** — Select a MIDI input and click **Start MTC**. Select an audio input and channel, then click **Start LTC**. After 400 ms without a valid code, the last reading dims.
3. **Send** — Choose a start time, frame rate and outputs. TX shows the independent generator position. RX continues to show incoming timecode. **Stop TX** restores the input displays.
4. **Monitor** — Press F11 or double-click a counter for full screen. Press Esc to return. Export up to 200,000 recent records as CSV.

**Route LTC to a dedicated line only. Keep it out of speakers, headphones and PA buses.** Select 23.976 and 29.97 NDF manually. Audio buffering and MIDI scheduling affect arrival times. Verify timing on your own hardware before a show.

### ASIO interfaces

Install the vendor’s 64-bit ASIO driver. Click **ASIO** beside the LTC input or in the output window, then select a device and one physical channel. The driver supplies the sample rate and buffer settings. Restart after changing settings or connecting hardware. For duplex operation, start RX before TX on the same driver. RX may pause briefly when switching to duplex. Use a dedicated output line.

### Bug reports

**Report bug** opens an editable report. The optional text attachment is enabled by default. It contains the latest 300 session events, including signal state, frame rate changes, discontinuities and error types. Refresh the preview or uncheck the attachment before sending. Device names, email addresses, local paths, raw MIDI messages and audio are excluded from the attachment.

**Send email** forwards your reply address, report and selected attachment to **cueaxis@163.com** through the CueAxis relay. Review the report text for private information. If the relay is offline, copy the report and email it manually.

<a id="ja"></a>
## 日本語

Timecode Rack は、MIDI タイムコード（MTC）とリニアタイムコード（LTC）を同じ画面で確認できる Windows アプリです。リハーサルでは照明卓や再生システムにテスト用のタイムコードを送り、受信値やフレームレート、LTC の入力レベルを確認できます。

### 使い方

1. 旧バージョンを終了し、Windows x64 用インストーラーを実行します。Python の追加インストールは不要です。インストーラーは未署名です。上記の SHA-256 でファイルを検証できます。
2. **受信**　MIDI 入力を選んで「MTC 開始」を押します。音声入力とチャンネルを選び、「LTC 開始」を押します。400 ミリ秒間有効な信号がないと、最後の受信値が暗くなります。
3. **送信**　開始位置、フレームレート、出力先を設定します。TX は内蔵ジェネレーターの値、RX は受信値です。「送信停止」で受信表示に戻ります。送信は入力に追従しません。
4. **モニター**　F11 またはカウンターのダブルクリックで全画面に切り替え、Esc で戻ります。直近 20 万件まで CSV に書き出せます。

**LTC は専用回線に接続し、ヘッドホン、スピーカー、PA には送らないでください。** 23.976 と 29.97 NDF は手動で選択します。機器のバッファや MIDI の送信処理によって遅延が生じるため、本番前に実機で確認してください。

### ASIO オーディオ

メーカーの 64 ビット ASIO ドライバーをインストールし、LTC 入力の横または送信画面で **ASIO** を押してデバイスと物理チャンネルを 1 つ選択します。サンプルレートとバッファはドライバーの設定に従います。設定変更や接続後はアプリを再起動してください。同時送受信には同じドライバーを使用し、受信から開始してください。送信開始時に受信が一時停止する場合があります。出力は専用回線に接続してください。

### 不具合報告

「不具合報告」で返信先と再現手順を入力します。初期設定では、起動後の直近 300 件までの実行ログが添付されます。内容は送受信状態、フレームレートの変化、タイムコードの飛び、エラーの種類などです。プレビューの更新や添付の解除ができます。添付ファイルには機器名、メールアドレス、ローカルパス、MIDI の生データ、音声は含まれません。

「メール送信」を押すと、返信先、本文、選択した添付ファイルが CueAxis 経由で **cueaxis@163.com** に送られます。本文に個人情報がないか確認してください。中継サービスが使えない場合は本文をコピーしてメールで送信できます。

## 技术规格 · Specifications · 仕様

| 信号 · Signal · 信号 | 帧率 · Frame rates · フレームレート | 接口 · Interface · インターフェース |
|---|---|---|
| MTC | 24 / 25 / 29.97 DF / 30 | MIDI Quarter Frame + Full Frame |
| LTC | 23.976 / 24 / 25 / 29.97 DF / 29.97 NDF / 30 | Windows 48 kHz L/R · ASIO ≥32 kHz CH 1…N · TX −48 to −6 dBFS |

<details>
<summary>开发与测试 · Build and test · ビルドとテスト</summary>

Windows x64 · Python 3.13 · Inno Setup 6 with Japanese language support

```powershell
python -m pip install -r requirements.txt pyinstaller==6.22.3
python monitor_check.py
python check_languages.py
python test_stability.py
python test_output.py
python test_asio.py
python test_feedback.py
python make_icon.py
python -m PyInstaller --noconfirm Timecode-Rack.spec
ISCC.exe setup.iss
```

Tests use simulated timecode and mocked email delivery. Keep private relay credentials off client machines. See [third-party notices](notices/) and the sources for [Qt](https://download.qt.io/archive/qt/6.11/6.11.2/), [PySide6](https://download.qt.io/official_releases/QtForPython/pyside6/) and [Inno Setup translations](https://github.com/jrsoftware/issrc/tree/main/Files/Languages).

</details>

