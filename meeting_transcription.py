"""
会議録音・文字起こし統合システム
録音から文字起こしまで一貫して処理するサンプルコード
"""

import os
import time
from datetime import datetime
from typing import Optional
import logging

from whisper_client import WhisperClient
from audio_recorder import AudioRecorder

# ログ設定
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class MeetingTranscriptionSystem:
    def __init__(self, 
                 output_dir: str = "recordings",
                 api_key: Optional[str] = None):
        """
        会議録音・文字起こしシステムを初期化
        
        Args:
            output_dir: 録音ファイルと文字起こし結果の保存ディレクトリ
            api_key: OpenAI APIキー
        """
        self.output_dir = output_dir
        self.audio_recorder = AudioRecorder()
        self.whisper_client = WhisperClient(api_key=api_key)
        
        # 出力ディレクトリを作成
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            logger.info(f"出力ディレクトリを作成しました: {self.output_dir}")
    
    def record_and_transcribe(self, 
                            duration_seconds: int = 60,
                            include_timestamps: bool = False,
                            custom_filename: Optional[str] = None) -> dict:
        """
        録音と文字起こしを実行
        
        Args:
            duration_seconds: 録音時間（秒）
            include_timestamps: タイムスタンプを含めるかどうか
            custom_filename: カスタムファイル名（指定しない場合は自動生成）
            
        Returns:
            結果の辞書（ファイルパス、文字起こしテキストなど）
        """
        try:
            # ファイル名を生成
            if custom_filename:
                base_name = custom_filename
            else:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                base_name = f"meeting_{timestamp}"
            
            audio_file = os.path.join(self.output_dir, f"{base_name}.wav")
            transcript_file = os.path.join(self.output_dir, f"{base_name}_transcript.txt")
            
            logger.info(f"会議録音・文字起こしを開始します（{duration_seconds}秒間）")
            
            # ステップ1: 録音
            logger.info("ステップ1: 録音を開始します...")
            print(f"\n録音開始: {duration_seconds}秒間")
            print("準備ができたらEnterキーを押してください...")
            input()
            
            self.audio_recorder.record_for_duration(audio_file, duration_seconds)
            logger.info(f"録音完了: {audio_file}")
            
            # ステップ2: 文字起こし
            logger.info("ステップ2: 文字起こしを開始します...")
            if include_timestamps:
                transcript_text = self.whisper_client.transcribe_audio_with_timestamps(audio_file)
            else:
                transcript_text = self.whisper_client.transcribe_audio(audio_file)
            
            # 文字起こし結果をファイルに保存
            with open(transcript_file, 'w', encoding='utf-8') as f:
                f.write(transcript_text)
            
            logger.info(f"文字起こし完了: {transcript_file}")
            
            # 結果を返す
            result = {
                'audio_file': audio_file,
                'transcript_file': transcript_file,
                'transcript_text': transcript_text,
                'duration': duration_seconds,
                'timestamp': datetime.now().isoformat()
            }
            
            return result
            
        except Exception as e:
            logger.error(f"録音・文字起こし処理中にエラーが発生しました: {str(e)}")
            raise
    
    def transcribe_existing_audio(self, 
                                audio_file_path: str,
                                include_timestamps: bool = False) -> dict:
        """
        既存の音声ファイルを文字起こし
        
        Args:
            audio_file_path: 音声ファイルのパス
            include_timestamps: タイムスタンプを含めるかどうか
            
        Returns:
            結果の辞書
        """
        try:
            logger.info(f"既存ファイルの文字起こしを開始: {audio_file_path}")
            
            # 文字起こし実行
            if include_timestamps:
                transcript_text = self.whisper_client.transcribe_audio_with_timestamps(audio_file_path)
            else:
                transcript_text = self.whisper_client.transcribe_audio(audio_file_path)
            
            # 出力ファイル名を生成
            base_name = os.path.splitext(os.path.basename(audio_file_path))[0]
            transcript_file = os.path.join(self.output_dir, f"{base_name}_transcript.txt")
            
            # 文字起こし結果をファイルに保存
            with open(transcript_file, 'w', encoding='utf-8') as f:
                f.write(transcript_text)
            
            logger.info(f"文字起こし完了: {transcript_file}")
            
            result = {
                'audio_file': audio_file_path,
                'transcript_file': transcript_file,
                'transcript_text': transcript_text,
                'timestamp': datetime.now().isoformat()
            }
            
            return result
            
        except Exception as e:
            logger.error(f"文字起こし処理中にエラーが発生しました: {str(e)}")
            raise
    
    def list_recordings(self):
        """
        保存された録音ファイルと文字起こしファイルを一覧表示
        """
        try:
            if not os.path.exists(self.output_dir):
                print("録音ファイルがありません。")
                return
            
            files = os.listdir(self.output_dir)
            audio_files = [f for f in files if f.endswith('.wav')]
            transcript_files = [f for f in files if f.endswith('_transcript.txt')]
            
            print("=== 録音ファイル ===")
            for audio_file in sorted(audio_files):
                file_path = os.path.join(self.output_dir, audio_file)
                file_size = os.path.getsize(file_path)
                print(f"  {audio_file} ({file_size} bytes)")
            
            print("\n=== 文字起こしファイル ===")
            for transcript_file in sorted(transcript_files):
                file_path = os.path.join(self.output_dir, transcript_file)
                file_size = os.path.getsize(file_path)
                print(f"  {transcript_file} ({file_size} bytes)")
                
        except Exception as e:
            logger.error(f"ファイル一覧表示中にエラーが発生しました: {str(e)}")

