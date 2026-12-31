import re
from PySide6 import QtWidgets as QtW

LANGS = ('简体中文','English','日本語')
DATA = """错误反馈|Report bug|不具合報告
停止发送|Stop TX|送信停止
发送|Send|送信
大屏模式|Full screen|全画面
退出大屏|Exit full screen|全画面を終了
事件日志|Event log|イベントログ
双路监视器|Dual monitor|デュアルモニター
MIDI 输入|MIDI input|MIDI 入力
刷新端口|Refresh ports|ポート更新
开始监听|Start MTC|MTC 開始
停止监听|Stop MTC|MTC 停止
未连接|Disconnected|未接続
选择发送端对应的 MIDI 输入端口。|Select the MIDI input connected to your source.|送信元に接続された MIDI 入力ポートを選択してください。
清空记录|Clear log|ログを消去
导出 CSV|Export CSV|CSV に書き出す
无法读取 MIDI 端口：|Cannot list MIDI ports: |MIDI ポートを取得できません：
请先选择 MIDI 输入端口|Select a MIDI input first.|MIDI 入力ポートを選択してください。
端口已变化，请刷新|Ports changed. Refresh the list.|ポートが変更されました。更新してください。
已连接 |Connected to |接続先：
，等待 MIDI 时间码。| · Waiting for MTC|　MTC 待機中
连接失败|Connection failed|接続失敗
无法打开端口：|Cannot open port: |ポートを開けません：
已停止|Stopped|停止中
监听已停止。|MTC monitoring stopped.|MTC の受信を停止しました。
帧率冲突|Rate conflict|フレームレート競合
等待完整组|Waiting for QF sequence|QF 待機中
等待信号|Waiting for signal|信号待機中
接收中|Receiving|受信中
信号已停止|Signal stopped|信号停止
 条||
时间码 |Timecodes: |タイムコード：
 组||
同一端口检测到不同的 MTC 帧率。请停止其他时间码发送源，或为每个发送源使用独立的 loopMIDI 端口。|Multiple MTC rates on one port. Stop other sources or use separate loopMIDI ports.|同じポートで複数の MTC フレームレートを検出しました。他の送信元を停止するか、個別の loopMIDI ポートを使用してください。
等待有效 MTC · 请检查发送端和 MIDI 路由|Waiting for valid MTC · Check the source and MIDI routing|有効な MTC を待機中 · 送信元と MIDI ルーティングを確認してください
收到 MIDI，但尚未解出完整时间码。请查看下方是否有连续的 F1 00～F1 7x 消息，并可导出 CSV。|Incomplete MTC. Check for consecutive F1 00–F1 7x messages in the log.|MTC が不完全です。ログで F1 00～F1 7x の連続受信を確認してください。
原始码值|Raw timecode|受信値
QF 每 8 条更新一次|Updates every 8 QF messages|QF 8 件ごとに更新
导出记录|Export log|ログの書き出し
保存失败|Save failed|保存失敗
正向|Forward|正方向
反向|Reverse|逆方向
全帧定位|Full-frame locate|フルフレーム位置指定
左 / 1|Left / 1|左 / 1
右 / 2|Right / 2|右 / 2
自动|Auto|自動
刷新设备|Refresh devices|デバイス更新
启动 LTC|Start LTC|LTC 開始
停止 LTC|Stop LTC|LTC 停止
LTC 输入|LTC input|LTC 入力
未启动  ·  48 kHz  /  自动模式按 24、25、30 码制及 DF 标志识别，非掉帧小数帧率请手选|Idle · 48 kHz / Auto detects 24, 25, 30 and DF. Select 23.976 or 29.97 NDF manually.|待機中 · 48 kHz / 24、25、30、DF を自動判別。23.976 と 29.97 NDF は手動で選択してください。
输入峰值|Input peak|入力ピーク
没有可用的音频输入|No audio input available|使用可能な音声入力がありません
音频输入失败|Audio input failed|音声入力エラー
输入已关闭|Input off|入力停止
码值跳变|Timecode jumps|タイムコードの飛び
接近削波|Near clipping|クリッピング寸前
信号中断|Signal lost|信号断
等待有效 LTC|Waiting for valid LTC|有効な LTC を待機中
已解码 |Decoded: |デコード済み：
 帧 | frames | フレーム 
 次|| 回"""
TABLE={r[0]:r for r in (line.split('|') for line in DATA.splitlines())}
pattern=re.compile('|'.join(map(re.escape,sorted(TABLE,key=len,reverse=True))))

def translate(text,index):
    if not index or text.isascii(): return text
    return pattern.sub(lambda m:TABLE[m[0]][index],text)

class LocalText:
    def __init__(self,text):
        super().__init__(text)
        self.source=text
    def setText(self,text):
        self.source=text
        super().setText(translate(text,getattr(self.window(),'language',0)))

class QLabel(LocalText,QtW.QLabel): pass
class QPushButton(LocalText,QtW.QPushButton): pass

