"""
GPT APIを使った議事録整形機能
文字起こしテキストを構造化された議事録に変換するクラス
"""

import os
from openai import OpenAI
from typing import Optional, Dict, List
import logging
from datetime import datetime

# .envファイルの読み込み
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenvがインストールされていない場合は無視

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GPTFormatter:
    def __init__(self, api_key: Optional[str] = None):
        """
        GPTFormatterを初期化
        
        Args:
            api_key: OpenAI APIキー。Noneの場合は環境変数OPENAI_API_KEYを使用
        """
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        if not self.api_key:
            raise ValueError("OpenAI APIキーが設定されていません。環境変数OPENAI_API_KEYを設定するか、api_keyパラメータを渡してください。")
        
        self.client = OpenAI(api_key=self.api_key)
        logger.info("GPTFormatter初期化完了")
    
    def format_meeting_minutes(self, 
                              transcript_text: str,
                              meeting_title: Optional[str] = None,
                              participants: Optional[List[str]] = None,
                              meeting_date: Optional[str] = None) -> Dict[str, str]:
        """
        文字起こしテキストを議事録フォーマットに整形
        
        Args:
            transcript_text: 文字起こしテキスト
            meeting_title: 会議タイトル（オプション）
            participants: 参加者リスト（オプション）
            meeting_date: 会議日付（オプション）
            
        Returns:
            整形された議事録の辞書
        """
        try:
            # デフォルト値を設定
            if not meeting_date:
                meeting_date = datetime.now().strftime("%Y年%m月%d日")
            
            if not meeting_title:
                meeting_title = "会議議事録"
            
            if not participants:
                participants = ["参加者情報が不明です"]
            
            # GPT APIに送信するプロンプトを作成
            system_prompt = self._create_system_prompt().format(
                meeting_title=meeting_title,
                meeting_date=meeting_date,
                participants="、".join(participants)
            )
            user_prompt = self._create_user_prompt(
                transcript_text, meeting_title, participants, meeting_date
            )
            
            logger.info("GPT APIで議事録整形を開始...")
            
            # GPT APIを呼び出し
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",  # より安価なモデルを使用
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3,  # 一貫性を保つため低めに設定
                max_tokens=2000
            )
            
            formatted_minutes = response.choices[0].message.content
            
            logger.info("議事録整形完了")
            
            # 結果を辞書形式で返す
            result = {
                'meeting_title': meeting_title,
                'meeting_date': meeting_date,
                'participants': participants,
                'transcript': transcript_text,
                'formatted_minutes': formatted_minutes,
                'timestamp': datetime.now().isoformat()
            }
            
            return result
            
        except Exception as e:
            logger.error(f"議事録整形中にエラーが発生しました: {str(e)}")
            raise
    
    def _create_system_prompt(self) -> str:
        """
        システムプロンプトを作成
        """
        return """あなたは経験豊富な秘書で、会議の文字起こしテキストを構造化された議事録に変換する専門家です。

以下の形式で議事録を作成してください：

# 会議議事録

## 基本情報
- **会議名**: {meeting_title}
- **日時**: {meeting_date}
- **参加者**: {participants}
- **場所**: [会議場所またはオンライン]

## 議題・目的
[会議の目的と主な議題を箇条書きで記載]

## 討議内容
### [議題1]
[議論の要点をまとめて記載]

### [議題2]
[議論の要点をまとめて記載]

## 決定事項
- [決定事項1]
- [決定事項2]

## アクションアイテム
| 項目 | 担当者 | 期限 | 備考 |
|------|--------|------|------|
| [アクション1] | [担当者] | [期限] | [備考] |
| [アクション2] | [担当者] | [期限] | [備考] |

## 次回会議
- **予定日時**: [次回会議の予定]
- **議題**: [次回の議題]

## その他
[その他の重要な情報や補足事項]

---
**注意事項**:
- 実際の内容がない場合は「該当なし」と記載してください
- 参加者の発言は要約して記載してください
- 重要な数値や具体的な情報は正確に記載してください
- 日本語で記載してください
- **重要**: 会議名は必ず指定された「{meeting_title}」を使用してください"""
    
    def _create_user_prompt(self, 
                           transcript_text: str, 
                           meeting_title: str, 
                           participants: List[str], 
                           meeting_date: str) -> str:
        """
        ユーザープロンプトを作成
        """
        participants_str = "、".join(participants)
        
        return f"""以下の文字起こしテキストを議事録フォーマットに整形してください。

**会議情報**:
- 会議名: {meeting_title} ← この会議名を必ず議事録に使用してください
- 日時: {meeting_date}
- 参加者: {participants_str}

**文字起こしテキスト**:
{transcript_text}

上記のシステムプロンプトに従って、構造化された議事録を作成してください。
**重要**: 議事録の会議名欄には必ず「{meeting_title}」を記載してください。"""
    
    def save_formatted_minutes(self, 
                              formatted_result: Dict[str, str], 
                              output_file: str):
        """
        整形された議事録をファイルに保存
        
        Args:
            formatted_result: format_meeting_minutesの結果
            output_file: 出力ファイルのパス
        """
        try:
            # 出力ディレクトリを作成
            output_dir = os.path.dirname(output_file)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir)
            
            # 議事録をファイルに保存
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(formatted_result['formatted_minutes'])
            
            logger.info(f"議事録を保存しました: {output_file}")
            
        except Exception as e:
            logger.error(f"議事録保存中にエラーが発生しました: {str(e)}")
            raise
    
    def extract_action_items(self, formatted_minutes: str) -> List[Dict[str, str]]:
        """
        議事録からアクションアイテムを抽出
        
        Args:
            formatted_minutes: 整形された議事録テキスト
            
        Returns:
            アクションアイテムのリスト
        """
        try:
            prompt = f"""以下の議事録からアクションアイテムを抽出し、JSON形式で返してください。

議事録:
{formatted_minutes}

以下の形式でアクションアイテムを抽出してください：
[
  {{
    "item": "アクション項目",
    "assignee": "担当者",
    "deadline": "期限",
    "notes": "備考"
  }}
]

アクションアイテムが見つからない場合は空の配列[]を返してください。"""

            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "あなたはJSONレスポンスを返す専門家です。必ず有効なJSON形式で回答してください。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=1000
            )
            
            # JSONをパース（簡単な実装）
            import json
            action_items_text = response.choices[0].message.content
            
            # JSONブロックを抽出
            start_idx = action_items_text.find('[')
            end_idx = action_items_text.rfind(']') + 1
            
            if start_idx != -1 and end_idx != 0:
                json_text = action_items_text[start_idx:end_idx]
                action_items = json.loads(json_text)
            else:
                action_items = []
            
            logger.info(f"{len(action_items)}個のアクションアイテムを抽出しました")
            return action_items
            
        except Exception as e:
            logger.error(f"アクションアイテム抽出中にエラーが発生しました: {str(e)}")
            return []

if __name__ == "__main__":
    # テスト用のサンプルコード
    import sys
    
    if len(sys.argv) < 2:
        print("使用方法: python gpt_formatter.py <文字起こしファイルパス>")
        sys.exit(1)
    
    transcript_file = sys.argv[1]
    
    try:
        # 文字起こしファイルを読み込み
        with open(transcript_file, 'r', encoding='utf-8') as f:
            transcript_text = f.read()
        
        # GPTFormatterのインスタンス作成
        formatter = GPTFormatter()
        
        # 議事録を整形
        result = formatter.format_meeting_minutes(
            transcript_text=transcript_text,
            meeting_title="テスト会議",
            participants=["田中太郎", "佐藤花子"],
            meeting_date="2024年1月15日"
        )
        
        print("=== 整形された議事録 ===")
        print(result['formatted_minutes'])
        
        # ファイルに保存
        output_file = transcript_file.replace('.txt', '_minutes.md')
        formatter.save_formatted_minutes(result, output_file)
        print(f"\n議事録を保存しました: {output_file}")
        
    except Exception as e:
        print(f"エラーが発生しました: {str(e)}")
        sys.exit(1)
