# 完全自動会議処理システム 実装ガイド

## 📋 概要

このシステムは、録音からSlack投稿まで一連の流れを自動化する完全な会議処理システムです。

### 🎯 主な機能

1. **音声録音** - マイクからの音声を自動録音
2. **文字起こし** - OpenAI Whisper APIで音声をテキストに変換
3. **議事録生成** - OpenAI GPT APIで構造化された議事録を生成
4. **Slack投稿** - 生成された議事録をSlackに自動投稿（長文はセクション分割）

### 🔄 処理フロー

```
録音 → 文字起こし → 議事録生成 → Slack投稿
  ↓        ↓         ↓         ↓
 .wav   .txt      .md      Slack
```

### ✨ 新機能

- **長文対応**: 3000文字を超える議事録は自動的にセクション分割して投稿
- **セクション分割**: `## `で始まる見出しを基準に論理的に分割
- **チャンク分割**: セクション分割できない場合は文字数で分割
- **投稿間隔**: 各投稿間に1秒の間隔を設けて読みやすく

## 🚀 クイックスタート

### 1. 必要なファイルの確認

以下のファイルが存在することを確認してください：

```
Auto minutes/
├── complete_meeting_flow.py      # メインシステム
├── whisper_client.py             # 文字起こし機能
├── gpt_formatter.py              # 議事録生成機能
├── slack_file_uploader.py        # Slack投稿機能（長文対応）
├── audio_recorder_sounddevice.py # 録音機能
└── requirements.txt              # 依存関係
```

### 2. 環境変数の設定

`.env`ファイルを作成し、以下の設定を追加：

```bash
# OpenAI API
OPENAI_API_KEY=your_openai_api_key_here

# Slack API
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token-here
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/your/webhook/url

# その他
REDIS_HOST=localhost
REDIS_PORT=6379
```

### 3. 依存関係のインストール

```bash
cd "Auto minutes"
pip install -r requirements.txt
```

## 📖 使用方法

### 方法1: 既存の音声ファイルを処理

```bash
python complete_meeting_flow.py \
  --mode file \
  --audio-file "recordings/meeting.wav" \
  --meeting-title "週次定例会議" \
  --channel "#general" \
  --participants "田中太郎" "佐藤花子" "鈴木一郎"
```

### 方法2: 録音から処理まで一貫実行

```bash
python complete_meeting_flow.py \
  --mode record \
  --meeting-title "プロジェクト会議" \
  --channel "#project-team" \
  --duration 30 \
  --participants "プロジェクトマネージャー" "開発者" "デザイナー"
```

### 方法3: Pythonスクリプトから直接実行

```python
from complete_meeting_flow import CompleteMeetingFlow

# システムを初期化
flow = CompleteMeetingFlow()

# 既存ファイルを処理
result = flow.process_audio_file(
    audio_file_path="recordings/meeting.wav",
    meeting_title="週次定例会議",
    channel="#general",
    participants=["田中太郎", "佐藤花子"]
)

# 結果を確認
if result['success']:
    print("✅ 処理完了！")
    print(f"議事録: {result['minutes_file']}")
    print(f"Slack投稿: {'成功' if result['slack_result']['success'] else '失敗'}")
else:
    print(f"❌ 処理失敗: {result['error']}")
```

## 🔧 詳細設定

### 録音設定

```python
# 録音時間を指定（秒）
recorder.record_for_duration("output.wav", duration_seconds=1800)  # 30分

# 録音品質設定
recorder = AudioRecorderSoundDevice(
    sample_rate=44100,    # サンプルレート
    channels=1,           # モノラル
    chunk_size=1024       # チャンクサイズ
)
```

### 文字起こし設定

```python
# Whisper APIの設定
whisper_client = WhisperClient()
transcript = whisper_client.transcribe_audio_with_timestamps(
    audio_file_path="meeting.wav",
    model="whisper-1",     # モデル選択
    language="ja"          # 日本語
)
```

### 議事録生成設定

```python
# GPT APIの設定
formatter = GPTFormatter()
result = formatter.format_meeting_minutes(
    transcript_text=transcript,
    meeting_title="会議名",
    participants=["参加者1", "参加者2"],
    meeting_date="2025年1月21日"
)
```

### Slack投稿設定

```python
# Slack投稿の設定（長文対応）
uploader = SlackFileUploader()
result = uploader.upload_meeting_minutes(
    minutes_text=formatted_minutes,
    channel="#general",
    meeting_title="会議名"
)
```

## 📊 出力ファイル

システムは以下のファイルを生成します：

### 録音ファイル
- `recordings/会議名_YYYYMMDD_HHMMSS.wav` - 録音された音声ファイル

### 文字起こしファイル
- `recordings/会議名_YYYYMMDD_HHMMSS_transcript.txt` - 生の文字起こしテキスト

### 議事録ファイル
- `recordings/会議名_YYYYMMDD_HHMMSS_minutes.md` - 構造化された議事録

### ログファイル
- `complete_meeting_flow.log` - システム実行ログ

## 🎯 使用例

### 例1: 短時間の会議（10分）

