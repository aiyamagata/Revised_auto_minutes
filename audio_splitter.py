"""
音声ファイル分割・処理機能
大きな音声ファイルをWhisper API制限に合わせて分割処理
"""

import os
import wave
import math
from typing import List, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AudioSplitter:
    def __init__(self, max_size_mb: float = 24):
        """
        AudioSplitterを初期化
        
        Args:
            max_size_mb: 分割する最大サイズ（MB）デフォルト24MB（安全マージン）
        """
        self.max_size_bytes = int(max_size_mb * 1024 * 1024)
        logger.info(f"AudioSplitter初期化完了（最大サイズ: {max_size_mb}MB）")
    
    def split_audio_file(self, input_file: str, output_dir: str = None) -> List[str]:
        """
        音声ファイルを複数のファイルに分割
        
        Args:
            input_file: 入力音声ファイルのパス
            output_dir: 出力ディレクトリ（Noneの場合は入力ファイルと同じディレクトリ）
            
        Returns:
            分割されたファイルパスのリスト
        """
        try:
            if not os.path.exists(input_file):
                raise FileNotFoundError(f"ファイルが見つかりません: {input_file}")
            
            # ファイルサイズを確認
            file_size = os.path.getsize(input_file)
            logger.info(f"入力ファイルサイズ: {file_size / (1024*1024):.2f}MB")
            
            # 分割が必要かチェック
            if file_size <= self.max_size_bytes:
                logger.info("ファイルサイズが制限内のため、分割不要です")
                return [input_file]
            
            # 出力ディレクトリを設定
            if output_dir is None:
                output_dir = os.path.dirname(input_file)
            
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)
            
            # WAVファイルを開く
            with wave.open(input_file, 'rb') as wav_file:
                # WAVファイルのパラメータを取得
                channels = wav_file.getnchannels()
                sample_width = wav_file.getsampwidth()
                frame_rate = wav_file.getframerate()
                total_frames = wav_file.getnframes()
                
                # 1フレームあたりのバイト数
                frame_size = channels * sample_width
                
                # 分割数を計算
                frames_per_chunk = int(self.max_size_bytes / frame_size)
                num_chunks = math.ceil(total_frames / frames_per_chunk)
                
                logger.info(f"ファイルを{num_chunks}個に分割します")
                
                # 分割されたファイルのリスト
                split_files = []
                
                # ベースファイル名を取得
                base_name = os.path.splitext(os.path.basename(input_file))[0]
                
                # 各チャンクを処理
                for i in range(num_chunks):
                    # 出力ファイル名
                    output_file = os.path.join(output_dir, f"{base_name}_part{i+1:03d}.wav")
                    
                    # 読み取るフレーム数を計算
                    start_frame = i * frames_per_chunk
                    end_frame = min((i + 1) * frames_per_chunk, total_frames)
                    frames_to_read = end_frame - start_frame
                    
                    # フレームを読み取る
                    wav_file.setpos(start_frame)
                    frames = wav_file.readframes(frames_to_read)
                    
                    # 新しいWAVファイルに書き込む
                    with wave.open(output_file, 'wb') as output_wav:
                        output_wav.setnchannels(channels)
                        output_wav.setsampwidth(sample_width)
                        output_wav.setframerate(frame_rate)
                        output_wav.writeframes(frames)
                    
                    split_files.append(output_file)
                    file_size_mb = os.path.getsize(output_file) / (1024 * 1024)
                    logger.info(f"分割ファイル作成: {output_file} ({file_size_mb:.2f}MB)")
                
                logger.info(f"分割完了: {len(split_files)}個のファイルを作成しました")
                return split_files
                
        except Exception as e:
            logger.error(f"音声ファイル分割中にエラーが発生しました: {str(e)}")
            raise
    
    def get_split_info(self, input_file: str) -> Tuple[int, float]:
        """
        分割情報を取得（実際に分割せずに情報のみ）
        
        Args:
            input_file: 入力音声ファイルのパス
            
        Returns:
            (分割数, 各ファイルの予想サイズMB)
        """
        try:
            file_size = os.path.getsize(input_file)
            
            if file_size <= self.max_size_bytes:
                return (1, file_size / (1024 * 1024))
            
            num_chunks = math.ceil(file_size / self.max_size_bytes)
            chunk_size_mb = (file_size / num_chunks) / (1024 * 1024)
            
            return (num_chunks, chunk_size_mb)
            
        except Exception as e:
            logger.error(f"分割情報取得中にエラーが発生しました: {str(e)}")
            raise

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("使用方法: python audio_splitter.py <音声ファイルパス>")
        sys.exit(1)
    
    input_file = sys.argv[1]
    
    try:
        splitter = AudioSplitter()
        
        # 分割情報を表示
        num_chunks, chunk_size = splitter.get_split_info(input_file)
        print(f"\n分割情報:")
        print(f"  分割数: {num_chunks}個")
        print(f"  各ファイルサイズ: 約{chunk_size:.2f}MB")
        
        # 分割実行
        print("\n分割を開始します...")
        split_files = splitter.split_audio_file(input_file)
        
        print(f"\n✅ 分割完了!")
        print(f"作成されたファイル:")
        for i, file in enumerate(split_files, 1):
            print(f"  {i}. {file}")
        
    except Exception as e:
        print(f"エラーが発生しました: {str(e)}")
        sys.exit(1)
