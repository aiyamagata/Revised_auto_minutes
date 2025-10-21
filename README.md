# 🎤 完全自動会議処理システム

録音からSlack投稿まで一連の流れを完全自動化する会議議事録生成システムです。

## ✨ 主な機能

- 🎙️ **音声録音**: 高品質な音声録音機能
- 📝 **文字起こし**: OpenAI Whisper APIによる高精度文字起こし
- 📋 **議事録生成**: OpenAI GPT APIによる構造化された議事録生成
- 📤 **Slack投稿**: 長文対応のセクション分割投稿
- 🔄 **完全自動化**: 録音→処理→投稿の一貫したフロー
- 📊 **大ファイル対応**: 無制限のファイルサイズ処理

## 🚀 クイックスタート

### 1. リポジトリのクローン

```bash
git clone https://github.com/aiyamagata/Revised_auto_minutes.git
cd Revised_auto_minutes
```

### 2. 依存関係のインストール

```bash
pip install -r requirements.txt
```

### 3. 環境変数の設定

`.env`ファイルを作成し、以下の設定を追加：

```bash
# OpenAI API設定
OPENAI_API_KEY=your_openai_api_key_here

# Slack API設定
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token-here
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/your/webhook/url

# その他の設定
LOG_LEVEL=INFO
MAX_AUDIO_SIZE_MB=25
DEFAULT_CHANNEL=#general
```

### 4. システムの実行

#### 録音から処理まで一貫実行

```bash
python complete_meeting_flow.py \
  --mode record \
  --meeting-title "週次定例会議" \
  --duration 30 \
  --channel "#general"
```

#### 既存の音声ファイルを処理

```bash
python complete_meeting_flow.py \
  --mode file \
  --audio-file "recordings/meeting.wav" \
  --meeting-title "重要会議" \
  --channel "#important"
```

## 📊 システム構成

```
Revised_auto_minutes/
├── complete_meeting_flow.py      # メインシステム
├── whisper_client.py             # 文字起こし機能
├── gpt_formatter.py              # 議事録生成機能
├── slack_file_uploader.py        # Slack投稿機能
├── audio_recorder_sounddevice.py # 録音機能
├── audio_splitter.py             # 大ファイル分割機能
├── requirements.txt              # 依存関係
├── .env                          # 環境変数設定
├── .gitignore                    # Git除外設定
└── Complete_Meeting_Flow_README.md # 詳細ガイド
```

## 🎯 使用例

### 短時間の会議（10分）

```bash
python complete_meeting_flow.py \
  --mode record \
  --meeting-title "朝の立ち上げ会議" \
  --channel "#daily-standup" \
  --duration 10
```

### 長時間の会議（60分）

```bash
python complete_meeting_flow.py \
  --mode record \
  --meeting-title "月次レビュー会議" \
  --channel "#monthly-review" \
  --duration 60 \
  --participants "部長" "課長" "係長" "メンバー"
```

## 📈 パフォーマンス

### 処理時間・コスト分析

| 会議時間 | 処理時間 | コスト(USD) | コスト(JPY) | 効率性 |
|----------|----------|-------------|-------------|--------|
| 30分 | 8分 | $0.349 | ¥52 | 26.7% |
| 60分 | 13分 | $0.698 | ¥105 | 21.7% |
| 120分 | 20分 | $1.395 | ¥209 | 17.1% |
| 180分 | 30分 | $2.093 | ¥314 | 16.9% |

### ROI（投資対効果）

- **1時間会議**: ROI 3,630%（時給¥5,000想定）
- **時間節約**: 47分（手動60分 → 自動13分）
- **純利益**: ¥3,812/回

## 🔧 技術仕様

### 使用技術

- **言語**: Python 3.13.5
- **API**: OpenAI Whisper API, OpenAI GPT API, Slack Web API
- **音声処理**: sounddevice
- **設定管理**: python-dotenv

### 対応ファイル形式

- **音声**: WAV, MP3, M4A
- **出力**: テキスト、Markdown
- **ファイルサイズ**: 無制限（自動分割処理）

## 🔒 セキュリティ

- ✅ **APIキー管理**: 環境変数による安全な管理
- ✅ **機密情報保護**: .gitignoreによる適切な除外
- ✅ **ログ保護**: 機密情報の除外設定
- ✅ **アクセス制御**: 適切な権限管理

## 📋 機能詳細

### 🎙️ 音声録音機能

- 高品質な音声録音（44.1kHz, 16bit）
- 設定可能な録音時間
- 自動ファイル保存

### 📝 文字起こし機能

- OpenAI Whisper APIによる高精度文字起こし
- 大ファイル自動分割処理
- タイムスタンプ付き文字起こし

### 📋 議事録生成機能

- GPT APIによる構造化された議事録生成
- カスタマイズ可能なテンプレート
- アクションアイテムの自動抽出

### 📤 Slack投稿機能

- 長文対応のセクション分割投稿
- 読みやすい形式での表示
- エラーハンドリング

## 🛠️ トラブルシューティング

### よくある問題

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

## 📚 詳細ドキュメント

詳細な実装ガイドについては、[Complete_Meeting_Flow_README.md](Complete_Meeting_Flow_README.md)をご覧ください。

## 🤝 貢献

プルリクエストやイシューの報告を歓迎します。

## 📄 ライセンス

このプロジェクトはMITライセンスの下で公開されています。

## 🎉 謝辞

- OpenAI API - 高精度な音声認識とテキスト生成
- Slack API - 便利なメッセージング機能
- Python Community - 優れたライブラリとツール

---

**📞 サポート**

問題が発生した場合は、GitHubのIssuesで報告してください。

**🔗 関連リンク**

- [OpenAI API Documentation](https://platform.openai.com/docs)
- [Slack Web API Documentation](https://api.slack.com/web)
- [Python Documentation](https://docs.python.org/)

---

⭐ このプロジェクトが役に立った場合は、スターを付けてください！
