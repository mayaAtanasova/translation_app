# Translation Workflow Test - Setup Instructions

## Quick Start

### 1. Install Dependencies

**Note for Windows users:** PyAudio can be tricky to install. If you get errors, use:

```bash
# For Windows - install pipwin first, then use it to install PyAudio
pip install pipwin
pipwin install pyaudio

# Then install the rest
pip install -r requirements.txt
```

**For Linux/Mac/Raspberry Pi:**
```bash
# Install system dependencies first
sudo apt-get install portaudio19-dev python3-pyaudio

# Then Python packages
pip install -r requirements.txt
```

### 2. Set Up Google Cloud Credentials

**Option A: Environment Variable (Recommended)**

Windows PowerShell:
```powershell
$env:GOOGLE_APPLICATION_CREDENTIALS="$PWD\credentials\translation-app-credentials.json"
```

Windows Command Prompt:
```cmd
set GOOGLE_APPLICATION_CREDENTIALS=%CD%\credentials\translation-app-credentials.json
```

Linux/Mac/Raspberry Pi:
```bash
export GOOGLE_APPLICATION_CREDENTIALS="$(pwd)/credentials/translation-app-credentials.json"
```

**Option B: Using .env file**

Create a `.env` file in the project root:
```
GOOGLE_APPLICATION_CREDENTIALS=./credentials/translation-app-credentials.json
```

The app will automatically load this.

### 3. Verify Installation

Test that PyAudio can detect your microphone:

```bash
python -c "import pyaudio; p = pyaudio.PyAudio(); print(f'Found {p.get_device_count()} audio devices'); p.terminate()"
```

### 4. Run the Application

```bash
python src/main.py
```

## Troubleshooting

### PyAudio Installation Errors (Windows)

If `pip install pyaudio` fails:

1. **Option 1:** Use pipwin (recommended)
   ```bash
   pip install pipwin
   pipwin install pyaudio
   ```

2. **Option 2:** Download pre-built wheel
   - Go to: https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
   - Download the appropriate `.whl` file for your Python version
   - Install: `pip install PyAudio‑0.2.14‑cp313‑cp313‑win_amd64.whl`

3. **Option 3:** Install Visual C++ Build Tools (if you want to compile)
   - Download from Microsoft
   - Then: `pip install pyaudio`

### Google Cloud API Errors

**"DefaultCredentialsError"**
- Make sure `GOOGLE_APPLICATION_CREDENTIALS` is set
- Verify the JSON file exists at the specified path
- Try using absolute path instead of relative

**"API has not been enabled"**
- Enable Speech-to-Text, Translation, and Text-to-Speech APIs in Google Cloud Console
- Wait a few minutes after enabling

### Audio Device Issues

**No microphone detected:**
```bash
# List all audio devices
python -c "import pyaudio; p = pyaudio.PyAudio(); [print(f'{i}: {p.get_device_info_by_index(i)[\"name\"]}') for i in range(p.get_device_count())]; p.terminate()"
```

**Permission denied (Linux):**
```bash
sudo usermod -a -G audio $USER
# Log out and back in
```

## System Requirements

- Python 3.7+
- Microphone (USB or built-in)
- Internet connection (for Google Cloud APIs)
- Audio output (speakers/headphones)

## Dependencies Explained

- **google-cloud-speech** - Speech-to-Text API
- **google-cloud-translate** - Translation API  
- **google-cloud-texttospeech** - Text-to-Speech API
- **pyaudio** - Audio capture and playback
- **webrtcvad** - Voice Activity Detection
- **pydub** - Audio processing utilities
- **python-dotenv** - Environment variable management
- **colorama** - Colored terminal output
