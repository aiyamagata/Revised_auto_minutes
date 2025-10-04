"""
音声録音機能（sounddevice版）
sounddeviceライブラリを使用した録音機能
"""

import sounddevice as sd
import wave
import os
import numpy as np
from typing import Optional
import logging

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AudioRecorderSoundDevice:
    def __init__(self, 
                 sample_rate: int = 44100,
                 channels: int = 1):
        """
        AudioRecorderSoundDeviceを初期化
        
        Args:
            sample_rate: サンプルレート（デフォルト: 44100Hz）
            channels: チャンネル数（デフォルト: 1=モノラル）
        """
        self.sample_rate = sample_rate
        self.channels = channels
        
        logger.info("AudioRecorderSoundDevice初期化完了")
    
    def record_for_duration(self, output_file: str, duration_seconds: int):
        """
        指定した時間だけ録音
        
        Args:
            output_file: 出力ファイルのパス
            duration_seconds: 録音時間（秒）
        """
        try:
            # 出力ディレクトリを作成
            output_dir = os.path.dirname(output_file)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir)
            
            logger.info(f"{duration_seconds}秒間録音中...")
            
            # 録音を実行
            recording = sd.rec(
                int(duration_seconds * self.sample_rate),
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype='float64'
            )
            
            # 録音完了まで待機
            sd.wait()
            
            # 音声データを16bit整数に変換
            recording_int16 = (recording * 32767).astype(np.int16)
            
            # WAVファイルに保存
            with wave.open(output_file, 'wb') as wf:
                wf.setnchannels(self.channels)
                wf.setsampwidth(2)  # 16bit = 2 bytes
                wf.setframerate(self.sample_rate)
                wf.writeframes(recording_int16.tobytes())
            
            logger.info(f"録音完了: {output_file}")
            
        except Exception as e:
            logger.error(f"録音中にエラーが発生しました: {str(e)}")
            raise
    
    def list_audio_devices(self):
        """
        利用可能な音声デバイスを一覧表示
        """
        try:
            print("利用可能な音声デバイス:")
            print("-" * 50)
            
            devices = sd.query_devices()
            for i, device in enumerate(devices):
                print(f"デバイス {i}: {device['name']}")
                print(f"  入力チャンネル数: {device['max_input_channels']}")
                print(f"  出力チャンネル数: {device['max_output_channels']}")
                print(f"  デフォルトサンプルレート: {device['default_samplerate']}")
                print()
            
            # デフォルトデバイス情報
            default_input = sd.query_devices(kind='input')
            default_output = sd.query_devices(kind='output')
            
            print("デフォルトデバイス:")
            print(f"  入力: {default_input['name']}")
            print(f"  出力: {default_output['name']}")
            
        except Exception as e:
            logger.error(f"音声デバイス一覧取得中にエラーが発生しました: {str(e)}")

def main():
    """
    テスト用のメイン関数
    """
    import sys
    
    recorder = AudioRecorderSoundDevice()
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "list":
            # 音声デバイス一覧表示
            recorder.list_audio_devices()
            
        elif command == "record":
            # 録音実行
            if len(sys.argv) < 3:
                print("使用方法: python audio_recorder_sounddevice.py record <出力ファイルパス> [録音時間（秒）]")
                sys.exit(1)
            
            output_file = sys.argv[2]
            duration = int(sys.argv[3]) if len(sys.argv) > 3 else 10
            
            print(f"{duration}秒間録音します...")
            print("準備ができたらEnterキーを押してください。")
            input()
            
            try:
                recorder.record_for_duration(output_file, duration)
                print(f"録音完了: {output_file}")
            except Exception as e:
                print(f"録音エラー: {str(e)}")
                
        else:
            print("不明なコマンドです。'list' または 'record' を使用してください。")
    else:
        print("使用方法:")
        print("  python audio_recorder_sounddevice.py list                    # 音声デバイス一覧表示")
        print("  python audio_recorder_sounddevice.py record <ファイルパス> [時間]  # 録音実行")

if __name__ == "__main__":
    main()
