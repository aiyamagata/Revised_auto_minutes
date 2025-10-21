#!/usr/bin/env python3
"""
Slack Web APIを使用したファイルアップロード機能
要約テキストをSlackに投稿し、長文はファイルとしてアップロード
"""

import os
import tempfile
import requests
from typing import Optional, Dict, Any, List
import logging
from datetime import datetime
import json
import time

# .envファイルの読み込み
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenvがインストールされていない場合は無視

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SlackFileUploader:
    """
    Slack Web APIを使用したファイルアップロードクラス
    """
    
    def __init__(self, bot_token: Optional[str] = None):
        """
        SlackFileUploaderを初期化
        
        Args:
            bot_token: Slack Bot Token（環境変数SLACK_BOT_TOKENから取得）
        """
        self.bot_token = bot_token or os.getenv('SLACK_BOT_TOKEN')
        if not self.bot_token:
            raise ValueError("Slack Bot Tokenが設定されていません。環境変数SLACK_BOT_TOKENを設定するか、bot_tokenパラメータを渡してください。")
        
        self.api_base_url = "https://slack.com/api"
        self.headers = {
            "Authorization": f"Bearer {self.bot_token}",
            "Content-Type": "application/json"
        }
        
        logger.info("SlackFileUploader初期化完了")
    
    def upload_meeting_minutes(self, 
                             minutes_text: str, 
                             channel: str, 
                             meeting_title: str = "会議議事録") -> dict:
        """
        議事録をSlackに投稿（長文対応）
        
        Args:
            minutes_text: 議事録テキスト
            channel: 投稿先チャンネル
            meeting_title: 会議タイトル
            
        Returns:
            投稿結果の辞書
        """
        try:
            logger.info(f"議事録投稿開始: {meeting_title}")
            
            # 長文の場合は分割して投稿
            if len(minutes_text) > 3000:
                return self._post_long_minutes(minutes_text, channel, meeting_title)
            else:
                # 短文の場合は通常投稿
                return self.post_text_or_file(minutes_text, channel, meeting_title)
                
        except Exception as e:
            logger.error(f"議事録投稿中にエラーが発生しました: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _post_long_minutes(self, 
                          minutes_text: str, 
                          channel: str, 
                          meeting_title: str) -> dict:
        """
        長文議事録を分割して投稿
        
        Args:
            minutes_text: 議事録テキスト
            channel: 投稿先チャンネル
            meeting_title: 会議タイトル
            
        Returns:
            投稿結果の辞書
        """
        try:
            # 議事録を論理的なセクションに分割
            sections = self._split_minutes_by_sections(minutes_text)
            
            if not sections:
                # セクション分割に失敗した場合は通常の分割
                return self._post_text_in_chunks(minutes_text, channel, meeting_title)
            
            # 最初のメッセージを投稿（ヘッダー）
            header = self._create_meeting_header(meeting_title, len(sections))
            header_result = self._post_message(header, channel)
            
            if not header_result['success']:
                return header_result
            
            # 各セクションを順番に投稿
            posted_sections = []
            for i, section in enumerate(sections, 1):
                section_text = f"📋 **{section['title']}**\n\n{section['content']}"
                section_result = self._post_message(section_text, channel)
                
                if section_result['success']:
                    posted_sections.append(section['title'])
                    time.sleep(1)  # 投稿間隔を空ける
                else:
                    logger.warning(f"セクション投稿失敗: {section['title']}")
            
            # 完了メッセージを投稿
            completion_msg = self._create_completion_message(meeting_title, posted_sections)
            self._post_message(completion_msg, channel)
            
            logger.info(f"議事録投稿完了: {len(posted_sections)}セクション")
            
            return {
                'success': True,
                'type': 'multi_section',
                'sections_posted': len(posted_sections),
                'total_sections': len(sections),
                'message_ts': header_result.get('message_ts')
            }
            
        except Exception as e:
            logger.error(f"長文議事録投稿中にエラーが発生しました: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _split_minutes_by_sections(self, minutes_text: str) -> list:
        """
        議事録をセクション別に分割
        
        Args:
            minutes_text: 議事録テキスト
            
        Returns:
            セクションのリスト
        """
        try:
            sections = []
            lines = minutes_text.split('\n')
            current_section = None
            current_content = []
            
            for line in lines:
                # セクションヘッダーを検出（## で始まる行）
                if line.strip().startswith('## '):
                    # 前のセクションを保存
                    if current_section:
                        sections.append({
                            'title': current_section,
                            'content': '\n'.join(current_content).strip()
                        })
                    
                    # 新しいセクションを開始
                    current_section = line.strip()[3:].strip()  # ## を除去
                    current_content = []
                else:
                    # コンテンツを追加
                    current_content.append(line)
            
            # 最後のセクションを保存
            if current_section:
                sections.append({
                    'title': current_section,
                    'content': '\n'.join(current_content).strip()
                })
            
            # セクションが少ない場合は通常分割にフォールバック
            if len(sections) <= 1:
                return []
            
            return sections
            
        except Exception as e:
            logger.error(f"セクション分割中にエラーが発生しました: {e}")
            return []
    
    def _post_text_in_chunks(self, 
                            text: str, 
                            channel: str, 
                            title: str,
                            chunk_size: int = 2800) -> dict:
        """
        テキストをチャンクに分割して投稿
        
        Args:
            text: 投稿テキスト
            channel: 投稿先チャンネル
            title: タイトル
            chunk_size: チャンクサイズ
            
        Returns:
            投稿結果の辞書
        """
        try:
            chunks = self._split_text_into_chunks(text, chunk_size)
            
            if not chunks:
                return {'success': False, 'error': 'テキストの分割に失敗しました'}
            
            # ヘッダーメッセージを投稿
            header = f"📝 **{title}**\n\n📊 全{len(chunks)}部に分けて投稿します"
            header_result = self._post_message(header, channel)
            
            if not header_result['success']:
                return header_result
            
            # 各チャンクを投稿
            posted_chunks = 0
            for i, chunk in enumerate(chunks, 1):
                chunk_text = f"📄 **{title}** (第{i}部/{len(chunks)}部)\n\n{chunk}"
                chunk_result = self._post_message(chunk_text, channel)
                
                if chunk_result['success']:
                    posted_chunks += 1
                    time.sleep(1)  # 投稿間隔を空ける
                else:
                    logger.warning(f"チャンク投稿失敗: 第{i}部")
            
            # 完了メッセージを投稿
            completion_msg = f"✅ **{title}** の投稿が完了しました (全{posted_chunks}部)"
            self._post_message(completion_msg, channel)
            
            logger.info(f"テキスト分割投稿完了: {posted_chunks}/{len(chunks)}チャンク")
            
            return {
                'success': True,
                'type': 'multi_chunk',
                'chunks_posted': posted_chunks,
                'total_chunks': len(chunks),
                'message_ts': header_result.get('message_ts')
            }
            
        except Exception as e:
            logger.error(f"テキスト分割投稿中にエラーが発生しました: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _create_meeting_header(self, meeting_title: str, section_count: int) -> str:
        """会議ヘッダーメッセージを作成"""
        return f"📝 **{meeting_title}**\n\n📊 議事録を{section_count}セクションに分けて投稿します"
    
    def _create_completion_message(self, meeting_title: str, posted_sections: list) -> str:
        """完了メッセージを作成"""
        sections_list = "\n".join([f"  • {section}" for section in posted_sections])
        return f"✅ **{meeting_title}** の投稿が完了しました\n\n📋 投稿されたセクション:\n{sections_list}"
    
    def _post_message(self, text: str, channel: str) -> dict:
        """
        テキストメッセージをSlackに投稿
        
        Args:
            text: 投稿するテキスト
            channel: 投稿先チャンネル
            
        Returns:
            投稿結果の辞書
        """
        try:
            payload = {
                "channel": channel,
                "text": text
            }
            
            response = requests.post(
                f"{self.api_base_url}/chat.postMessage",
                headers=self.headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("ok"):
                    logger.info(f"テキストメッセージを投稿しました: {channel}")
                    return {
                        "success": True,
                        "message_ts": result.get("ts")
                    }
                else:
                    logger.error(f"テキストメッセージ投稿に失敗しました: {result.get('error')}")
                    return {
                        "success": False,
                        "error": result.get("error")
                    }
            else:
                logger.error(f"テキストメッセージ投稿API呼び出しに失敗しました: {response.status_code}")
                return {
                    "success": False,
                    "error": f"HTTP {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"テキストメッセージ投稿中にエラーが発生しました: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _split_text_into_chunks(self, text: str, chunk_size: int) -> list:
        """
        テキストを指定されたサイズのチャンクに分割
        
        Args:
            text: 分割するテキスト
            chunk_size: チャンクサイズ
            
        Returns:
            分割されたチャンクのリスト
        """
        try:
            chunks = []
            lines = text.split('\n')
            current_chunk = ""
            
            for line in lines:
                # 現在のチャンクに追加した場合の長さをチェック
                if len(current_chunk) + len(line) + 1 <= chunk_size:
                    current_chunk += line + '\n'
                else:
                    # 現在のチャンクを保存
                    if current_chunk:
                        chunks.append(current_chunk.strip())
                    
                    # 新しいチャンクを開始
                    if len(line) <= chunk_size:
                        current_chunk = line + '\n'
                    else:
                        # 行がチャンクサイズを超える場合は強制分割
                        chunks.append(current_chunk.strip())
                        current_chunk = ""
                        
                        # 行を強制分割
                        words = line.split(' ')
                        temp_line = ""
                        for word in words:
                            if len(temp_line) + len(word) + 1 <= chunk_size:
                                temp_line += word + ' '
                            else:
                                if temp_line:
                                    chunks.append(temp_line.strip())
                                temp_line = word + ' '
                        
                        current_chunk = temp_line + '\n'
            
            # 最後のチャンクを追加
            if current_chunk.strip():
                chunks.append(current_chunk.strip())
            
            return chunks
            
        except Exception as e:
            logger.error(f"テキスト分割中にエラーが発生しました: {e}")
            return []
    
    def post_text_or_file(self, 
                         text: str, 
                         channel: str, 
                         title: str = "議事録",
                         max_text_length: int = 3000,
                         filename_prefix: str = "meeting_minutes") -> Dict[str, Any]:
        """
        テキストを投稿し、長文の場合はファイルとしてアップロード
        
        Args:
            text: 投稿するテキスト
            channel: 投稿先チャンネル
            title: タイトル
            max_text_length: テキスト投稿の最大文字数
            filename_prefix: ファイル名のプレフィックス
            
        Returns:
            投稿結果の辞書
        """
        try:
            # テキストの長さをチェック
            if len(text) <= max_text_length:
                # 短いテキストは直接投稿
                return self._post_text_message(text, channel, title)
            else:
                # 長いテキストはファイルとしてアップロード
                return self._upload_file_and_post(text, channel, title, filename_prefix)
                
        except Exception as e:
            logger.error(f"テキスト投稿中にエラーが発生しました: {e}")
            return {"success": False, "error": str(e)}
    
    def _post_text_message(self, text: str, channel: str, title: str) -> Dict[str, Any]:
        """
        テキストメッセージを投稿
        
        Args:
            text: 投稿するテキスト
            channel: 投稿先チャンネル
            title: タイトル
            
        Returns:
            投稿結果の辞書
        """
        try:
            # Slack用のメッセージ形式に整形
            formatted_text = self._format_text_for_slack(text, title)
            
            payload = {
                "channel": channel,
                "text": f"📝 {title}",
                "blocks": formatted_text
            }
            
            response = requests.post(
                f"{self.api_base_url}/chat.postMessage",
                headers=self.headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("ok"):
                    logger.info(f"テキストメッセージを投稿しました: {channel}")
                    return {"success": True, "message_ts": result.get("ts"), "type": "text"}
                else:
                    logger.error(f"テキストメッセージ投稿に失敗しました: {result.get('error')}")
                    return {"success": False, "error": result.get("error")}
            else:
                logger.error(f"Slack API呼び出しに失敗しました: {response.status_code}")
                return {"success": False, "error": f"HTTP {response.status_code}"}
                
        except Exception as e:
            logger.error(f"テキストメッセージ投稿中にエラーが発生しました: {e}")
            return {"success": False, "error": str(e)}
    
    def _upload_file_and_post(self, text: str, channel: str, title: str, filename_prefix: str) -> Dict[str, Any]:
        """
        ファイルをアップロードして投稿
        
        Args:
            text: アップロードするテキスト
            channel: 投稿先チャンネル
            title: タイトル
            filename_prefix: ファイル名のプレフィックス
            
        Returns:
            投稿結果の辞書
        """
        try:
            # 一時ファイルを作成
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{filename_prefix}_{timestamp}.txt"
            
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', suffix='.txt', delete=False) as temp_file:
                temp_file.write(text)
                temp_file_path = temp_file.name
            
            try:
                # ファイルをアップロード
                upload_result = self._upload_file(temp_file_path, channel, filename, title)
                
                if upload_result["success"]:
                    logger.info(f"ファイルをアップロードしました: {filename}")
                    return {"success": True, "file_id": upload_result.get("file_id"), "type": "file"}
                else:
                    return {"success": False, "error": upload_result.get("error")}
                    
            finally:
                # 一時ファイルを削除
                os.unlink(temp_file_path)
                
        except Exception as e:
            logger.error(f"ファイルアップロード中にエラーが発生しました: {e}")
            return {"success": False, "error": str(e)}
    
    def _upload_file(self, file_path: str, channel: str, filename: str, title: str) -> Dict[str, Any]:
        """
        ファイルをSlackにアップロード
        
        Args:
            file_path: アップロードするファイルのパス
            channel: 投稿先チャンネル
            filename: ファイル名
            title: タイトル
            
        Returns:
            アップロード結果の辞書
        """
        try:
            # ファイルアップロード用のヘッダー
            upload_headers = {
                "Authorization": f"Bearer {self.bot_token}"
            }
            
            # ファイルを読み込み
            with open(file_path, 'rb') as file:
                files = {
                    'file': (filename, file, 'text/plain')
                }
                
                data = {
                    'channels': channel,
                    'title': title,
                    'initial_comment': f"📝 {title}の詳細は添付ファイルをご確認ください。"
                }
                
                response = requests.post(
                    f"{self.api_base_url}/files.upload",
                    headers=upload_headers,
                    files=files,
                    data=data,
                    timeout=60
                )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("ok"):
                    file_id = result.get("file", {}).get("id")
                    return {"success": True, "file_id": file_id}
                else:
                    logger.error(f"ファイルアップロードに失敗しました: {result.get('error')}")
                    return {"success": False, "error": result.get("error")}
            else:
                logger.error(f"ファイルアップロードAPI呼び出しに失敗しました: {response.status_code}")
                return {"success": False, "error": f"HTTP {response.status_code}"}
                
        except Exception as e:
            logger.error(f"ファイルアップロード中にエラーが発生しました: {e}")
            return {"success": False, "error": str(e)}
    
    def _format_text_for_slack(self, text: str, title: str) -> List[Dict[str, Any]]:
        """
        テキストをSlack用のブロック形式に整形
        
        Args:
            text: 整形するテキスト
            title: タイトル
            
        Returns:
            Slackブロック形式のリスト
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
                        "text": f"📅 作成日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                    }
                ]
            },
            {
                "type": "divider"
            }
        ]
        
        # テキストを分割して追加（Slackの制限に対応）
        text_chunks = self._split_text(text, 3000)
        
        for i, chunk in enumerate(text_chunks):
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"```{chunk}```"
                }
            })
            
            # 最後のチャンクでない場合は区切り線を追加
            if i < len(text_chunks) - 1:
                blocks.append({"type": "divider"})
        
        return blocks
    
    def _split_text(self, text: str, max_length: int) -> List[str]:
        """
        長いテキストを指定された長さで分割
        
        Args:
            text: 分割するテキスト
            max_length: 最大長
            
        Returns:
            分割されたテキストのリスト
        """
        chunks = []
        current_chunk = ""
        
        lines = text.split('\n')
        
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
    
    def upload_meeting_minutes(self, 
                             minutes_text: str, 
                             channel: str, 
                             meeting_title: str = "会議議事録",
                             max_text_length: int = 3000) -> Dict[str, Any]:
        """
        議事録をSlackに投稿（テキストまたはファイル）
        
        Args:
            minutes_text: 議事録テキスト
            channel: 投稿先チャンネル
            meeting_title: 会議タイトル
            max_text_length: テキスト投稿の最大文字数
            
        Returns:
            投稿結果の辞書
        """
        try:
            logger.info(f"議事録をSlackに投稿中: {meeting_title}")
            
            result = self.post_text_or_file(
                text=minutes_text,
                channel=channel,
                title=meeting_title,
                max_text_length=max_text_length,
                filename_prefix="meeting_minutes"
            )
            
            if result["success"]:
                if result["type"] == "text":
                    logger.info("✅ 議事録をテキストメッセージとして投稿しました")
                else:
                    logger.info("✅ 議事録をファイルとしてアップロードしました")
            else:
                logger.error(f"❌ 議事録投稿に失敗しました: {result.get('error')}")
            
            return result
            
        except Exception as e:
            logger.error(f"議事録投稿中にエラーが発生しました: {e}")
            return {"success": False, "error": str(e)}
    
    def test_connection(self) -> bool:
        """
        Slack接続をテスト
        
        Returns:
            接続成功の可否
        """
        try:
            response = requests.post(
                f"{self.api_base_url}/auth.test",
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("ok"):
                    logger.info(f"✅ Slack接続成功: {result.get('user')}")
                    return True
                else:
                    logger.error(f"❌ Slack認証失敗: {result.get('error')}")
                    return False
            else:
                logger.error(f"❌ Slack API呼び出し失敗: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Slack接続テストエラー: {e}")
            return False

def post_summary_to_slack(text: str, 
                         channel: str, 
                         title: str = "議事録",
                         max_text_length: int = 3000,
                         bot_token: Optional[str] = None) -> Dict[str, Any]:
    """
    要約テキストをSlackに投稿する便利関数
    
    Args:
        text: 投稿するテキスト
        channel: 投稿先チャンネル
        title: タイトル
        max_text_length: テキスト投稿の最大文字数
        bot_token: Slack Bot Token
        
    Returns:
        投稿結果の辞書
    """
    try:
        uploader = SlackFileUploader(bot_token)
        return uploader.post_text_or_file(text, channel, title, max_text_length)
    except Exception as e:
        logger.error(f"要約テキスト投稿中にエラーが発生しました: {e}")
        return {"success": False, "error": str(e)}

def upload_meeting_minutes_file(minutes_text: str, 
                               channel: str, 
                               meeting_title: str = "会議議事録",
                               bot_token: Optional[str] = None) -> Dict[str, Any]:
    """
    議事録をファイルとしてSlackにアップロードする便利関数
    
    Args:
        minutes_text: 議事録テキスト
        channel: 投稿先チャンネル
        meeting_title: 会議タイトル
        bot_token: Slack Bot Token
        
    Returns:
        アップロード結果の辞書
    """
    try:
        uploader = SlackFileUploader(bot_token)
        return uploader.upload_meeting_minutes(minutes_text, channel, meeting_title)
    except Exception as e:
        logger.error(f"議事録ファイルアップロード中にエラーが発生しました: {e}")
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    # テスト用のサンプルコード
    import sys
    
    if len(sys.argv) < 3:
        print("使用方法: python slack_file_uploader.py <テキストファイルパス> <チャンネル名> [タイトル]")
        sys.exit(1)
    
    text_file = sys.argv[1]
    channel = sys.argv[2]
    title = sys.argv[3] if len(sys.argv) > 3 else "テスト議事録"
    
    try:
        # テキストファイルを読み込み
        with open(text_file, 'r', encoding='utf-8') as f:
            text_content = f.read()
        
        # SlackFileUploaderのインスタンス作成
        uploader = SlackFileUploader()
        
        # 接続テスト
        print("Slack接続をテスト中...")
        if uploader.test_connection():
            print("✅ Slack接続成功")
        else:
            print("❌ Slack接続失敗")
            sys.exit(1)
        
        # 議事録を投稿
        print(f"議事録をSlackに投稿中... (チャンネル: {channel})")
        result = uploader.upload_meeting_minutes(
            minutes_text=text_content,
            channel=channel,
            meeting_title=title
        )
        
        if result["success"]:
            print("✅ 議事録の投稿が完了しました")
            print(f"投稿タイプ: {result['type']}")
        else:
            print("❌ 議事録の投稿に失敗しました")
            print(f"エラー: {result.get('error')}")
        
    except Exception as e:
        print(f"エラーが発生しました: {str(e)}")
        sys.exit(1)
