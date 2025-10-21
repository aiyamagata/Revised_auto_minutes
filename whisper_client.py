"""
Whisper API クライアント
音声ファイルを文字起こしするためのクラス
"""

import os
from openai import OpenAI
from typing import Optional
import logging

# .envファイルの読み込み
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenvがインストールされていない場合は無視

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WhisperClient:
    def __init__(self, api_key: Optional[str] = None):
        """
        WhisperClientを初期化
        
        Args:
            api_key: OpenAI APIキー。Noneの場合は環境変数OPENAI_API_KEYを使用
        """
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        if not self.api_key:
            raise ValueError("OpenAI APIキーが設定されていません。環境変数OPENAI_API_KEYを設定するか、api_keyパラメータを渡してください。")
        
        self.client = OpenAI(api_key=self.api_key)
        logger.info("WhisperClient初期化完了")
    
    def transcribe_audio(self, audio_file_path: str, model: str = "whisper-1", language: str = "ja") -> str:
        """
        音声ファイルを文字起こし（大ファイル対応）
        
        Args:
            audio_file_path: 音声ファイルのパス
            model: 使用するWhisperモデル（デフォルト: whisper-1）
            language: 言語コード（デフォルト: ja）
            
        Returns:
            文字起こしされたテキスト
        """
        try:
            # ファイルの存在確認
            if not os.path.exists(audio_file_path):
                raise FileNotFoundError(f"音声ファイルが見つかりません: {audio_file_path}")
            
            # ファイルサイズをチェック（25MB制限）
            file_size = os.path.getsize(audio_file_path)
            max_size = 25 * 1024 * 1024  # 25MB
            
            logger.info(f"ファイルサイズ: {file_size / (1024*1024):.2f}MB")
            
            if file_size > max_size:
                logger.info("ファイルが大きすぎるため、分割して処理します")
                return self._transcribe_large_file(audio_file_path, model, language)
            else:
                logger.info(f"音声ファイルの文字起こしを開始: {audio_file_path}")
                return self._transcribe_single_file(audio_file_path, model, language)
            
        except Exception as e:
            logger.error(f"文字起こし中にエラーが発生しました: {str(e)}")
            raise
    
    def _transcribe_single_file(self, audio_file_path: str, model: str, language: str) -> str:
        """
        単一ファイルの文字起こし
        """
        # 音声ファイルを開いてWhisper APIに送信
        with open(audio_file_path, "rb") as audio_file:
            transcript = self.client.audio.transcriptions.create(
                model=model,
                file=audio_file,
                language=language
            )
        
        transcribed_text = transcript.text
        logger.info("文字起こし完了")
        return transcribed_text
    
    def _transcribe_large_file(self, audio_file_path: str, model: str, language: str) -> str:
        """
        大きなファイルを分割して文字起こし
        """
        try:
            from audio_splitter import AudioSplitter
            
            # 音声ファイルを分割
            splitter = AudioSplitter(max_size_mb=24)  # 安全マージンを持たせる
            split_files = splitter.split_audio_file(audio_file_path)
            
            logger.info(f"ファイルを{len(split_files)}個に分割しました")
            
            all_transcripts = []
            
            for i, split_file in enumerate(split_files):
                logger.info(f"分割ファイル {i+1}/{len(split_files)} を処理中: {split_file}")
                
                try:
                    # 各分割ファイルを文字起こし
                    transcript_text = self._transcribe_single_file(split_file, model, language)
                    all_transcripts.append(transcript_text)
                    
                    # 分割ファイルを削除（元ファイルは残す）
                    if split_file != audio_file_path:
                        os.remove(split_file)
                        logger.info(f"分割ファイルを削除しました: {split_file}")
                    
                except Exception as e:
                    logger.error(f"分割ファイル {split_file} の文字起こしに失敗: {str(e)}")
                    # エラーが発生しても他のファイルの処理を続行
                    continue
            
            # 全ての文字起こし結果を結合
            combined_transcript = "\n\n".join(all_transcripts)
            logger.info("大ファイルの文字起こし完了")
            
            return combined_transcript
            
        except ImportError:
            logger.error("audio_splitterモジュールが見つかりません")
            raise Exception("大ファイル処理にはaudio_splitterモジュールが必要です")
        except Exception as e:
            logger.error(f"大ファイル文字起こし中にエラーが発生しました: {str(e)}")
            raise
    
    def transcribe_audio_with_timestamps(self, audio_file_path: str, model: str = "whisper-1", language: str = "ja") -> str:
        """
        タイムスタンプ付きで音声ファイルを文字起こし（大ファイル対応）
        
        Args:
            audio_file_path: 音声ファイルのパス
            model: 使用するWhisperモデル（デフォルト: whisper-1）
            language: 言語コード（デフォルト: ja）
            
        Returns:
            タイムスタンプ付きの文字起こしテキスト
        """
        try:
            if not os.path.exists(audio_file_path):
                raise FileNotFoundError(f"音声ファイルが見つかりません: {audio_file_path}")
            
            # ファイルサイズをチェック（25MB制限）
            file_size = os.path.getsize(audio_file_path)
            max_size = 25 * 1024 * 1024  # 25MB
            
            logger.info(f"ファイルサイズ: {file_size / (1024*1024):.2f}MB")
            
            if file_size > max_size:
                logger.info("ファイルが大きすぎるため、分割して処理します")
                return self._transcribe_large_file_with_timestamps(audio_file_path, model, language)
            else:
                logger.info(f"タイムスタンプ付き文字起こしを開始: {audio_file_path}")
                return self._transcribe_single_file_with_timestamps(audio_file_path, model, language)
            
        except Exception as e:
            logger.error(f"タイムスタンプ付き文字起こし中にエラーが発生しました: {str(e)}")
            raise
    
    def _transcribe_single_file_with_timestamps(self, audio_file_path: str, model: str, language: str) -> str:
        """
        単一ファイルの文字起こし（タイムスタンプ付き）
        """
        with open(audio_file_path, "rb") as audio_file:
            transcript = self.client.audio.transcriptions.create(
                model=model,
                file=audio_file,
                language=language,
                response_format="verbose_json"
            )
        
        # タイムスタンプ付きのテキストを整形
        formatted_text = ""
        if hasattr(transcript, 'segments') and transcript.segments:
            for segment in transcript.segments:
                start_time = self._format_timestamp(segment['start'])
                end_time = self._format_timestamp(segment['end'])
                formatted_text += f"[{start_time} - {end_time}] {segment['text']}\n"
        else:
            # セグメント情報がない場合は通常のテキストを返す
            formatted_text = transcript.text
        
        logger.info("タイムスタンプ付き文字起こし完了")
        return formatted_text.strip()
    
    def _transcribe_large_file_with_timestamps(self, audio_file_path: str, model: str, language: str) -> str:
        """
        大きなファイルを分割して文字起こし（タイムスタンプ付き）
        """
        try:
            from audio_splitter import AudioSplitter
            
            # 音声ファイルを分割
            splitter = AudioSplitter(max_size_mb=24)  # 安全マージンを持たせる
            split_files = splitter.split_audio_file(audio_file_path)
            
            logger.info(f"ファイルを{len(split_files)}個に分割しました")
            
            all_transcripts = []
            
            for i, split_file in enumerate(split_files):
                logger.info(f"分割ファイル {i+1}/{len(split_files)} を処理中: {split_file}")
                
                try:
                    # 各分割ファイルを文字起こし
                    transcript_text = self._transcribe_single_file_with_timestamps(split_file, model, language)
                    all_transcripts.append(transcript_text)
                    
                    # 分割ファイルを削除（元ファイルは残す）
                    if split_file != audio_file_path:
                        os.remove(split_file)
                        logger.info(f"分割ファイルを削除しました: {split_file}")
                    
                except Exception as e:
                    logger.error(f"分割ファイル {split_file} の文字起こしに失敗: {str(e)}")
                    # エラーが発生しても他のファイルの処理を続行
                    continue
            
            # 全ての文字起こし結果を結合
            combined_transcript = "\n\n".join(all_transcripts)
            logger.info("大ファイルの文字起こし完了")
            
            return combined_transcript
            
        except ImportError:
            logger.error("audio_splitterモジュールが見つかりません")
            raise Exception("大ファイル処理にはaudio_splitterモジュールが必要です")
        except Exception as e:
            logger.error(f"大ファイル文字起こし中にエラーが発生しました: {str(e)}")
            raise
    
    def _format_timestamp(self, seconds: float) -> str:
        """
        秒をMM:SS形式に変換
        
        Args:
            seconds: 秒数
            
        Returns:
            MM:SS形式の文字列
        """
        minutes = int(seconds // 60)
        seconds = int(seconds % 60)
        return f"{minutes:02d}:{seconds:02d}"

if __name__ == "__main__":
    # テスト用のサンプルコード
    import sys
    
    if len(sys.argv) < 2:
        print("使用方法: python whisper_client.py <音声ファイルパス>")
        sys.exit(1)
    
    audio_file = sys.argv[1]
    
    try:
        # WhisperClientのインスタンス作成
        whisper = WhisperClient()
        
        # 通常の文字起こし
        print("=== 通常の文字起こし ===")
        result = whisper.transcribe_audio(audio_file)
        print(result)
        print("\n" + "="*50 + "\n")
        
        # タイムスタンプ付き文字起こし
        print("=== タイムスタンプ付き文字起こし ===")
        result_with_timestamps = whisper.transcribe_audio_with_timestamps(audio_file)
        print(result_with_timestamps)
        
    except Exception as e:
        print(f"エラーが発生しました: {str(e)}")
        sys.exit(1)