```bash
python complete_meeting_flow.py \
  --mode record \
  --meeting-title "朝の立ち上げ会議" \
  --channel "#daily-standup" \
  --duration 10
```

### 例2: 長時間の会議（60分）

```bash
python complete_meeting_flow.py \
  --mode record \
  --meeting-title "月次レビュー会議" \
  --channel "#monthly-review" \
  --duration 60 \
  --participants "部長" "課長" "係長" "メンバー"
```

### 例3: 既存ファイルの処理

```bash
python complete_meeting_flow.py \
  --mode file \
  --audio-file "recordings/important_meeting.wav" \
  --meeting-title "重要会議" \
  --channel "#important"
```

## 🔍 トラブルシューティング

### よくある問題と解決方法

#### 1. マイクアクセスエラー

**問題**: `PortAudioError: Error opening InputStream`

**解決方法**:
```bash
# macOSの場合
# システム環境設定 > セキュリティとプライバシー > プライバシー > マイク
# ターミナルアプリにマイクアクセス権限を付与
```

#### 2. OpenAI APIエラー

**問題**: `API key not found`

**解決方法**:
```bash
# .envファイルに正しいAPIキーを設定
echo "OPENAI_API_KEY=your_actual_api_key" >> .env
```

#### 3. Slack投稿エラー

**問題**: `channel_not_found`

**解決方法**:
```bash
# ボットがチャンネルに参加しているか確認
# Slackでチャンネルにボットを招待
```

#### 4. ファイルサイズエラー

**問題**: `Maximum content size limit exceeded`

**解決方法**:
```bash
# システムが自動的にファイルを分割して処理します
# 大きなファイルでも問題ありません
```

## 📈 パフォーマンス最適化

### 1. 並列処理の活用

```python
# 複数の音声ファイルを並列処理
from concurrent.futures import ThreadPoolExecutor

files = ["meeting1.wav", "meeting2.wav", "meeting3.wav"]
with ThreadPoolExecutor(max_workers=3) as executor:
    results = list(executor.map(flow.process_audio_file, files))
```

### 2. キャッシュの活用

```python
# 文字起こし結果をキャッシュ
import hashlib

def get_cache_key(file_path):
    with open(file_path, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()
```

### 3. リソース管理

```python
# メモリ使用量を監視
import psutil

def check_memory():
    memory = psutil.virtual_memory()
    if memory.percent > 80:
        logger.warning("メモリ使用量が高いです")
```

## 🔒 セキュリティ考慮事項

### 1. APIキーの保護

```bash
# .envファイルを.gitignoreに追加
echo ".env" >> .gitignore

# 環境変数の確認
echo $OPENAI_API_KEY  # 空の場合は設定されていません
```

### 2. 音声ファイルの管理

```python
# 機密情報を含む音声ファイルの自動削除
import os
import time

def cleanup_sensitive_files(directory, max_age_hours=24):
    current_time = time.time()
    for file in os.listdir(directory):
        file_path = os.path.join(directory, file)
        if os.path.isfile(file_path):
            file_age = current_time - os.path.getctime(file_path)
            if file_age > max_age_hours * 3600:
                os.remove(file_path)
                logger.info(f"古いファイルを削除: {file}")
```

## 🎓 学習リソース

### 関連ドキュメント

1. [OpenAI Whisper API](https://platform.openai.com/docs/guides/speech-to-text)
2. [OpenAI GPT API](https://platform.openai.com/docs/guides/text-generation)
3. [Slack Web API](https://api.slack.com/web)
4. [Python音声処理](https://docs.python.org/3/library/wave.html)

### サンプルコード

```python
# 基本的な使用例
from complete_meeting_flow import CompleteMeetingFlow

flow = CompleteMeetingFlow()
result = flow.process_apudio_file("meeting.wav", "会議名")
print(result)
```

## 📞 サポート

### 問題報告

問題が発生した場合は、以下の情報を含めて報告してください：

1. エラーメッセージの全文
2. 実行したコマンド
3. 使用したファイル名
4. システム環境（OS、Python版など）

### ログの確認

```bash
# ログファイルの確認
tail -f complete_meeting_flow.log

# エラーログの検索
grep "ERROR" complete_meeting_flow.log
```

---

## 🎉 まとめ

このシステムを使用することで、会議の録音から議事録の生成、Slack投稿まで一連の流れを完全に自動化できます。

### ✅ 実装完了機能

1. **録音機能** - 音声を自動録音
2. **文字起こし** - 高精度な文字起こし
3. **議事録生成** - 構造化された議事録
4. **Slack投稿** - 長文はセクション分割して投稿
5. **エラーハンドリング** - 適切なエラー処理
6. **ログ機能** - 詳細なログ出力

### 🚀 今後の拡張可能性

1. **リアルタイム処理** - 会議中のリアルタイム文字起こし
2. **多言語対応** - 英語、中国語などの多言語対応
3. **音声認識** - より高精度な音声認識
4. **AI要約** - 人工知能による要約生成
5. **クラウド展開** - クラウド環境での展開

初心者の方でも、このガイドに従って設定すれば、すぐに使用開始できます。

何かご質問やご不明な点がございましたら、お気軽にお聞きください！