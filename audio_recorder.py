"""
音声録音機能
マイクからの音声を録音してWAVファイルとして保存するクラス
PyAudioを使わない代替実装
"""

import wave
import os
import threading
import time
import subprocess
import platform
from typing import Optional
import logging

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AudioRecorder:
    def __init__(self, 
                 sample_rate: int = 44100,
                 channels: int = 1):
        """
        AudioRecorderを初期化
        
        Args:
            sample_rate: サンプルレート（デフォルト: 44100Hz）
            channels: チャンネル数（デフォルト: 1=モノラル）
        """
        self.sample_rate = sample_rate
        self.channels = channels
        
        self.is_recording = False
        self.recording_process = None
        
        logger.info("AudioRecorder初期化完了")
    
    def start_recording(self, output_file: str):
        """
        録音を開始
        
        Args:
            output_file: 出力ファイルのパス
        """
        try:
            # 出力ディレクトリを作成
            output_dir = os.path.dirname(output_file)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir)
            
            # システムに応じた録音コマンドを実行
            system = platform.system().lower()
            
            if system == "darwin":  # macOS
                # macOSの場合はsoxまたはrecコマンドを使用
                cmd = [
                    "rec",  # soxのrecコマンド
                    "-r", str(self.sample_rate),
                    "-c", str(self.channels),
                    output_file
                ]
            elif system == "linux":
                # Linuxの場合はarecordコマンドを使用
                cmd = [
                    "arecord",
                    "-f", "S16_LE",
                    "-r", str(self.sample_rate),
                    "-c", str(self.channels),
                    output_file
                ]
            else:
                # Windowsの場合はPowerShellを使用
                cmd = [
                    "powershell", "-Command",
                    f"Add-Type -AssemblyName System.Speech; "
                    f"$synth = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo({self.sample_rate}, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono); "
                    f"$rec = New-Object System.Speech.AudioFormat.SpeechRecognitionEngine; "
                    f"$rec.SetInputToDefaultAudioDevice(); "
                    f"$rec.RecognizeAsync([System.Speech.Recognition.RecognizeMode]::Single); "
                    f"Start-Sleep -Seconds 10"
                ]
            
            self.recording_process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.is_recording = True
            self.output_file = output_file
            
            logger.info(f"録音開始: {output_file}")
            
        except Exception as e:
            logger.error(f"録音開始中にエラーが発生しました: {str(e)}")
            self.stop_recording()
            raise
    
    def stop_recording(self):
        """
        録音を停止
        """
        try:
            if not self.is_recording:
                logger.warning("録音が開始されていません")
                return
            
            self.is_recording = False
            
            # 録音プロセスを終了
            if self.recording_process:
                self.recording_process.terminate()
                self.recording_process.wait()
                self.recording_process = None
            
            if hasattr(self, 'output_file'):
                logger.info(f"録音完了: {self.output_file}")
            else:
                logger.warning("録音データがありません")
                
        except Exception as e:
            logger.error(f"録音停止中にエラーが発生しました: {str(e)}")
            raise
    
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
            
            # システムに応じた録音コマンドを実行
            system = platform.system().lower()
            
            if system == "darwin":  # macOS
                # macOSの場合はsoxのrecコマンドを使用
                cmd = [
                    "rec",  # soxのrecコマンド
                    "-r", str(self.sample_rate),
                    "-c", str(self.channels),
                    output_file,
                    "trim", "0", str(duration_seconds)
                ]
            elif system == "linux":
                # Linuxの場合はarecordコマンドを使用
                cmd = [
                    "arecord",
                    "-f", "S16_LE",
                    "-r", str(self.sample_rate),
                    "-c", str(self.channels),
                    "-d", str(duration_seconds),
                    output_file
                ]
            else:
                # Windowsの場合はPowerShellを使用（簡易版）
                cmd = [
                    "powershell", "-Command",
                    f"Add-Type -AssemblyName System.Speech; "
                    f"$rec = New-Object System.Speech.AudioFormat.SpeechRecognitionEngine; "
                    f"$rec.SetInputToDefaultAudioDevice(); "
                    f"Start-Sleep -Seconds {duration_seconds}"
                ]
            
            logger.info(f"{duration_seconds}秒間録音中...")
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info("指定時間の録音が完了しました")
            else:
                logger.error(f"録音エラー: {result.stderr}")
                raise Exception(f"録音に失敗しました: {result.stderr}")
            
        except Exception as e:
            logger.error(f"指定時間録音中にエラーが発生しました: {str(e)}")
            raise
    
    def list_audio_devices(self):
        """
        利用可能な音声デバイスを一覧表示
        """
        try:
            system = platform.system().lower()
            
            print("利用可能な音声デバイス:")
            print("-" * 50)
            
            if system == "darwin":  # macOS
                # macOSの場合はsystem_profilerを使用
                result = subprocess.run(["system_profiler", "SPAudioDataType"], 
                                      capture_output=True, text=True)
                if result.returncode == 0:
                    print(result.stdout)
                else:
                    print("音声デバイス情報の取得に失敗しました")
                    
            elif system == "linux":
                # Linuxの場合はaplay -lを使用
                result = subprocess.run(["aplay", "-l"], capture_output=True, text=True)
                if result.returncode == 0:
                    print(result.stdout)
                else:
                    print("音声デバイス情報の取得に失敗しました")
                    
            else:
                # Windowsの場合はPowerShellを使用
                cmd = [
                    "powershell", "-Command",
                    "Get-WmiObject -Class Win32_SoundDevice | Select-Object Name, Status"
                ]
                result = subprocess.run(cmd, capture_output=True, text=True)
                if result.returncode == 0:
                    print(result.stdout)
                else:
                    print("音声デバイス情報の取得に失敗しました")
            
        except Exception as e:
            logger.error(f"音声デバイス一覧取得中にエラーが発生しました: {str(e)}")

def main():
    """
    テスト用のメイン関数
    """
    import sys
    
    recorder = AudioRecorder()
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "list":
            # 音声デバイス一覧表示
            recorder.list_audio_devices()
            
        elif command == "record":
            # 録音実行
            if len(sys.argv) < 3:
                print("使用方法: python audio_recorder.py record <出力ファイルパス> [録音時間（秒）]")
                sys.exit(1)
            
            output_file = sys.argv[2]
            duration = int(sys.argv[3]) if len(sys.argv) > 3 else 10
            
            print(f"{duration}秒間録音します...")
            print("録音を開始するにはEnterキーを押してください。")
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
        print("  python audio_recorder.py list                    # 音声デバイス一覧表示")
        print("  python audio_recorder.py record <ファイルパス> [時間]  # 録音実行")

if __name__ == "__main__":
    main()
