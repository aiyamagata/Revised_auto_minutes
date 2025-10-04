"""
Slack APIを使った議事録投稿機能
整形された議事録をSlackチャンネルに投稿するクラス
"""

import os
import requests
from typing import Optional, List, Dict
import logging
from datetime import datetime

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SlackPoster:
    def __init__(self, 
                 webhook_url: Optional[str] = None,
                 bot_token: Optional[str] = None):
        """
        SlackPosterを初期化
        
        Args:
            webhook_url: Slack Webhook URL（環境変数SLACK_WEBHOOK_URLから取得）
            bot_token: Slack Bot Token（環境変数SLACK_BOT_TOKENから取得）
        """
        self.webhook_url = webhook_url or os.getenv('SLACK_WEBHOOK_URL')
        self.bot_token = bot_token or os.getenv('SLACK_BOT_TOKEN')
        
        if not self.webhook_url and not self.bot_token:
            raise ValueError("Slack Webhook URLまたはBot Tokenが設定されていません。")
        
        logger.info("SlackPoster初期化完了")
    
    def post_meeting_minutes(self, 
                           formatted_minutes: str,
                           channel: str = "#general",
                           meeting_title: Optional[str] = None) -> bool:
        """
        議事録をSlackに投稿
        
        Args:
            formatted_minutes: 整形された議事録テキスト
            channel: 投稿先チャンネル
            meeting_title: 会議タイトル
            
        Returns:
            投稿成功の可否
        """
        try:
            if self.webhook_url:
                return self._post_via_webhook(formatted_minutes, channel, meeting_title)
            elif self.bot_token:
                return self._post_via_bot_api(formatted_minutes, channel, meeting_title)
            else:
                raise ValueError("Slack Webhook URLまたはBot Tokenが設定されていません。")
                
        except Exception as e:
            logger.error(f"Slack投稿中にエラーが発生しました: {str(e)}")
            raise
    
    def _post_via_webhook(self, 
                         formatted_minutes: str, 
                         channel: str, 
                         meeting_title: Optional[str]) -> bool:
        """
        Webhookを使用してSlackに投稿
        """
        try:
            # メッセージを整形
            title = meeting_title or "会議議事録"
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Slack用のメッセージ形式に整形
            slack_message = self._format_for_slack(formatted_minutes, title, timestamp)
            
            # Webhookに送信
            payload = {
                "channel": channel,
                "text": f"📝 {title}",
                "blocks": slack_message
            }
            
            response = requests.post(
                self.webhook_url,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                logger.info(f"議事録をSlackに投稿しました: {channel}")
                return True
            else:
                logger.error(f"Slack投稿に失敗しました: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Webhook投稿中にエラーが発生しました: {str(e)}")
            raise
    
    def _post_via_bot_api(self, 
                         formatted_minutes: str, 
                         channel: str, 
                         meeting_title: Optional[str]) -> bool:
        """
        Bot APIを使用してSlackに投稿
        """
        try:
            # メッセージを整形
            title = meeting_title or "会議議事録"
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Slack用のメッセージ形式に整形
            slack_message = self._format_for_slack(formatted_minutes, title, timestamp)
            
            # Bot APIに送信
            url = "https://slack.com/api/chat.postMessage"
            headers = {
                "Authorization": f"Bearer {self.bot_token}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "channel": channel,
                "text": f"📝 {title}",
                "blocks": slack_message
            }
            
            response = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("ok"):
                    logger.info(f"議事録をSlackに投稿しました: {channel}")
                    return True
                else:
                    logger.error(f"Slack投稿に失敗しました: {result.get('error')}")
                    return False
            else:
                logger.error(f"Slack API呼び出しに失敗しました: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Bot API投稿中にエラーが発生しました: {str(e)}")
            raise
    
    def _format_for_slack(self, 
                         formatted_minutes: str, 
                         title: str, 
                         timestamp: str) -> List[Dict]:
        """
        議事録をSlack用のブロック形式に整形
        """
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"📝 {title}"
                }
            },
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"📅 作成日時: {timestamp}"
                    }
                ]
            },
            {
                "type": "divider"
            }
        ]
        
        # 議事録の内容を分割して追加（Slackの制限に対応）
        content_chunks = self._split_content(formatted_minutes, 3000)
        
        for i, chunk in enumerate(content_chunks):
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"```{chunk}```"
                }
            })
            
            # 最後のチャンクでない場合は区切り線を追加
            if i < len(content_chunks) - 1:
                blocks.append({"type": "divider"})
        
        return blocks
    
    def _split_content(self, content: str, max_length: int) -> List[str]:
        """
        長いテキストを指定された長さで分割
        """
        chunks = []
        current_chunk = ""
        
        lines = content.split('\n')
        
        for line in lines:
            # 現在のチャンクに新しい行を追加した場合の長さをチェック
            if len(current_chunk) + len(line) + 1 > max_length:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                    current_chunk = line
                else:
                    # 単一行が制限を超える場合は強制的に分割
                    chunks.append(line[:max_length])
                    current_chunk = line[max_length:]
            else:
                current_chunk += "\n" + line if current_chunk else line
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def post_simple_message(self, 
                           message: str, 
                           channel: str = "#general") -> bool:
        """
        シンプルなメッセージをSlackに投稿
        
        Args:
            message: 投稿するメッセージ
            channel: 投稿先チャンネル
            
        Returns:
            投稿成功の可否
        """
        try:
            if self.webhook_url:
                payload = {
                    "channel": channel,
                    "text": message
                }
                
                response = requests.post(
                    self.webhook_url,
                    json=payload,
                    timeout=30
                )
                
                return response.status_code == 200
                
            elif self.bot_token:
                url = "https://slack.com/api/chat.postMessage"
                headers = {
                    "Authorization": f"Bearer {self.bot_token}",
                    "Content-Type": "application/json"
                }
                
                payload = {
                    "channel": channel,
                    "text": message
                }
                
                response = requests.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=30
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get("ok", False)
                
            return False
            
        except Exception as e:
            logger.error(f"シンプルメッセージ投稿中にエラーが発生しました: {str(e)}")
            return False
    
    def test_connection(self) -> bool:
        """
        Slack接続をテスト
        
        Returns:
            接続成功の可否
        """
        try:
            test_message = f"🤖 議事録自動化システムの接続テスト - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            
            if self.webhook_url:
                return self.post_simple_message(test_message, "#general")
            elif self.bot_token:
                return self.post_simple_message(test_message, "#general")
            else:
                return False
                
        except Exception as e:
            logger.error(f"接続テスト中にエラーが発生しました: {str(e)}")
            return False

