#!/usr/bin/env python3
"""
完全自動会議録音・議事録・Slack投稿システム
録音 → 文字起こし → 議事録生成 → Slack投稿の一連フロー
"""

import os
import sys
import time
import logging
from datetime import datetime
from pathlib import Path

# .envファイルの読み込み
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("警告: python-dotenvがインストールされていません。.envファイルが読み込まれない可能性があります。")
    print("インストール方法: pip install python-dotenv")

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from whisper_client import WhisperClient
from gpt_formatter import GPTFormatter
from slack_file_uploader import SlackFileUploader

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('complete_meeting_flow.log')
    ]
)
logger = logging.getLogger(__name__)

class CompleteMeetingFlow:
    """
    完全自動会議処理システム
    録音 → 文字起こし → 議事録生成 → Slack投稿
    """
    
    def __init__(self):
        """
        CompleteMeetingFlowを初期化
        """
        # 各コンポーネントを初期化
        try:
            self.whisper_client = WhisperClient()
            self.formatter = GPTFormatter()
            self.slack_uploader = SlackFileUploader()
            
            logger.info("CompleteMeetingFlow初期化完了")
            
        except Exception as e:
            logger.error(f"初期化エラー: {e}")
            raise
    
    def process_audio_file(self, 
                          audio_file_path: str,
                          meeting_title: str = None,
                          channel: str = "#general",
                          participants: list = None) -> dict:
        """
        音声ファイルから完全な議事録処理
        
        Args:
            audio_file_path: 音声ファイルのパス
            meeting_title: 会議タイトル
            channel: Slackチャンネル
            participants: 参加者リスト
            
        Returns:
            処理結果の辞書
        """
        try:
            logger.info(f"🎤 会議処理開始: {audio_file_path}")
            
            # ファイル存在確認
            if not os.path.exists(audio_file_path):
                raise FileNotFoundError(f"音声ファイルが見つかりません: {audio_file_path}")
            
            # デフォルト値を設定
            if not meeting_title:
                meeting_title = f"会議 {datetime.now().strftime('%Y年%m月%d日')}"
            
            if not participants:
                participants = ["参加者情報が不明です"]
            
            # 1. 文字起こし
            logger.info("📝 ステップ1: 文字起こし開始...")
            transcript = self.whisper_client.transcribe_audio_with_timestamps(audio_file_path)
            logger.info("✅ 文字起こし完了")
            
            # 文字起こしファイル保存
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            transcript_file = f"recordings/{meeting_title}_{timestamp}_transcript.txt"
            os.makedirs("recordings", exist_ok=True)
            
            with open(transcript_file, 'w', encoding='utf-8') as f:
                f.write(transcript)
            logger.info(f"📄 文字起こし保存: {transcript_file}")
            
            # 2. 議事録生成
            logger.info("📝 ステップ2: 議事録生成開始...")
            result = self.formatter.format_meeting_minutes(
                transcript_text=transcript,
                meeting_title=meeting_title,
                participants=participants,
                meeting_date=datetime.now().strftime('%Y年%m月%d日')
            )
            logger.info("✅ 議事録生成完了")
            
            # 議事録ファイル保存
            minutes_file = f"recordings/{meeting_title}_{timestamp}_minutes.md"
            with open(minutes_file, 'w', encoding='utf-8') as f:
                f.write(result['formatted_minutes'])
            logger.info(f"📄 議事録保存: {minutes_file}")
            
            # 3. Slack投稿
            logger.info("📤 ステップ3: Slack投稿開始...")
            slack_result = self.slack_uploader.upload_meeting_minutes(
                minutes_text=result['formatted_minutes'],
                channel=channel,
                meeting_title=meeting_title
            )
            
            if slack_result["success"]:
                logger.info("✅ Slack投稿完了")
            else:
                logger.warning(f"⚠️ Slack投稿失敗: {slack_result.get('error')}")
            
            # 処理結果をまとめる
            final_result = {
                'success': True,
                'meeting_title': meeting_title,
                'audio_file': audio_file_path,
                'transcript_file': transcript_file,
                'minutes_file': minutes_file,
                'transcript': transcript,
                'formatted_minutes': result['formatted_minutes'],
                'slack_result': slack_result,
                'timestamp': datetime.now().isoformat()
            }
            
            logger.info("🎉 全ての処理が完了しました！")
            return final_result
            
        except Exception as e:
            logger.error(f"処理中にエラーが発生しました: {e}")
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def process_existing_audio(self, audio_file_path: str, **kwargs) -> dict:
        """
        既存の音声ファイルを処理（録音なし）
        
        Args:
            audio_file_path: 音声ファイルのパス
            **kwargs: その他の引数
            
        Returns:
            処理結果の辞書
        """
        return self.process_audio_file(audio_file_path, **kwargs)
    
    def record_and_process(self, 
                          meeting_title: str = None,
                          duration_minutes: int = 10,
                          channel: str = "#general",
                          participants: list = None) -> dict:
        """
        録音から処理まで一貫して実行
        
        Args:
            meeting_title: 会議タイトル
            duration_minutes: 録音時間（分）
            channel: Slackチャンネル
            participants: 参加者リスト
            
        Returns:
            処理結果の辞書
        """
        try:
            logger.info("🎤 録音から処理まで一貫実行開始")
            
            # 録音ファイル名を生成
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            meeting_name = meeting_title or f"会議_{timestamp}"
            audio_file = f"recordings/{meeting_name}.wav"
            
            # 録音ディレクトリを作成
            os.makedirs("recordings", exist_ok=True)
            
            # 録音実行
            logger.info(f"🎤 録音開始: {duration_minutes}分間")
            from audio_recorder_sounddevice import AudioRecorderSoundDevice
            
            recorder = AudioRecorderSoundDevice()
            recorder.record_for_duration(audio_file, duration_minutes * 60)
            
            # 録音完了確認
            if not os.path.exists(audio_file):
                raise RuntimeError("録音ファイルが作成されませんでした")
            
            logger.info(f"✅ 録音完了: {audio_file}")
            
            # 録音ファイルを処理
            return self.process_audio_file(
                audio_file_path=audio_file,
                meeting_title=meeting_title,
                channel=channel,
                participants=participants
            )
            
        except Exception as e:
            logger.error(f"録音・処理中にエラーが発生しました: {e}")
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

