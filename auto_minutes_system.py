"""
議事録自動化システム
録音→文字起こし→GPT整形→Slack投稿の全工程を自動化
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

class AutoMinutesSystem:
    def __init__(self, 
                 output_dir: str = "recordings",
                 openai_api_key: Optional[str] = None,
                 slack_webhook_url: Optional[str] = None,
                 slack_bot_token: Optional[str] = None):
        """
        議事録自動化システムを初期化
        
        Args:
            output_dir: 録音ファイルと議事録の保存ディレクトリ
            openai_api_key: OpenAI APIキー
            slack_webhook_url: Slack Webhook URL
            slack_bot_token: Slack Bot Token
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
        
        logger.info("議事録自動化システム初期化完了")
    
    def run_full_automation(self, 
                           duration_seconds: int = 60,
                           meeting_title: Optional[str] = None,
                           participants: Optional[List[str]] = None,
                           slack_channel: str = "#general",
                           include_timestamps: bool = True,
                           save_files: bool = True) -> Dict[str, str]:
        """
        完全自動化の実行
        
        Args:
            duration_seconds: 録音時間（秒）
            meeting_title: 会議タイトル
            participants: 参加者リスト
            slack_channel: Slack投稿先チャンネル
            include_timestamps: タイムスタンプ付き文字起こしかどうか
            save_files: ファイルを保存するかどうか
            
        Returns:
            処理結果の辞書
        """
        try:
            # タイムスタンプでファイル名を生成
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            base_name = f"meeting_{timestamp}"
            
            # ファイルパスを設定
            audio_file = os.path.join(self.output_dir, f"{base_name}.wav")
            transcript_file = os.path.join(self.output_dir, f"{base_name}_transcript.txt")
            minutes_file = os.path.join(self.output_dir, f"{base_name}_minutes.md")
            
            logger.info(f"議事録自動化を開始します（{duration_seconds}秒間）")
            
            # ステップ1: 録音
            logger.info("ステップ1: 録音を開始します...")
            print(f"\n🎤 録音開始: {duration_seconds}秒間")
            print("準備ができたらEnterキーを押してください...")
            input()
            
            self.audio_recorder.record_for_duration(audio_file, duration_seconds)
            logger.info(f"録音完了: {audio_file}")
            
            # ステップ2: 文字起こし
            logger.info("ステップ2: 文字起こしを開始します...")
            print("\n📝 文字起こし中...")
            
            if include_timestamps:
                transcript_text = self.whisper_client.transcribe_audio_with_timestamps(audio_file)
            else:
                transcript_text = self.whisper_client.transcribe_audio(audio_file)
            
            logger.info("文字起こし完了")
            
            # ステップ3: GPT整形
            logger.info("ステップ3: 議事録整形を開始します...")
            print("\n🤖 議事録整形中...")
            
            formatted_result = self.gpt_formatter.format_meeting_minutes(
                transcript_text=transcript_text,
                meeting_title=meeting_title or f"会議 {datetime.now().strftime('%Y年%m月%d日')}",
                participants=participants or ["参加者情報が不明です"],
                meeting_date=datetime.now().strftime("%Y年%m月%d日")
            )
            
            logger.info("議事録整形完了")
            
            # ステップ4: Slack投稿
            logger.info("ステップ4: Slack投稿を開始します...")
            print(f"\n📤 Slack投稿中... (チャンネル: {slack_channel})")
            
            slack_success = self.slack_poster.post_meeting_minutes(
                formatted_minutes=formatted_result['formatted_minutes'],
                channel=slack_channel,
                meeting_title=formatted_result['meeting_title']
            )
            
            if slack_success:
                logger.info("Slack投稿完了")
                print("✅ Slack投稿完了")
            else:
                logger.warning("Slack投稿に失敗しました")
                print("❌ Slack投稿に失敗しました")
            
            # ファイル保存
            if save_files:
                # 文字起こしファイルを保存
                with open(transcript_file, 'w', encoding='utf-8') as f:
                    f.write(transcript_text)
                
                # 議事録ファイルを保存
                self.gpt_formatter.save_formatted_minutes(formatted_result, minutes_file)
                
                logger.info(f"ファイル保存完了: {transcript_file}, {minutes_file}")
            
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
            
            logger.info("議事録自動化が完了しました")
            return result
            
        except Exception as e:
            logger.error(f"議事録自動化中にエラーが発生しました: {str(e)}")
            raise
    
    def process_existing_audio(self, 
                             audio_file_path: str,
                             meeting_title: Optional[str] = None,
                             participants: Optional[List[str]] = None,
                             slack_channel: str = "#general",
                             include_timestamps: bool = True) -> Dict[str, str]:
        """
        既存の音声ファイルを処理
        
        Args:
            audio_file_path: 音声ファイルのパス
            meeting_title: 会議タイトル
            participants: 参加者リスト
            slack_channel: Slack投稿先チャンネル
            include_timestamps: タイムスタンプ付き文字起こしかどうか
            
        Returns:
            処理結果の辞書
        """
        try:
            if not os.path.exists(audio_file_path):
                raise FileNotFoundError(f"音声ファイルが見つかりません: {audio_file_path}")
            
            # ファイル名を生成
            base_name = os.path.splitext(os.path.basename(audio_file_path))[0]
            transcript_file = os.path.join(self.output_dir, f"{base_name}_transcript.txt")
            minutes_file = os.path.join(self.output_dir, f"{base_name}_minutes.md")
            
            logger.info(f"既存ファイルの処理を開始: {audio_file_path}")
            
            # ステップ1: 文字起こし
            logger.info("ステップ1: 文字起こしを開始します...")
            print("\n📝 文字起こし中...")
            
            if include_timestamps:
                transcript_text = self.whisper_client.transcribe_audio_with_timestamps(audio_file_path)
            else:
                transcript_text = self.whisper_client.transcribe_audio(audio_file_path)
            
            logger.info("文字起こし完了")
            
            # ステップ2: GPT整形
            logger.info("ステップ2: 議事録整形を開始します...")
            print("\n🤖 議事録整形中...")
            
            formatted_result = self.gpt_formatter.format_meeting_minutes(
                transcript_text=transcript_text,
                meeting_title=meeting_title or f"会議 {datetime.now().strftime('%Y年%m月%d日')}",
                participants=participants or ["参加者情報が不明です"],
                meeting_date=datetime.now().strftime("%Y年%m月%d日")
            )
            
            logger.info("議事録整形完了")
            
            # ステップ3: Slack投稿
            logger.info("ステップ3: Slack投稿を開始します...")
            print(f"\n📤 Slack投稿中... (チャンネル: {slack_channel})")
            
            slack_success = self.slack_poster.post_meeting_minutes(
                formatted_minutes=formatted_result['formatted_minutes'],
                channel=slack_channel,
                meeting_title=formatted_result['meeting_title']
            )
            
            if slack_success:
                logger.info("Slack投稿完了")
                print("✅ Slack投稿完了")
            else:
                logger.warning("Slack投稿に失敗しました")
                print("❌ Slack投稿に失敗しました")
            
            # ファイル保存
            with open(transcript_file, 'w', encoding='utf-8') as f:
                f.write(transcript_text)
            
            self.gpt_formatter.save_formatted_minutes(formatted_result, minutes_file)
            
            # 結果を返す
            result = {
                'audio_file': audio_file_path,
                'transcript_file': transcript_file,
                'minutes_file': minutes_file,
                'transcript_text': transcript_text,
                'formatted_minutes': formatted_result['formatted_minutes'],
                'slack_success': slack_success,
                'timestamp': datetime.now().isoformat()
            }
            
            logger.info("既存ファイルの処理が完了しました")
            return result
            
        except Exception as e:
            logger.error(f"既存ファイル処理中にエラーが発生しました: {str(e)}")
            raise
    
    def test_system(self) -> bool:
        """
        システム全体のテスト
        
        Returns:
            テスト成功の可否
        """
        try:
            print("=== システムテスト開始 ===")
            
            # 1. 音声デバイステスト
            print("\n1. 音声デバイステスト...")
            self.audio_recorder.list_audio_devices()
            
            # 2. Slack接続テスト
            print("\n2. Slack接続テスト...")
            slack_ok = self.slack_poster.test_connection()
            if slack_ok:
                print("✅ Slack接続成功")
            else:
                print("❌ Slack接続失敗")
                return False
            
            # 3. 短時間録音テスト
            print("\n3. 録音テスト（3秒間）...")
            test_audio = os.path.join(self.output_dir, "test_audio.wav")
            self.audio_recorder.record_for_duration(test_audio, 3)
            
            if os.path.exists(test_audio):
                print("✅ 録音テスト成功")
                os.remove(test_audio)  # テストファイルを削除
            else:
                print("❌ 録音テスト失敗")
                return False
            
            print("\n=== システムテスト完了 ===")
            return True
            
        except Exception as e:
            logger.error(f"システムテスト中にエラーが発生しました: {str(e)}")
            return False

