"""
デモ用の議事録自動化システム
対話式入力なしで自動実行
"""

import os
import time
from datetime import datetime
from typing import Optional, List, Dict
import logging

from audio_recorder_sounddevice import AudioRecorderSoundDevice
from whisper_client import WhisperClient
from gpt_formatter import GPTFormatter
from slack_poster import SlackPoster

# ログ設定
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DemoAutoMinutesSystem:
    def __init__(self, 
                 output_dir: str = "recordings",
                 openai_api_key: Optional[str] = None,
                 slack_webhook_url: Optional[str] = None,
                 slack_bot_token: Optional[str] = None):
        """
        デモ用議事録自動化システムを初期化
        """
        self.output_dir = output_dir
        
        # 各コンポーネントを初期化
        self.audio_recorder = AudioRecorderSoundDevice()
        self.whisper_client = WhisperClient(api_key=openai_api_key)
        self.gpt_formatter = GPTFormatter(api_key=openai_api_key)
        self.slack_poster = SlackPoster(
            webhook_url=slack_webhook_url,
            bot_token=slack_bot_token
        )
        
        # 出力ディレクトリを作成
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            logger.info(f"出力ディレクトリを作成しました: {self.output_dir}")
        
        logger.info("デモ議事録自動化システム初期化完了")
    
    def run_demo(self, 
                 duration_seconds: int = 10,
                 meeting_title: Optional[str] = None,
                 participants: Optional[List[str]] = None,
                 slack_channel: str = "#general") -> Dict[str, str]:
        """
        デモ実行（対話式入力なし）
        """
        try:
            # タイムスタンプでファイル名を生成
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            base_name = f"demo_meeting_{timestamp}"
            
            # ファイルパスを設定
            audio_file = os.path.join(self.output_dir, f"{base_name}.wav")
            transcript_file = os.path.join(self.output_dir, f"{base_name}_transcript.txt")
            minutes_file = os.path.join(self.output_dir, f"{base_name}_minutes.md")
            
            print(f"\n🎯 デモ議事録自動化を開始します（{duration_seconds}秒間）")
            print("=" * 60)
            
            # ステップ1: 録音
            print(f"\n🎤 ステップ1: 録音開始（{duration_seconds}秒間）")
            print("マイクに向かって話してください...")
            
            self.audio_recorder.record_for_duration(audio_file, duration_seconds)
            print(f"✅ 録音完了: {audio_file}")
            
            # ステップ2: 文字起こし
            print(f"\n📝 ステップ2: 文字起こし中...")
            transcript_text = self.whisper_client.transcribe_audio(audio_file)
            print("✅ 文字起こし完了")
            
            # 文字起こし結果を表示
            print("\n📄 文字起こし結果:")
            print("-" * 40)
            print(transcript_text)
            print("-" * 40)
            
            # ステップ3: GPT整形
            print(f"\n🤖 ステップ3: 議事録整形中...")
            
            formatted_result = self.gpt_formatter.format_meeting_minutes(
                transcript_text=transcript_text,
                meeting_title=meeting_title or f"デモ会議 {datetime.now().strftime('%Y年%m月%d日')}",
                participants=participants or ["デモ参加者"],
                meeting_date=datetime.now().strftime("%Y年%m月%d日")
            )
            
            print("✅ 議事録整形完了")
            
            # 整形された議事録を表示
            print("\n📋 整形された議事録:")
            print("=" * 60)
            print(formatted_result['formatted_minutes'])
            print("=" * 60)
            
            # ステップ4: Slack投稿（オプション）
            print(f"\n📤 ステップ4: Slack投稿中... (チャンネル: {slack_channel})")
            
            try:
                slack_success = self.slack_poster.post_meeting_minutes(
                    formatted_minutes=formatted_result['formatted_minutes'],
                    channel=slack_channel,
                    meeting_title=formatted_result['meeting_title']
                )
                
                if slack_success:
                    print("✅ Slack投稿完了")
                else:
                    print("❌ Slack投稿失敗（Webhook URLを確認してください）")
            except Exception as e:
                print(f"❌ Slack投稿エラー: {str(e)}")
                slack_success = False
            
            # ファイル保存
            with open(transcript_file, 'w', encoding='utf-8') as f:
                f.write(transcript_text)
            
            self.gpt_formatter.save_formatted_minutes(formatted_result, minutes_file)
            
            print(f"\n💾 ファイル保存完了:")
            print(f"  録音ファイル: {audio_file}")
            print(f"  文字起こし: {transcript_file}")
            print(f"  議事録: {minutes_file}")
            
            # 結果を返す
            result = {
                'audio_file': audio_file,
                'transcript_file': transcript_file,
                'minutes_file': minutes_file,
                'transcript_text': transcript_text,
                'formatted_minutes': formatted_result['formatted_minutes'],
                'slack_success': slack_success,
                'duration': duration_seconds,
                'timestamp': datetime.now().isoformat()
            }
            
            print("\n🎉 デモ議事録自動化が完了しました！")
            return result
            
        except Exception as e:
            logger.error(f"デモ実行中にエラーが発生しました: {str(e)}")
            raise

def main():
    """
    デモ実行
    """
    import sys
    
    try:
        # システムを初期化
        system = DemoAutoMinutesSystem()
        
        # デモ実行
        duration = int(sys.argv[1]) if len(sys.argv) > 1 else 10
        channel = sys.argv[2] if len(sys.argv) > 2 else "#general"
        
        result = system.run_demo(
            duration_seconds=duration,
            slack_channel=channel
        )
        
        print(f"\n📊 処理結果:")
        print(f"  録音時間: {result['duration']}秒")
        print(f"  Slack投稿: {'成功' if result['slack_success'] else '失敗'}")
        print(f"  処理完了時刻: {result['timestamp']}")
        
    except Exception as e:
        print(f"❌ エラーが発生しました: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