def main():
    """
    メイン関数 - コマンドラインから実行
    """
    import argparse
    
    parser = argparse.ArgumentParser(description='完全自動会議処理システム')
    parser.add_argument('--mode', choices=['file', 'record'], default='file',
                       help='実行モード: file=既存ファイル処理, record=録音実行')
    parser.add_argument('--audio-file', type=str, help='音声ファイルのパス（fileモード用）')
    parser.add_argument('--meeting-title', type=str, help='会議タイトル')
    parser.add_argument('--channel', type=str, default='#general', help='Slackチャンネル')
    parser.add_argument('--duration', type=int, default=10, help='録音時間（分）')
    parser.add_argument('--participants', nargs='+', help='参加者リスト')
    
    args = parser.parse_args()
    
    try:
        # CompleteMeetingFlowを初期化
        flow = CompleteMeetingFlow()
        
        if args.mode == 'file':
            # 既存ファイル処理モード
            if not args.audio_file:
                print("❌ 音声ファイルのパスを指定してください")
                print("使用方法: python complete_meeting_flow.py --mode file --audio-file <ファイルパス>")
                sys.exit(1)
            
            result = flow.process_existing_audio(
                audio_file_path=args.audio_file,
                meeting_title=args.meeting_title,
                channel=args.channel,
                participants=args.participants
            )
            
        elif args.mode == 'record':
            # 録音実行モード
            result = flow.record_and_process(
                meeting_title=args.meeting_title,
                duration_minutes=args.duration,
                channel=args.channel,
                participants=args.participants
            )
        
        # 結果表示
        print("\n" + "="*60)
        print("🎉 会議処理完了！")
        print("="*60)
        
        if result['success']:
            print(f"📁 音声ファイル: {result.get('audio_file', 'N/A')}")
            print(f"📝 文字起こし: {result.get('transcript_file', 'N/A')}")
            print(f"📄 議事録: {result.get('minutes_file', 'N/A')}")
            print(f"📤 Slack投稿: {'成功' if result.get('slack_result', {}).get('success') else '失敗'}")
            
            if result.get('slack_result', {}).get('success'):
                print("\n✅ Slackに議事録が投稿されました！")
            else:
                print(f"\n⚠️ Slack投稿に失敗しました: {result.get('slack_result', {}).get('error')}")
        else:
            print(f"❌ 処理に失敗しました: {result.get('error')}")
            
    except Exception as e:
        logger.error(f"メイン処理でエラーが発生しました: {e}")
        print(f"❌ エラーが発生しました: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