if __name__ == "__main__":
    # テスト用のサンプルコード
    import sys
    
    if len(sys.argv) < 2:
        print("使用方法: python slack_poster.py <議事録ファイルパス> [チャンネル名]")
        sys.exit(1)
    
    minutes_file = sys.argv[1]
    channel = sys.argv[2] if len(sys.argv) > 2 else "#general"
    
    try:
        # 議事録ファイルを読み込み
        with open(minutes_file, 'r', encoding='utf-8') as f:
            formatted_minutes = f.read()
        
        # SlackPosterのインスタンス作成
        poster = SlackPoster()
        
        # 接続テスト
        print("Slack接続をテスト中...")
        if poster.test_connection():
            print("✅ Slack接続成功")
        else:
            print("❌ Slack接続失敗")
            sys.exit(1)
        
        # 議事録を投稿
        print(f"議事録をSlackに投稿中... (チャンネル: {channel})")
        success = poster.post_meeting_minutes(
            formatted_minutes=formatted_minutes,
            channel=channel,
            meeting_title="テスト議事録"
        )
        
        if success:
            print("✅ 議事録の投稿が完了しました")
        else:
            print("❌ 議事録の投稿に失敗しました")
        
    except Exception as e:
        print(f"エラーが発生しました: {str(e)}")
        sys.exit(1)
