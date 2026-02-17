"""
Main Translation Workflow Application
Real-time speech translation: Mic → STT → Translation → TTS → Speaker
"""

import sys
import os
import time
from datetime import datetime
import threading
import queue
import wave
from pydub import AudioSegment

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
    
    def __init__(self, source_language=None, target_language=None, mode='live', audio_file=None):
        """
        Initialize translation app
        
        Args:
            source_language: Source language name (e.g., 'English (US)')
            target_language: Target language name (e.g., 'Spanish (Spain)')
            mode: 'live' for microphone or 'file' for audio file
            audio_file: Path to audio file (if mode='file')
        """
        self.source_language = source_language or 'English (US)'
        self.target_language = target_language or 'Spanish (Spain)'
        self.mode = mode
        self.audio_file = audio_file
        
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
        
        mode_str = "Audio File" if mode == 'file' else "Live Microphone"
        
        print(f"\n{'='*60}")
        print(f"Translation Workflow App")
        print(f"{'='*60}")
        print(f"Mode: {mode_str}")
        print(f"Source: {self.source_language} → Target: {self.target_language}")
        print(f"{'='*60}\n")
    
    def select_microphone(self):
        """Let user select microphone device"""
        self.audio_capture = AudioCapture()
        device_index = self.audio_capture.select_device_interactive()
        self.audio_capture.device_index = device_index
        return True
    
    def convert_audio_to_wav(self, input_file):
        """
        Convert any audio file to WAV format suitable for processing
        
        Args:
            input_file: Path to audio file (MP3, M4A, WAV, etc.)
        
        Returns:
            Path to converted WAV file
        """
        self._print_info(f"📁 Loading audio file: {input_file}")
        
        # If already WAV with correct format, use as-is
        if input_file.lower().endswith('.wav'):
            with wave.open(input_file, 'rb') as wf:
                if wf.getframerate() == 16000 and wf.getnchannels() == 1:
                    self._print_success("✓ Audio file already in correct format")
                    return input_file
        
        # Convert using pydub
        self._print_info("🔄 Converting to WAV (16kHz, mono)...")
        try:
            audio = AudioSegment.from_file(input_file)
            
            # Convert to 16kHz mono
            audio = audio.set_frame_rate(16000)
            audio = audio.set_channels(1)
            audio = audio.set_sample_width(2)  # 16-bit
            
            # Save to temp file
            temp_wav = os.path.join(settings.OUTPUT_DIR, 'temp_converted.wav')
            audio.export(temp_wav, format='wav')
            
            self._print_success(f"✓ Converted successfully")
            return temp_wav
            
        except Exception as e:
            self._print_error(f"Conversion failed: {e}")
            raise
    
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
        
        self._print_success(f"✓ Saved to: {session_folder}/")
        self._print_info("💡 View translation at: http://localhost:5000")
        
        self.translation_count += 1
        print(f"{'─'*60}")
    
    def run(self):
        """Start the real-time translation workflow"""
        if self.mode == 'file':
            return self.run_file_mode()
        else:
            return self.run_live_mode()
    
    def run_file_mode(self):
        """Process audio file with same visual feedback as live mode"""
        print("\nProcessing audio file...")
        print("Watch the same visual feedback as live mode!\n")
        
        # Convert audio file if needed
        wav_file = self.convert_audio_to_wav(self.audio_file)
        
        # Start background processing thread
        self.running = True
        self.processing_thread = threading.Thread(target=self._process_speech_worker, daemon=True)
        self.processing_thread.start()
        
        chunk_count = 0
        
        try:
            # Read WAV file and process in chunks
            with wave.open(wav_file, 'rb') as wf:
                sample_rate = wf.getframerate()
                duration = wf.getnframes() / sample_rate
                
                self._print_info(f"📊 File duration: {duration:.1f} seconds")
                self._print_info(f"📊 Sample rate: {sample_rate} Hz")
                print()
                
                # Read in chunks matching our VAD chunk size
                chunk_size = int(sample_rate * settings.CHUNK_DURATION_MS / 1000)
                
                while self.running:
                    # Read chunk
                    frames = wf.readframes(chunk_size)
                    if not frames:
                        break
                    
                    # Process with VAD (same as live mode)
                    speech_data, is_complete = self.vad.process_chunk(frames)
                    
                    if is_complete and speech_data:
                        # Complete speech segment detected
                        print()  # New line
                        self.speech_queue.put(speech_data)
                        self._print_info(f"[Speech detected, queue size: {self.speech_queue.qsize()}]")
                        chunk_count = 0
                    elif self.vad.triggered:
                        # Currently "speaking"
                        print("🎤", end="", flush=True)
                        chunk_count = 0
                    else:
                        # Silence
                        chunk_count += 1
                        if chunk_count % 10 == 0:
                            print(".", end="", flush=True)
                    
                    # Simulate real-time by adding small delay
                    time.sleep(settings.CHUNK_DURATION_MS / 1000)
                
                # Flush any remaining audio in buffer (handles end of file)
                speech_data, is_complete = self.vad.flush()
                if is_complete and speech_data:
                    print()
                    self._print_info("[Flushing remaining audio...]")
                    self.speech_queue.put(speech_data)
            
            # Wait for all processing to complete
            print("\n\n⏳ Waiting for all translations to complete...")
            self.speech_queue.join()
            
            print("\n✅ File processing complete!")
            
        except KeyboardInterrupt:
            print("\n\nStopping...")
        finally:
            self.stop()
    
    def run_live_mode(self):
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


def select_mode():
    """Select input mode: live microphone or audio file"""
    print("\n" + "="*60)
    print("Select Input Mode:")
    print("="*60)
    print("[1] 🎤 Live Microphone (real-time)")
    print("[2] 📁 Audio File (recorded)")
    print("="*60)
    
    while True:
        try:
            choice = input("\nSelect mode (1 or 2): ").strip()
            if choice == '1':
                return 'live', None
            elif choice == '2':
                # Get file path
                file_path = input("\nEnter path to audio file (MP3, M4A, WAV): ").strip().strip('"')
                
                # Validate file exists
                if not os.path.exists(file_path):
                    print(f"❌ Error: File not found: {file_path}")
                    continue
                
                return 'file', file_path
            else:
                print("Please enter 1 or 2")
        except Exception as e:
            print(f"Error: {e}")


def main():
    """Main entry point"""
    print("\n" + "🌍" * 30)
    print("REAL-TIME TRANSLATION WORKFLOW")
    print("🌍" * 30)
    
    try:
        # Select languages
        source_lang, target_lang = select_languages()
        
        # Select mode
        mode, audio_file = select_mode()
        
        # Create app
        app = TranslationApp(
            source_language=source_lang,
            target_language=target_lang,
            mode=mode,
            audio_file=audio_file
        )
        
        # Select microphone (only for live mode)
        if mode == 'live':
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
