# Real-Time Translation Workflow - Proof of Concept

Real-time speech translation system using Google Cloud APIs with Voice Activity Detection (VAD).

**Workflow:** Microphone → Speech-to-Text → Translation → Text-to-Speech → Speaker

## 🎯 Project Goals

This is the **Phase 1 POC** for a modular conference translation system. The goal is to validate:
- Real-time audio capture and processing
- VAD-based smart chunking
- Latency characteristics
- Hardware feasibility (Raspberry Pi testing next)

## ✨ Features

- ✅ Real-time speech capture with VAD
- ✅ Automatic speech detection (ignores silence)
- ✅ Streaming Speech-to-Text
- ✅ Translation to multiple languages
- ✅ Text-to-Speech synthesis
- ✅ Audio playback
- ✅ Session logging and audio archiving
- ✅ Support for 10+ languages

## 📋 Prerequisites

- Python 3.7+
- Microphone (USB or built-in)
- Google Cloud Platform account with:
  - Speech-to-Text API enabled
  - Translation API enabled
  - Text-to-Speech API enabled
  - Service account credentials (JSON key file)
- Speakers/headphones for audio output

## 🚀 Quick Start

### 1. Install Dependencies

```bash
# Windows
pip install pyaudio
pip install -r requirements.txt

# Linux/Raspberry Pi
sudo apt-get install portaudio19-dev python3-pyaudio
pip install -r requirements.txt
```

### 2. Set Up Credentials

Place your Google Cloud credentials JSON file in `credentials/` folder and set the environment variable:

**Windows PowerShell:**
```powershell
$env:GOOGLE_APPLICATION_CREDENTIALS="$PWD\credentials\translation-app-credentials.json"
```

**Linux/Mac:**
```bash
export GOOGLE_APPLICATION_CREDENTIALS="$(pwd)/credentials/translation-app-credentials.json"
```

### 3. Run the Application

```bash
python src/main.py
```

The app will:
1. Ask you to select source and target languages
2. Let you choose your microphone
3. Start listening and translating in real-time

## 🎤 How to Use

1. **Select Languages:** Choose your source language (what you speak) and target language (translation output)

2. **Select Microphone:** Pick from the list of available input devices

3. **Start Speaking:** 
   - Speak naturally into your microphone
   - The app shows `🎤` when detecting speech
   - Shows `.` during silence/pauses
   - Automatically processes complete phrases

4. **Listen to Translation:**
   - After you finish speaking (pause detected)
   - Transcript appears
   - Translation shown
   - Audio plays automatically

5. **Stop:** Press `Ctrl+C` to exit

## 📁 Project Structure

```
translation_workflow_test/
├── credentials/              # Google Cloud credentials (gitignored)
├── config/
│   └── settings.py          # Configuration settings
├── src/
│   ├── audio_capture.py     # Microphone input handling
│   ├── vad_processor.py     # Voice Activity Detection
│   ├── google_api_client.py # Google Cloud API wrapper
│   └── main.py              # Main application
├── output/                  # Saved translations (gitignored)
├── logs/                    # Application logs (gitignored)
├── docs/                    # Documentation
├── requirements.txt         # Python dependencies
└── README.md               # This file
```

## 🌍 Supported Languages

- English (US)
- Spanish (Spain/Mexico)
- French (France)
- German
- Italian
- Portuguese (Brazil)
- Japanese
- Chinese (Mandarin)
- Norwegian

*See `config/settings.py` to add more languages*

## ⚙️ Configuration

Edit `config/settings.py` to customize:

```python
# Audio Settings
SAMPLE_RATE = 16000          # Audio sample rate (Hz)
CHUNK_DURATION_MS = 30       # Audio chunk size (ms)

# VAD Settings
VAD_MODE = 3                 # Aggressiveness (0-3)
SILENCE_THRESHOLD = 300      # Silence duration before ending speech (ms)
SPEECH_PADDING_MS = 300      # Extra audio padding (ms)

# Default Languages
DEFAULT_SOURCE_LANGUAGE = 'en-US'
DEFAULT_TARGET_LANGUAGE = 'es'
```

## 🧪 Testing Individual Components

Test each module independently:

```bash
# Test audio capture
python src/audio_capture.py

# Test VAD
python src/vad_processor.py

# Test Google APIs
python src/google_api_client.py
```

## 📊 Output Files

The app saves all translations to `output/` folder:
- `translation_N_HHMMSS.mp3` - Synthesized audio files
- Organized by timestamp

## 🐛 Troubleshooting

### No Microphone Detected
```bash
# List all audio devices
python -c "import pyaudio; p = pyaudio.PyAudio(); [print(f'{i}: {p.get_device_info_by_index(i)[\"name\"]}') for i in range(p.get_device_count())]; p.terminate()"
```

### Credentials Error
- Verify `GOOGLE_APPLICATION_CREDENTIALS` is set correctly
- Check the JSON file exists and is valid
- Ensure APIs are enabled in Google Cloud Console

### Audio Playback Issues
**Windows:**
- Uses default media player (should work out of the box)
- Audio plays but may open in Windows Media Player

**Linux/Raspberry Pi:**
- Install one of these players:
  ```bash
  sudo apt-get install mpg123  # Recommended
  # OR
  sudo apt-get install ffmpeg
  ```

**If playback fails:**
- Audio is still saved to `output/` folder
- You can play files manually
- Check speaker/headphone connection
- Verify volume is not muted

### Poor Transcription Quality
- Reduce background noise
- Speak closer to microphone
- Try different VAD_MODE settings (0-3)
- Check microphone quality/positioning

## 📈 Performance Metrics

Expected latency breakdown:
- Audio capture + VAD: ~500ms
- Network + STT: ~1-2s
- Translation: ~200-500ms
- TTS: ~500ms-1s
- Audio playback: ~200ms

**Total: 3-5 seconds** from speech to translated audio output

## 🔜 Next Steps (Future Phases)

- [ ] **Phase 2:** Build backend proxy server
- [ ] **Phase 3:** Multi-language routing and database storage
- [ ] **Phase 4:** Admin dashboard and user frontend
- [ ] **Phase 5:** Raspberry Pi deployment and testing
- [ ] **Phase 6:** Multi-event support and scaling

## 💡 Tips for Best Results

1. **Speak clearly** with natural pauses between sentences
2. **Minimize background noise**
3. **Use a good quality microphone** (USB mic recommended over built-in)
4. **Test latency** with different settings
5. **Monitor output/** folder to review translations

## 📝 Notes

- This is a POC - production deployment will use backend architecture
- Currently processes one speaker at a time
- Streaming API has 4-minute limit per session (automatically handled)
- Free tier limits: 60 min STT, 500K chars translation, 4M chars TTS per month

## 🤝 Contributing

This is a proprietary project for conference translation services.

## 📄 License

Proprietary - All rights reserved

---

**Version:** 0.1.0  
**Last Updated:** February 2026
