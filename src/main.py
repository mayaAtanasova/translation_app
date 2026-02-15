"""
Main Translation Workflow Application
Real-time speech translation: Mic → STT → Translation → TTS → Speaker
"""

import sys
import os
import time
from datetime import datetime
import tempfile
import subprocess
import platform
import threading
import queue

# Add src to path
sys.path.insert(0, os.path.dirname(__file__))

from audio_capture import AudioCapture
from vad_processor import VADProcessor
from google_api_client import GoogleAPIClient
from config import settings

try:
    from colorama import init, Fore, Style
    init()
    HAS_COLOR = True
except ImportError:
    HAS_COLOR = False


class TranslationApp:
    """Real-time translation application"""
    
    def __init__(self, source_language=None, target_language=None):
        """
        Initialize translation app
        
        Args:
            source_language: Source language name (e.g., 'English (US)')
            target_language: Target language name (e.g., 'Spanish (Spain)')
        """
        self.source_language = source_language or 'English (US)'
        self.target_language = target_language or 'Spanish (Spain)'
        
        # Get language codes
        self.source_codes = settings.SUPPORTED_LANGUAGES.get(self.source_language)
        self.target_codes = settings.SUPPORTED_LANGUAGES.get(self.target_language)
        
        if not self.source_codes or not self.target_codes:
            raise ValueError(f"Unsupported language configuration")
        
        # Initialize components
        self.audio_capture = None
        self.vad = VADProcessor()
        self.google_api = GoogleAPIClient()
        
        self.running = False
        self.translation_count = 0
        
        # Queue for processing speech segments in background
        self.speech_queue = queue.Queue()
        self.processing_thread = None
        
        print(f"\n{'='*60}")
        print(f"Translation Workflow App")
        print(f"{'='*60}")
        print(f"Source: {self.source_language} → Target: {self.target_language}")
        print(f"{'='*60}\n")
    
    def select_microphone(self):
        """Let user select microphone device"""
        self.audio_capture = AudioCapture()
        device_index = self.audio_capture.select_device_interactive()
        self.audio_capture.device_index = device_index
        return True
    
    def _process_speech_worker(self):
        """Background worker thread for processing speech segments"""
        while self.running:
            try:
                # Get speech segment from queue (with timeout)
                audio_data = self.speech_queue.get(timeout=0.5)
                if audio_data is None:  # Poison pill to stop thread
                    break
                
                self.process_speech_segment(audio_data)
                self.speech_queue.task_done()
                
            except queue.Empty:
                continue
            except Exception as e:
                self._print_error(f"Processing error: {e}")
                import traceback
                traceback.print_exc()
    
    def process_speech_segment(self, audio_data):
        """
        Process a complete speech segment through the pipeline
        
        Args:
            audio_data: Raw audio bytes
        """
        if len(audio_data) < 1000:  # Too short, ignore
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Create timestamped folder for this translation
        session_folder = os.path.join(settings.OUTPUT_DIR, timestamp)
        os.makedirs(session_folder, exist_ok=True)
        
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Processing speech segment ({len(audio_data)} bytes)...")
        
        # Save original audio as WAV
        original_audio_file = os.path.join(session_folder, 'original.wav')
        self._save_wav(audio_data, original_audio_file)
        
        # Create audio generator for streaming API
        def audio_generator():
            yield audio_data
        
        # Step 1: Speech-to-Text
        transcript = None
        for result in self.google_api.streaming_recognize(
            audio_generator(),
            language_code=self.source_codes[0]
        ):
            if 'error' in result:
                self._print_error(f"STT Error: {result['error']}")
                return
            
            if result.get('is_final'):
                transcript = result['transcript']
                confidence = result.get('confidence', 0)
                self._print_info(f"Transcript: {transcript}")
                if confidence:
                    self._print_info(f"Confidence: {confidence:.2%}")
                break
        
        if not transcript or not transcript.strip():
            self._print_warning("No speech detected")
            return
        
        # Step 2: Translation
        translation = self.google_api.translate_text(
            transcript,
            target_language=self.target_codes[1],
            source_language=self.source_codes[1]
        )
        
        if not translation or 'error' in translation:
            self._print_error(f"Translation Error: {translation.get('error', 'Unknown')}")
            return
        
        translated_text = translation['translated_text']
        self._print_success(f"Translation: {translated_text}")
        
        # Step 3: Text-to-Speech
        audio_output = self.google_api.synthesize_speech(
            translated_text,
            language_code=self.target_codes[2]
        )
        
        if not audio_output:
            self._print_error("TTS Error: No audio generated")
            return
        
        # Step 4: Save translated audio
        translated_audio_file = os.path.join(session_folder, 'translated.mp3')
        self.google_api.save_audio(audio_output, translated_audio_file)
        
        # Step 5: Save transcript as text file
        transcript_file = os.path.join(session_folder, 'transcript.txt')
        with open(transcript_file, 'w', encoding='utf-8') as f:
            f.write(f"Source Language: {self.source_language}\n")
            f.write(f"Target Language: {self.target_language}\n")
            f.write(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"\n{'='*60}\n\n")
            f.write(f"Original ({self.source_codes[1]}):\n{transcript}\n\n")
            f.write(f"Translation ({self.target_codes[1]}):\n{translated_text}\n")
        
        self._print_success(f"Saved to: {session_folder}/")
        
        # Step 6: Play audio
        self._print_info("Playing translation...")
        self._play_audio(audio_output)
        
        self.translation_count += 1
        print(f"{'─'*60}")
    
    def run(self):
        """Start the real-time translation workflow"""
        print("\nStarting real-time translation...")
        print("Speak into your microphone. Press Ctrl+C to stop.\n")
        
        if not self.audio_capture.start_stream():
            self._print_error("Failed to start audio stream")
            return
        
        self.running = True
        
        # Start background processing thread
        self.processing_thread = threading.Thread(target=self._process_speech_worker, daemon=True)
        self.processing_thread.start()
        
        chunk_count = 0
        
        try:
            while self.running:
                # Read audio chunk
                chunk = self.audio_capture.read_chunk()
                if not chunk:
                    break
                
                # Process with VAD
                speech_data, is_complete = self.vad.process_chunk(chunk)
                
                if is_complete and speech_data:
                    # Complete speech segment detected - add to queue
                    print()  # New line
                    self.speech_queue.put(speech_data)
                    self._print_info(f"[Speech queued for processing, queue size: {self.speech_queue.qsize()}]")
                    chunk_count = 0
                elif self.vad.triggered:
                    # Currently speaking
                    print("🎤", end="", flush=True)
                    chunk_count = 0
                else:
                    # Silence - show dot every 10 chunks (~320ms)
                    chunk_count += 1
                    if chunk_count % 10 == 0:
                        print(".", end="", flush=True)
                
        except KeyboardInterrupt:
            print("\n\nStopping...")
        finally:
            self.stop()
    
    def stop(self):
        """Stop the application"""
        self.running = False
        
        # Stop background thread
        if self.processing_thread:
            self.speech_queue.put(None)  # Poison pill
            self.processing_thread.join(timeout=2)
        
        if self.audio_capture:
            self.audio_capture.cleanup()
        
        print(f"\n{'='*60}")
        print(f"Session complete!")
        print(f"Total translations: {self.translation_count}")
        print(f"{'='*60}\n")
    
    def _play_audio(self, audio_data):
        """Play audio data using system audio player"""
        try:
            # Save to temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as tmp_file:
                tmp_file.write(audio_data)
                tmp_path = tmp_file.name
            
            # Play using system-specific command
            system = platform.system()
            
            if system == 'Windows':
                # Windows: Use default media player
                os.startfile(tmp_path)
                # Wait for playback (estimate based on file size)
                time.sleep(min(len(audio_data) / 10000, 10))  # Rough estimate
                
            elif system == 'Darwin':  # macOS
                subprocess.run(['afplay', tmp_path], check=True)
                
            elif system == 'Linux':
                # Try common Linux players
                players = ['mpg123', 'ffplay', 'cvlc', 'mplayer']
                for player in players:
                    try:
                        subprocess.run([player, tmp_path], 
                                     check=True, 
                                     stdout=subprocess.DEVNULL, 
                                     stderr=subprocess.DEVNULL)
                        break
                    except (subprocess.CalledProcessError, FileNotFoundError):
                        continue
            
            # Clean up temporary file
            try:
                os.unlink(tmp_path)
            except:
                pass
                
        except Exception as e:
            self._print_error(f"Playback error: {e}")
            self._print_warning("Audio saved but playback failed. Check output folder.")
    
    def _save_wav(self, audio_data, filepath):
        """Save raw audio as WAV file"""
        import wave
        with wave.open(filepath, 'wb') as wf:
            wf.setnchannels(settings.CHANNELS)
            wf.setsampwidth(2)  # 16-bit
            wf.setframerate(settings.SAMPLE_RATE)
            wf.writeframes(audio_data)
    
    # Colored output helpers
    def _print_info(self, msg):
        if HAS_COLOR:
            print(f"{Fore.CYAN}{msg}{Style.RESET_ALL}")
        else:
            print(f"[INFO] {msg}")
    
    def _print_success(self, msg):
        if HAS_COLOR:
            print(f"{Fore.GREEN}{msg}{Style.RESET_ALL}")
        else:
            print(f"[SUCCESS] {msg}")
    
    def _print_warning(self, msg):
        if HAS_COLOR:
            print(f"{Fore.YELLOW}{msg}{Style.RESET_ALL}")
        else:
            print(f"[WARNING] {msg}")
    
    def _print_error(self, msg):
        if HAS_COLOR:
            print(f"{Fore.RED}{msg}{Style.RESET_ALL}")
        else:
            print(f"[ERROR] {msg}")


