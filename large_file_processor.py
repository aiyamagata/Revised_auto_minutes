"""
大きな音声ファイル処理システム
分割→文字起こし→統合→議事録生成
"""

import os
from typing import List, Optional
import logging
from audio_splitter import AudioSplitter
from whisper_client import WhisperClient
from gpt_formatter import GPTFormatter
from slack_poster import SlackPoster

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LargeFileProcessor:
    def __init__(self, openai_api_key: Optional[str] = None):
        self.splitter = AudioSplitter()
        self.whisper = WhisperClient(api_key=openai_api_key)
        self.formatter = GPTFormatter(api_key=openai_api_key)
        
    def process_large_audio(self, audio_file: str, output_dir: str = "recordings") -> dict:
        """大きな音声ファイルを処理"""
        try:
            print(f"\n🎯 大きな音声ファイルの処理を開始: {audio_file}")
            
            # 1. ファイル分割
            print("\n📂 ステップ1: ファイル分割中...")
            split_files = self.splitter.split_audio_file(audio_file, output_dir)
            print(f"✅ {len(split_files)}個のファイルに分割完了")
            
            # 2. 各ファイルを文字起こし
            print("\n📝 ステップ2: 文字起こし中...")
            transcripts = []
            for i, file in enumerate(split_files, 1):
                print(f"  処理中 {i}/{len(split_files)}: {os.path.basename(file)}")
                text = self.whisper.transcribe_audio(file)
                transcripts.append(text)
                print(f"  ✅ 完了")
            
            # 3. 文字起こしを統合
            full_transcript = "\n\n".join(transcripts)
            
            # 4. 議事録生成
            print("\n🤖 ステップ3: 議事録生成中...")
            result = self.formatter.format_meeting_minutes(full_transcript)
            print("✅ 議事録生成完了")
            
            # 5. ファイル保存
            base_name = os.path.splitext(os.path.basename(audio_file))[0]
            transcript_file = os.path.join(output_dir, f"{base_name}_transcript.txt")
            minutes_file = os.path.join(output_dir, f"{base_name}_minutes.md")
            
            with open(transcript_file, 'w', encoding='utf-8') as f:
                f.write(full_transcript)
            
            with open(minutes_file, 'w', encoding='utf-8') as f:
                f.write(result['formatted_minutes'])
            
            print(f"\n💾 ファイル保存完了:")
            print(f"  文字起こし: {transcript_file}")
            print(f"  議事録: {minutes_file}")
            
            return {
                'audio_file': audio_file,
                'split_files': split_files,
                'transcript_file': transcript_file,
                'minutes_file': minutes_file,
                'transcript_text': full_transcript,
                'formatted_minutes': result['formatted_minutes']
            }
            
        except Exception as e:
            logger.error(f"処理中にエラー: {str(e)}")
            raise

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("使用方法: python large_file_processor.py <音声ファイルパス>")
        sys.exit(1)
    
    processor = LargeFileProcessor()
    result = processor.process_large_audio(sys.argv[1])
    
    print("\n🎉 処理完了!")
    print(f"\n議事録:\n{result['formatted_minutes'][:500]}...")