def main():
    """
    メイン関数
    """
    import sys
    
    try:
        # システムを初期化
        system = AutoMinutesSystem()
        
        if len(sys.argv) > 1:
            command = sys.argv[1]
            
            if command == "auto":
                # 完全自動化実行
                duration = int(sys.argv[2]) if len(sys.argv) > 2 else 60
                channel = sys.argv[3] if len(sys.argv) > 3 else "#general"
                
                result = system.run_full_automation(
                    duration_seconds=duration,
                    slack_channel=channel
                )
                
                print("\n=== 処理完了 ===")
                print(f"録音ファイル: {result['audio_file']}")
                print(f"文字起こしファイル: {result['transcript_file']}")
                print(f"議事録ファイル: {result['minutes_file']}")
                print(f"Slack投稿: {'成功' if result['slack_success'] else '失敗'}")
                
            elif command == "process":
                # 既存ファイル処理
                if len(sys.argv) < 3:
                    print("使用方法: python auto_minutes_system.py process <音声ファイルパス> [チャンネル名]")
                    sys.exit(1)
                
                audio_file = sys.argv[2]
                channel = sys.argv[3] if len(sys.argv) > 3 else "#general"
                
                result = system.process_existing_audio(
                    audio_file_path=audio_file,
                    slack_channel=channel
                )
                
                print("\n=== 処理完了 ===")
                print(f"文字起こしファイル: {result['transcript_file']}")
                print(f"議事録ファイル: {result['minutes_file']}")
                print(f"Slack投稿: {'成功' if result['slack_success'] else '失敗'}")
                
            elif command == "test":
                # システムテスト
                if system.test_system():
                    print("✅ システムテスト成功")
                else:
                    print("❌ システムテスト失敗")
                    sys.exit(1)
                    
            else:
                print("不明なコマンドです。")
        else:
            print("議事録自動化システム")
            print("使用方法:")
            print("  python auto_minutes_system.py auto [時間] [チャンネル]     # 完全自動化")
            print("  python auto_minutes_system.py process <ファイル> [チャンネル]  # 既存ファイル処理")
            print("  python auto_minutes_system.py test                        # システムテスト")
            print()
            print("例:")
            print("  python auto_minutes_system.py auto 120 #general          # 2分間録音して#generalに投稿")
            print("  python auto_minutes_system.py process audio.wav #meetings # 既存ファイルを処理")
            print("  python auto_minutes_system.py test                        # システムテスト")
    
    except Exception as e:
        print(f"エラーが発生しました: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
