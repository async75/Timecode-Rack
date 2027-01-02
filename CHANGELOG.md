# Timecode Rack v0.8.0

[节目表示例 · Sample show · サンプル](https://github.com/async75/Timecode-Rack/blob/v0.8.0/Show-Example.json)

## 简体中文

Timecode Rack 用于现场演出的 MTC 和 LTC 收发与监看。相比 v0.5.0，这次可以把整场演出的时间码排成节目表，直接在主界面播放。

- **节目表**　每条节目填写名称、起始码和结束码，拖动即可调整顺序。结束码本身不播放。节目表可保存为 JSON，在另一台电脑上打开。
- **手动或连播**　手动模式按空格开播，播放中再按立即切到下一条。自然播完后等待空格。连播模式自动衔接，最后一条结束后停止。
- **大屏**　按 F11 查看本机时分秒和 LTC 输入峰值。空格仍能切换节目。MIDI 统计收进详情。
- **声卡**　Windows 系统音频和 ASIO 设备在同一列表中选择。Mac 使用 Core Audio。
- **操作细节**　Windows 避免重复启动。节目编辑和提示框统一了配色和三语按钮。

## English

Timecode Rack monitors and generates MTC and LTC for live shows. Since v0.5.0, you can build a show and run it from the main window.

- **Cue list**　Name each cue, set its in and out points, then drag to reorder. Playback stops before the out frame. Save a show as JSON to move it to another computer.
- **Manual or Auto**　Press Space to start. Press again to jump immediately to the next cue. Manual waits at the end of each cue. Auto runs through the list once.
- **Full screen**　F11 shows local time and the LTC input peak. Space still advances cues. MIDI statistics are available in the details view.
- **Audio**　Windows audio and ASIO devices share a selector. Mac uses Core Audio.
- **Desktop**　Windows prevents duplicate launches. Cue editors and alerts share a dark theme and localized buttons.

## 日本語

Timecode Rack はライブ現場で MTC と LTC を送受信し、監視するためのアプリです。v0.5.0 以降の変更で、本番の進行に合わせてキューを組み、メイン画面から再生できるようになりました。

- **キューリスト**　名前、開始位置、終了位置を設定し、ドラッグで並べ替えます。終了フレームは再生しません。JSON で保存し、別のパソコンでも開けます。
- **手動と自動**　スペースキーで再生を開始し、再生中にもう一度押すとすぐに次へ進みます。手動では各キューの終了後に待機し、自動では最後まで連続再生して停止します。
- **全画面**　F11 で現在時刻と LTC 入力ピークを表示します。全画面でもスペースキーで次に進めます。MIDI 統計は詳細画面で確認できます。
- **オーディオ**　Windows の標準デバイスと ASIO を同じ一覧から選べます。Mac では Core Audio を使用します。
- **操作性**　Windows の二重起動を防ぎます。キュー編集と警告画面の配色を統一し、ボタンも 3 言語に対応しました。

---

LTC 仅接专用线路，请勿接入扩声系统。Windows 安装包未签名，Mac 应用未经 Apple 公证。  
Route LTC to a dedicated line, away from the PA. The Windows installer is unsigned. The Mac app is unnotarized.  
LTC は専用回線に接続し、PA には送らないでください。Windows 版は未署名、Mac 版は Apple の公証を受けていません。
