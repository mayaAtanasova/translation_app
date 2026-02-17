"""
Google Cloud API client wrapper
Handles Speech-to-Text (streaming), Translation, and Text-to-Speech
"""

from google.cloud import speech_v1
from google.cloud import translate_v2 as translate
from google.cloud import texttospeech
import os
import sys

# Add parent directory to path to import config
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import settings


class GoogleAPIClient:
    """Wrapper for Google Cloud APIs"""
    
    def __init__(self):
        """Initialize all Google Cloud API clients"""
        # Verify credentials are set
        if not os.path.exists(settings.GOOGLE_CREDENTIALS_PATH):
            raise FileNotFoundError(
                f"Google Cloud credentials not found at: {settings.GOOGLE_CREDENTIALS_PATH}\n"
                f"Please set GOOGLE_APPLICATION_CREDENTIALS environment variable"
            )
        
        self.stt_client = speech_v1.SpeechClient()
        self.translate_client = translate.Client()
        self.tts_client = texttospeech.TextToSpeechClient()
        
        print("✓ Google Cloud API clients initialized")
    
    def streaming_recognize(self, audio_generator, language_code=None):
        """
        Streaming Speech-to-Text recognition
        
        Args:
            audio_generator: Generator yielding audio chunks (bytes)
            language_code: Language code (e.g., 'en-US', 'es-ES')
        
        Yields:
            Transcription results as they become available
        """
        language_code = language_code or settings.DEFAULT_SOURCE_LANGUAGE
        
        # Configure streaming recognition
        config = speech_v1.RecognitionConfig(
            encoding=speech_v1.RecognitionConfig.AudioEncoding.LINEAR16,
            sample_rate_hertz=settings.SAMPLE_RATE,
            language_code=language_code,
            enable_automatic_punctuation=True,
            model='default',
        )
        
        streaming_config = speech_v1.StreamingRecognitionConfig(
            config=config,
            interim_results=settings.ENABLE_INTERIM_RESULTS,
        )
        
        # Create request generator
        requests = (
            speech_v1.StreamingRecognizeRequest(audio_content=chunk)
            for chunk in audio_generator
        )
        
        # Perform streaming recognition
        try:
            responses = self.stt_client.streaming_recognize(
                config=streaming_config,
                requests=requests
            )
            
            for response in responses:
                if not response.results:
                    continue
                
                # Get the first result (most recent)
                result = response.results[0]
                
                if not result.alternatives:
                    continue
                
                # Get the best transcription
                transcript = result.alternatives[0].transcript
                is_final = result.is_final
                confidence = result.alternatives[0].confidence if is_final else None
                
                # Apply minimal normalization to final results
                if is_final and transcript:
                    transcript = self._normalize_transcript(transcript)
                
                yield {
                    'transcript': transcript,
                    'is_final': is_final,
                    'confidence': confidence
                }
                
        except Exception as e:
            print(f"Streaming STT error: {e}")
            yield {'error': str(e)}
    
    def _normalize_transcript(self, text):
        """
        Apply minimal safe normalization to transcript
        - Fix whitespace
        - Capitalize first letter
        - Capitalize after full stop
        
        Args:
            text: Raw transcript text
        
        Returns:
            Normalized text
        """
        if not text:
            return text
        
        # Fix whitespace
        text = ' '.join(text.split())
        
        # Capitalize first letter of transcript
        text = text[0].upper() + text[1:] if text else text
        
        # Capitalize letter after ". " or "? " or "! "
        import re
        text = re.sub(r'([.?!])\s+([a-z])', 
                     lambda m: m.group(1) + ' ' + m.group(2).upper(), 
                     text)
        
        # Add period at end if no punctuation
        if text and text[-1] not in '.?!,;:':
            text = text + '.'
        
        return text
    
    def translate_text(self, text, target_language=None, source_language=None):
        """
        Translate text to target language
        
        Args:
            text: Text to translate
            target_language: Target language code (e.g., 'es', 'fr')
            source_language: Source language code (optional, auto-detect if None)
        
        Returns:
            dict: {
                'translated_text': str,
                'detected_source_language': str,
                'confidence': float
            }
        """
        if not text or not text.strip():
            return None
        
        target_language = target_language or settings.DEFAULT_TARGET_LANGUAGE
        
        try:
            result = self.translate_client.translate(
                text,
                target_language=target_language,
                source_language=source_language
            )
            
            return {
                'translated_text': result['translatedText'],
                'detected_source_language': result.get('detectedSourceLanguage', source_language),
                'original_text': text
            }
            
        except Exception as e:
            print(f"Translation error: {e}")
            return {'error': str(e)}
    
    def synthesize_speech(self, text, language_code=None, voice_name=None):
        """
        Convert text to speech
        
        Args:
            text: Text to synthesize
            language_code: Language code (e.g., 'es-ES', 'fr-FR')
            voice_name: Specific voice name (optional)
        
        Returns:
            bytes: MP3 audio data
        """
        if not text or not text.strip():
            return None
        
        language_code = language_code or settings.DEFAULT_TARGET_LANGUAGE_CODE
        
        # Set the text input
        synthesis_input = texttospeech.SynthesisInput(text=text)
        
        # Build voice request
        if voice_name:
            voice = texttospeech.VoiceSelectionParams(
                name=voice_name,
                language_code=language_code
            )
        else:
            voice = texttospeech.VoiceSelectionParams(
                language_code=language_code,
                ssml_gender=texttospeech.SsmlVoiceGender.NEUTRAL
            )
        
        # Select audio format
        audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.MP3,
            speaking_rate=1.0,  # Normal speed
            pitch=0.0  # Normal pitch
        )
        
        try:
            # Perform TTS
            response = self.tts_client.synthesize_speech(
                input=synthesis_input,
                voice=voice,
                audio_config=audio_config
            )
            
            return response.audio_content
            
        except Exception as e:
            print(f"TTS error: {e}")
            return None
    
    def save_audio(self, audio_data, filepath):
        """
        Save audio data to file
        
        Args:
            audio_data: Audio bytes
            filepath: Output file path
        """
        if audio_data:
            with open(filepath, 'wb') as f:
                f.write(audio_data)
            print(f"✓ Audio saved to: {filepath}")
            return filepath
        return None
    
    def full_translation_pipeline(self, text, source_lang_code, target_lang_code, 
                                  target_tts_code, output_file=None):
        """
        Complete pipeline: Text → Translation → TTS
        
        Args:
            text: Original text
            source_lang_code: Source language for translation
            target_lang_code: Target language for translation (2-letter)
            target_tts_code: Target language for TTS (full code like 'es-ES')
            output_file: Optional path to save audio
        
        Returns:
            dict: Results from each step
        """
        result = {
            'original_text': text,
            'translation': None,
            'audio_data': None,
            'audio_file': None
        }
        
        # Step 1: Translate
        translation = self.translate_text(text, target_language=target_lang_code)
        
        if translation and 'translated_text' in translation:
            result['translation'] = translation
            translated_text = translation['translated_text']
            
            # Step 2: Synthesize speech
            audio_data = self.synthesize_speech(translated_text, language_code=target_tts_code)
            
            if audio_data:
                result['audio_data'] = audio_data
                
                # Step 3: Save audio if requested
                if output_file:
                    result['audio_file'] = self.save_audio(audio_data, output_file)
        
        return result


def test_google_api():
    """Test Google Cloud API functionality"""
    print("\n" + "="*60)
    print("Testing Google Cloud APIs")
    print("="*60)
    
    client = GoogleAPIClient()
    
    # Test translation
    print("\n--- Testing Translation ---")
    test_text = "Hello, how are you today?"
    translation = client.translate_text(test_text, target_language='es')
    
    if translation and 'translated_text' in translation:
        print(f"Original: {test_text}")
        print(f"Translated: {translation['translated_text']}")
        print(f"Detected language: {translation.get('detected_source_language')}")
        
        # Test TTS
        print("\n--- Testing Text-to-Speech ---")
        audio_data = client.synthesize_speech(
            translation['translated_text'],
            language_code='es-ES'
        )
        
        if audio_data:
            output_file = os.path.join(settings.OUTPUT_DIR, 'test_tts.mp3')
            client.save_audio(audio_data, output_file)
            print(f"Audio file size: {len(audio_data)} bytes")
    
    print("\n✓ Google API tests complete!")


if __name__ == "__main__":
    test_google_api()
