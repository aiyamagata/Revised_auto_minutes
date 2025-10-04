# 議事録自動化システム

社内会議の議事録を自動化するシステムです。録音→文字起こし→GPT整形→Slack投稿まで全工程を自動化します。

## 🎯 機能

- 🎤 **録音機能** - sounddeviceライブラリを使用した高品質録音
- 📝 **文字起こし機能** - OpenAI Whisper APIによる高精度文字起こし
- 🤖 **議事録整形機能** - GPT APIによる構造化された議事録生成
- 📤 **Slack投稿機能** - 美しいフォーマットでSlackに自動投稿

## 🚀 クイックスタート

### 1. 依存関係のインストール
```bash
pip install -r requirements.txt
```

### 2. 環境変数の設定
```bash
# OpenAI APIキー
export OPENAI_API_KEY="your_openai_api_key_here"

# Slack API設定（どちらか一方）
export SLACK_WEBHOOK_URL="https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK"
# または
export SLACK_BOT_TOKEN="xoxb-your-slack-bot-token"
```

### 3. 実行
```bash
# 2分間録音してSlackに投稿
python demo_auto_minutes.py 120 #meetings
```

## 📁 ファイル構成

```
Auto minutes/
├── requirements.txt              # 依存関係
├── env_example_new.txt          # 環境変数設定例
├── whisper_client.py            # Whisper API クライアント
├── audio_recorder_sounddevice.py # 音声録音機能
├── gpt_formatter.py             # GPT API議事録整形機能
├── slack_poster.py              # Slack API投稿機能
├── demo_auto_minutes.py         # デモ用自動化システム
├── auto_minutes_system.py       # 完全自動化システム
└── README.md                    # 詳細ドキュメント
```

## 🔧 使用方法

### デモ実行（推奨）
```bash
python demo_auto_minutes.py [時間] [チャンネル]
```

### 対話式実行
```bash
python auto_minutes_system.py auto [時間] [チャンネル]
```

## 📋 システムの流れ

1. **録音開始** → 指定時間の音声を録音
2. **文字起こし** → Whisper APIで音声をテキストに変換
3. **議事録整形** → GPT APIで構造化された議事録を生成
4. **Slack投稿** → 美しいフォーマットでSlackに投稿
5. **ファイル保存** → 録音ファイル、文字起こし、議事録を保存

## ⚠️ 注意事項

- OpenAI APIキーとSlack API設定が必要です
- 料金が発生するためご注意ください
- 音声デバイスが正しく設定されていることを確認してください

## 📄 ライセンス

MIT License
