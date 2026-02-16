# Google Cloud Translation App Test - Setup Guide

## Prerequisites
- Python 3.7 or higher
- A Google Cloud Platform project
- Billing enabled on your GCP project

## Step 1: Enable Required APIs

In your Google Cloud Console, enable these APIs:
1. **Cloud Speech-to-Text API**
2. **Cloud Translation API**
3. **Cloud Text-to-Speech API**

You can enable them via:
- Google Cloud Console → APIs & Services → Library → Search for each API → Enable
- Or use gcloud CLI:
```bash
gcloud services enable speech.googleapis.com
gcloud services enable translate.googleapis.com
gcloud services enable texttospeech.googleapis.com
```

## Step 2: Create Service Account Credentials

1. Go to Google Cloud Console → IAM & Admin → Service Accounts
2. Click "Create Service Account"
3. Give it a name (e.g., "translation-app-test")
4. Grant it these roles:
   - Cloud Speech Client
   - Cloud Translation API User
   - Cloud Text-to-Speech Client
5. Click "Create Key" → JSON format
6. Save the JSON file securely (e.g., `translation-app-credentials.json`)

## Step 3: Set Up Environment

### Set the credentials environment variable:

**Linux/Mac:**
```bash
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your/translation-app-credentials.json"
```

**Windows (Command Prompt):**
```cmd
set GOOGLE_APPLICATION_CREDENTIALS=C:\path\to\your\translation-app-credentials.json
```

**Windows (PowerShell):**
```powershell
$env:GOOGLE_APPLICATION_CREDENTIALS="C:\path\to\your\translation-app-credentials.json"
```

### Install Python dependencies:
```bash
pip install -r requirements.txt
```

## Step 4: Run the Test

### Basic Test (Translation and TTS only):
```bash
python translation_app_test.py
```

This will test the Translation and Text-to-Speech APIs without requiring audio input.

### Full Workflow Test (STT → Translation → TTS):

You'll need an audio file. Here's how to create one or use existing:

**Option 1: Record your own audio**
- Use any recording app
- Save as WAV format, 16kHz sample rate, mono channel
- Example: Record yourself saying "Hello, how are you today?"

**Option 2: Use Python to test**
```python
from translation_app_test import TranslationAppTester

tester = TranslationAppTester()

# Full workflow: English audio → Spanish translation → Spanish audio
result = tester.full_workflow_test(
    audio_file_path='my_recording.wav',
    target_language='es',
    target_language_code='es-ES',
    output_audio_path='translated_spanish.mp3'
)

print(f"\nOriginal: {result['original_text']}")
print(f"Translated: {result['translated_text']}")
print(f"Output audio: {result['output_audio_file']}")
```

## Supported Languages

### Common Language Codes:
- **English:** `en` (translation), `en-US` (STT/TTS)
- **Spanish:** `es` (translation), `es-ES` or `es-US` (STT/TTS)
- **French:** `fr` (translation), `fr-FR` (STT/TTS)
- **German:** `de` (translation), `de-DE` (STT/TTS)
- **Japanese:** `ja` (translation), `ja-JP` (STT/TTS)
- **Chinese (Simplified):** `zh` (translation), `zh-CN` (STT/TTS)
- **Portuguese:** `pt` (translation), `pt-BR` or `pt-PT` (STT/TTS)
- **Italian:** `it` (translation), `it-IT` (STT/TTS)

## Usage Examples

### Test Translation Only:
```python
from translation_app_test import TranslationAppTester

tester = TranslationAppTester()
result = tester.translate_text("Hello world!", target_language='fr')
print(result['translated_text'])  # "Bonjour le monde!"
```

### Test Text-to-Speech Only:
```python
from translation_app_test import TranslationAppTester

tester = TranslationAppTester()
tester.synthesize_speech(
    text="Bonjour, comment allez-vous?",
    output_file_path='french_greeting.mp3',
    language_code='fr-FR'
)
```

### Test Speech-to-Text Only:
```python
from translation_app_test import TranslationAppTester

tester = TranslationAppTester()
text = tester.transcribe_audio('my_audio.wav', source_language='en-US')
print(text)
```

## Troubleshooting

### Error: "Could not automatically determine credentials"
- Make sure `GOOGLE_APPLICATION_CREDENTIALS` is set correctly
- Verify the JSON key file exists at the specified path
- Try restarting your terminal/IDE after setting the variable

### Error: "API has not been enabled"
- Go to Google Cloud Console and enable the required APIs
- Wait a few minutes for the API to activate

### Error: "The caller does not have permission"
- Check that your service account has the correct roles
- Verify billing is enabled on your project

### Audio Format Issues
For STT, the audio should be:
- WAV or FLAC format (recommended)
- 16kHz sample rate
- Mono channel
- 16-bit PCM encoding

You can convert audio using ffmpeg:
```bash
ffmpeg -i input.mp3 -ar 16000 -ac 1 -sample_fmt s16 output.wav
```

## Cost Estimates (as of 2024)

- **Speech-to-Text:** ~$0.006 per 15 seconds
- **Translation:** $20 per 1M characters
- **Text-to-Speech:** $4 per 1M characters (Standard), $16 per 1M (WaveNet/Neural2)

Free tier includes:
- 60 minutes STT per month
- 500K characters translation per month
- 4M characters TTS (Standard voices) per month

## Next Steps

Once this test works, you can:
1. Build a web interface (Flask/FastAPI)
2. Add streaming STT for real-time transcription
3. Implement language detection
4. Add support for multiple voices
5. Create a mobile app interface