def main():
    """
    テスト用のメイン関数
    """
    import sys
    
    try:
        # システムを初期化
        system = MeetingTranscriptionSystem()
        
        if len(sys.argv) > 1:
            command = sys.argv[1]
            
            if command == "record":
                # 録音・文字起こし実行
                duration = int(sys.argv[2]) if len(sys.argv) > 2 else 60
                include_timestamps = "--timestamps" in sys.argv
                
                result = system.record_and_transcribe(
                    duration_seconds=duration,
                    include_timestamps=include_timestamps
                )
                
                print("\n=== 処理完了 ===")
                print(f"録音ファイル: {result['audio_file']}")
                print(f"文字起こしファイル: {result['transcript_file']}")
                print(f"文字起こしテキスト:")
                print("-" * 50)
                print(result['transcript_text'])
                
            elif command == "transcribe":
                # 既存ファイルの文字起こし
                if len(sys.argv) < 3:
                    print("使用方法: python meeting_transcription.py transcribe <音声ファイルパス>")
                    sys.exit(1)
                
                audio_file = sys.argv[2]
                include_timestamps = "--timestamps" in sys.argv
                
                result = system.transcribe_existing_audio(
                    audio_file_path=audio_file,
                    include_timestamps=include_timestamps
                )
                
                print("\n=== 文字起こし完了 ===")
                print(f"文字起こしファイル: {result['transcript_file']}")
                print(f"文字起こしテキスト:")
                print("-" * 50)
                print(result['transcript_text'])
                
            elif command == "list":
                # ファイル一覧表示
                system.list_recordings()
                
            else:
                print("不明なコマンドです。")
        else:
            print("会議録音・文字起こしシステム")
            print("使用方法:")
            print("  python meeting_transcription.py record [時間] [--timestamps]     # 録音・文字起こし")
            print("  python meeting_transcription.py transcribe <ファイル> [--timestamps]  # 既存ファイル文字起こし")
            print("  python meeting_transcription.py list                             # ファイル一覧")
            print()
            print("例:")
            print("  python meeting_transcription.py record 120 --timestamps          # 2分間録音（タイムスタンプ付き）")
            print("  python meeting_transcription.py transcribe audio.wav --timestamps # 既存ファイル文字起こし")
    
    except Exception as e:
        print(f"エラーが発生しました: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
