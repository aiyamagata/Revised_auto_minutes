# 議事録自動化システム

社内会議の議事録自動化システムの完全版です。録音→文字起こし→GPT整形→Slack投稿まで全工程を自動化します。

## 機能

- 🎤 ローカルPCでの音声録音（WAVファイル）
- 📝 OpenAI Whisper APIを使った音声文字起こし
- 🤖 GPT APIを使った議事録整形
- 📤 Slack APIを使った議事録投稿
- ⏰ タイムスタンプ付き文字起こし対応
- 🔄 全工程の統合自動化

## セットアップ

### 1. 依存関係のインストール

```bash
pip install -r requirements.txt
```

### 2. APIキーの設定

#### OpenAI APIキー（必須）
```bash
export OPENAI_API_KEY="your_openai_api_key_here"
```

#### Slack API設定（必須 - どちらか一方）
**Webhook URL方式:**
```bash
export SLACK_WEBHOOK_URL="https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK"
```

**Bot Token方式:**
```bash
export SLACK_BOT_TOKEN="xoxb-your-slack-bot-token"
```

#### .envファイルを使用する場合
```bash
cp env_example_new.txt .env
# .envファイルを編集してAPIキーを設定
```

### 3. 音声デバイスの確認

録音前に利用可能な音声デバイスを確認：

```bash
python audio_recorder.py list
```

## 使用方法

### 完全自動化システム

#### 1. 議事録自動化の実行

```bash
# 2分間録音してSlackに投稿
python auto_minutes_system.py auto 120 #meetings

# 1分間録音して#generalに投稿
python auto_minutes_system.py auto 60 #general

# システムテスト
python auto_minutes_system.py test
```

#### 2. 既存の音声ファイルを処理

```bash
# 既存の音声ファイルを処理してSlackに投稿
python auto_minutes_system.py process audio.wav #meetings
```

### 個別機能の使用

#### 録音・文字起こしのみ
```bash
# 60秒間録音して文字起こし
python meeting_transcription.py record 60

# 既存ファイルの文字起こし
python meeting_transcription.py transcribe audio.wav
```

#### 議事録整形のみ
```bash
# 文字起こしファイルを議事録に整形
python gpt_formatter.py transcript.txt
```

#### Slack投稿のみ
```bash
# 議事録ファイルをSlackに投稿
python slack_poster.py minutes.md #meetings
```

#### 音声録音のみ

```bash
# 10秒間録音
python audio_recorder_sounddevice.py record output.wav 10

# 音声デバイス一覧表示
python audio_recorder_sounddevice.py list
```

## ファイル構成

```
Auto minutes/
├── requirements.txt              # 依存関係
├── env_example_new.txt          # 環境変数設定例
├── whisper_client.py            # Whisper API クライアント
├── audio_recorder_sounddevice.py # 音声録音機能（sounddevice版）
├── gpt_formatter.py             # GPT API議事録整形機能
├── slack_poster.py              # Slack API投稿機能
├── auto_minutes_system.py       # 完全自動化システム
├── meeting_transcription.py     # 録音・文字起こし統合システム
├── quick_test.py                # クイックテスト用コード
├── README.md                    # このファイル
└── recordings/                  # 録音・議事録ファイル保存先（自動作成）
```

## クラス詳細

### WhisperClient

音声ファイルを文字起こしするクラス

```python
from whisper_client import WhisperClient

whisper = WhisperClient()
text = whisper.transcribe_audio("audio.wav")
```

### AudioRecorder

音声録音を行うクラス

```python
from audio_recorder import AudioRecorder

recorder = AudioRecorder()
recorder.record_for_duration("output.wav", 60)  # 60秒録音
```

### AutoMinutesSystem

完全自動化システム（録音→文字起こし→整形→Slack投稿）

```python
from auto_minutes_system import AutoMinutesSystem

system = AutoMinutesSystem()
result = system.run_full_automation(duration_seconds=120, slack_channel="#meetings")
print(result['formatted_minutes'])
```

### GPTFormatter

議事録整形機能

```python
from gpt_formatter import GPTFormatter

formatter = GPTFormatter()
result = formatter.format_meeting_minutes(transcript_text)
print(result['formatted_minutes'])
```

### SlackPoster

Slack投稿機能

```python
from slack_poster import SlackPoster

poster = SlackPoster()
success = poster.post_meeting_minutes(formatted_minutes, channel="#meetings")
```

## 注意事項

1. **APIキー**: OpenAI APIキーとSlack API設定が必要です。料金が発生するためご注意ください。
2. **音声デバイス**: マイクが正しく設定されていることを確認してください。
3. **ファイルサイズ**: 長い録音は大きなファイルサイズになります。
4. **ネットワーク**: 文字起こしとSlack投稿にはインターネット接続が必要です。
5. **Slack権限**: Bot Tokenを使用する場合は、適切な権限を設定してください。

## トラブルシューティング

### 音声デバイスが見つからない場合

```bash
python audio_recorder.py list
```

でデバイスを確認し、必要に応じて設定を変更してください。

### APIキーエラーの場合

- 環境変数`OPENAI_API_KEY`が正しく設定されているか確認してください
- Slack API設定（`SLACK_WEBHOOK_URL`または`SLACK_BOT_TOKEN`）が正しく設定されているか確認してください

### 録音ができない場合

- マイクの権限を確認してください
- 他のアプリケーションがマイクを使用していないか確認してください
- 音声デバイスが正しく接続されているか確認してください

## 完成した機能

✅ **ステップ1**: 録音機能 - sounddeviceライブラリを使用  
✅ **ステップ2**: 文字起こし機能 - OpenAI Whisper API  
✅ **ステップ3**: 議事録整形機能 - OpenAI GPT API  
✅ **ステップ4**: Slack投稿機能 - Slack API  

議事録自動化システムが完全に実装されました！

## 拡張可能な機能

- Google Meet/Zoom連携
- カレンダー連携
- 複数言語対応
- 音声品質の向上
- リアルタイム文字起こし