def select_languages():
    """Interactive language selection"""
    print("\n" + "="*60)
    print("Available Languages:")
    print("="*60)
    
    languages = list(settings.SUPPORTED_LANGUAGES.keys())
    for i, lang in enumerate(languages, 1):
        print(f"[{i}] {lang}")
    
    print("="*60)
    
    # Select source language
    while True:
        try:
            choice = input("\nSelect SOURCE language (number): ").strip()
            idx = int(choice) - 1
            if 0 <= idx < len(languages):
                source_lang = languages[idx]
                break
            else:
                print("Invalid selection")
        except ValueError:
            print("Please enter a number")
    
    # Select target language
    while True:
        try:
            choice = input("Select TARGET language (number): ").strip()
            idx = int(choice) - 1
            if 0 <= idx < len(languages):
                target_lang = languages[idx]
                if target_lang != source_lang:
                    break
                else:
                    print("Target must be different from source")
            else:
                print("Invalid selection")
        except ValueError:
            print("Please enter a number")
    
    return source_lang, target_lang


def main():
    """Main entry point"""
    print("\n" + "🌍" * 30)
    print("REAL-TIME TRANSLATION WORKFLOW")
    print("🌍" * 30)
    
    try:
        # Select languages
        source_lang, target_lang = select_languages()
        
        # Create app
        app = TranslationApp(
            source_language=source_lang,
            target_language=target_lang
        )
        
        # Select microphone
        app.select_microphone()
        
        # Run translation loop
        app.run()
        
    except KeyboardInterrupt:
        print("\n\nExiting...")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
