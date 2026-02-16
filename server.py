"""
Simple Flask server for Translation Viewer
Serves the web interface and provides API to access translation data
"""

from flask import Flask, jsonify, send_file, render_template_string
from flask_cors import CORS
import os
import json
from datetime import datetime
import argparse

app = Flask(__name__)
CORS(app)  # Enable CORS for development

# Configuration
OUTPUT_DIR = './output'


@app.route('/')
def index():
    """Serve the main viewer page"""
    return render_template_string(HTML_TEMPLATE)


@app.route('/api/translations')
def get_translations():
    """Get list of all translations with metadata"""
    translations = []
    
    if not os.path.exists(OUTPUT_DIR):
        return jsonify([])
    
    # Get all timestamp folders
    folders = [f for f in os.listdir(OUTPUT_DIR) 
               if os.path.isdir(os.path.join(OUTPUT_DIR, f))]
    
    # Sort by timestamp (newest first)
    folders.sort(reverse=True)
    
    for folder in folders:
        folder_path = os.path.join(OUTPUT_DIR, folder)
        transcript_path = os.path.join(folder_path, 'transcript.txt')
        
        if os.path.exists(transcript_path):
            # Parse transcript file
            with open(transcript_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Extract metadata
            lines = content.split('\n')
            metadata = {}
            original_text = ""
            translated_text = ""
            
            # Parse the file
            in_original = False
            in_translation = False
            
            for line in lines:
                if line.startswith('Source Language:'):
                    metadata['source_language'] = line.split(':', 1)[1].strip()
                elif line.startswith('Target Language:'):
                    metadata['target_language'] = line.split(':', 1)[1].strip()
                elif line.startswith('Timestamp:'):
                    metadata['timestamp'] = line.split(':', 1)[1].strip()
                elif line.startswith('Original ('):
                    in_original = True
                    in_translation = False
                elif line.startswith('Translation ('):
                    in_original = False
                    in_translation = True
                elif in_original and line.strip():
                    original_text = line.strip()
                elif in_translation and line.strip():
                    translated_text = line.strip()
            
            translations.append({
                'id': folder,
                'timestamp': folder,
                'source_language': metadata.get('source_language', 'Unknown'),
                'target_language': metadata.get('target_language', 'Unknown'),
                'original_text': original_text,
                'translated_text': translated_text,
                'has_original_audio': os.path.exists(os.path.join(folder_path, 'original.wav')),
                'has_translated_audio': os.path.exists(os.path.join(folder_path, 'translated.mp3'))
            })
    
    return jsonify(translations)


@app.route('/api/audio/<timestamp>/<filename>')
def get_audio(timestamp, filename):
    """Serve audio files"""
    file_path = os.path.join(OUTPUT_DIR, timestamp, filename)
    
    if os.path.exists(file_path):
        return send_file(file_path)
    else:
        return "File not found", 404


# HTML Template (embedded for simplicity)
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Translation Viewer</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 900px;
            margin: 0 auto;
        }
        
        .header {
            background: white;
            padding: 30px;
            border-radius: 15px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.1);
            margin-bottom: 30px;
            text-align: center;
        }
        
        .header h1 {
            color: #333;
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        
        .header p {
            color: #666;
            font-size: 1.1em;
        }
        
        .mode-toggle {
            margin-top: 20px;
            display: flex;
            justify-content: center;
            gap: 10px;
        }
        
        .mode-btn {
            padding: 10px 25px;
            border: 2px solid #667eea;
            background: white;
            color: #667eea;
            border-radius: 25px;
            font-size: 0.9em;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s;
        }
        
        .mode-btn.active {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border-color: #764ba2;
        }
        
        .mode-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(102, 126, 234, 0.3);
        }
        
        .mode-indicator {
            margin-top: 15px;
            padding: 10px 20px;
            border-radius: 20px;
            font-size: 0.9em;
            font-weight: 600;
        }
        
        .mode-indicator.presenter {
            background: #fff3cd;
            color: #856404;
        }
        
        .mode-indicator.viewer {
            background: #d4edda;
            color: #155724;
        }
        
        .stats {
            display: flex;
            justify-content: center;
            gap: 30px;
            margin-top: 20px;
        }
        
        .stat {
            text-align: center;
        }
        
        .stat-number {
            font-size: 2em;
            font-weight: bold;
            color: #667eea;
        }
        
        .stat-label {
            color: #999;
            font-size: 0.9em;
        }
        
        .translation-card {
            background: white;
            padding: 25px;
            border-radius: 15px;
            margin-bottom: 20px;
            box-shadow: 0 5px 20px rgba(0,0,0,0.1);
            transition: transform 0.2s, box-shadow 0.2s;
        }
        
        .translation-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 10px 30px rgba(0,0,0,0.15);
        }
        
        .card-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
            padding-bottom: 15px;
            border-bottom: 2px solid #f0f0f0;
        }
        
        .timestamp {
            color: #999;
            font-size: 0.9em;
        }
        
        .languages {
            background: #f8f9fa;
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 0.85em;
            color: #667eea;
            font-weight: 600;
        }
        
        .text-block {
            margin-bottom: 15px;
        }
        
        .text-label {
            font-size: 0.85em;
            color: #999;
            margin-bottom: 5px;
            display: flex;
            align-items: center;
            gap: 5px;
        }
        
        .text-content {
            font-size: 1.1em;
            color: #333;
            line-height: 1.6;
        }
        
        .original {
            background: #f8f9ff;
            padding: 15px;
            border-radius: 10px;
            border-left: 4px solid #667eea;
        }
        
        .translated {
            background: #f0fff4;
            padding: 15px;
            border-radius: 10px;
            border-left: 4px solid #48bb78;
        }
        
        .audio-controls {
            display: flex;
            gap: 15px;
            margin-top: 20px;
            padding-top: 20px;
            border-top: 2px solid #f0f0f0;
        }
        
        .audio-btn {
            flex: 1;
            padding: 12px 20px;
            border: none;
            border-radius: 8px;
            font-size: 0.95em;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
        }
        
        .audio-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(0,0,0,0.2);
        }
        
        .btn-original {
            background: #667eea;
            color: white;
        }
        
        .btn-translated {
            background: #48bb78;
            color: white;
        }
        
        .audio-btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        
        .empty-state {
            background: white;
            padding: 60px;
            border-radius: 15px;
            text-align: center;
            color: #999;
        }
        
        .empty-state h2 {
            margin-bottom: 10px;
            color: #666;
        }
        
        .loading {
            text-align: center;
            padding: 40px;
            color: white;
            font-size: 1.2em;
        }
        
        .refresh-btn {
            position: fixed;
            bottom: 30px;
            right: 30px;
            background: white;
            color: #667eea;
            border: none;
            padding: 15px 25px;
            border-radius: 50px;
            font-size: 1em;
            font-weight: 600;
            cursor: pointer;
            box-shadow: 0 5px 20px rgba(0,0,0,0.2);
            transition: all 0.2s;
        }
        
        .refresh-btn:hover {
            transform: translateY(-3px);
            box-shadow: 0 8px 25px rgba(0,0,0,0.3);
        }
        
        .activation-overlay {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.8);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 9999;
        }
        
        .activation-card {
            background: white;
            padding: 40px;
            border-radius: 20px;
            text-align: center;
            max-width: 400px;
        }
        
        .activation-card h2 {
            color: #333;
            margin-bottom: 15px;
        }
        
        .activation-card p {
            color: #666;
            margin-bottom: 25px;
            line-height: 1.6;
        }
        
        .activate-btn {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            padding: 15px 40px;
            border-radius: 50px;
            font-size: 1.1em;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s;
        }
        
        .activate-btn:hover {
            transform: scale(1.05);
            box-shadow: 0 10px 30px rgba(102, 126, 234, 0.4);
        }
        
        .hidden {
            display: none;
        }
    </style>
</head>
<body>
    <!-- Auto-play activation overlay -->
    <div id="activation-overlay" class="activation-overlay">
        <div class="activation-card">
            <h2>🎵 Enable Audio</h2>
            <p>Click the button below to enable automatic audio playback for translations.</p>
            <button class="activate-btn" onclick="activateAutoPlay()">Start Listening</button>
        </div>
    </div>
    
    <div class="container">
        <div class="header">
            <h1>🌍 Translation Viewer</h1>
            <p>Real-time Translation Sessions</p>
            
            <div class="mode-toggle">
                <button class="mode-btn" id="presenter-btn" onclick="setMode('presenter')">
                    👨‍💼 Presenter Mode
                </button>
                <button class="mode-btn active" id="viewer-btn" onclick="setMode('viewer')">
                    👥 Viewer Mode
                </button>
            </div>
            
            <div class="mode-indicator viewer" id="mode-indicator">
                🔊 Auto-play enabled - Audio will play automatically
            </div>
            
            <div class="stats">
                <div class="stat">
                    <div class="stat-number" id="total-count">0</div>
                    <div class="stat-label">Total Translations</div>
                </div>
            </div>
        </div>
        
        <div id="translations-container">
            <div class="loading">Loading translations...</div>
        </div>
    </div>
    
    <button class="refresh-btn" onclick="loadTranslations()">🔄 Refresh</button>
    
    <script>
        let currentAudio = null;
        let lastTranslationId = null;
        let audioQueue = [];
        let isPlaying = false;
        let autoPlayEnabled = false;
        let currentMode = 'viewer';  // 'presenter' or 'viewer'
        
        function setMode(mode) {
            currentMode = mode;
            
            // Update button styles
            document.getElementById('presenter-btn').classList.toggle('active', mode === 'presenter');
            document.getElementById('viewer-btn').classList.toggle('active', mode === 'viewer');
            
            // Update indicator
            const indicator = document.getElementById('mode-indicator');
            if (mode === 'presenter') {
                indicator.className = 'mode-indicator presenter';
                indicator.innerHTML = '🔇 Presenter Mode - Audio disabled (you control the demo)';
                autoPlayEnabled = false;
                
                // Stop any playing audio
                if (currentAudio) {
                    currentAudio.pause();
                    currentAudio = null;
                }
                audioQueue = [];
                isPlaying = false;
            } else {
                indicator.className = 'mode-indicator viewer';
                indicator.innerHTML = '🔊 Viewer Mode - Audio will play automatically';
                autoPlayEnabled = true;
            }
            
            // Save preference
            localStorage.setItem('translationViewerMode', mode);
        }
        
        function activateAutoPlay() {
            // Hide overlay
            document.getElementById('activation-overlay').classList.add('hidden');
            
            // Only enable auto-play if in viewer mode
            if (currentMode === 'viewer') {
                autoPlayEnabled = true;
            }
            
            // Play a silent audio to "unlock" audio for this page
            const silentAudio = new Audio('data:audio/mp3;base64,SUQzBAAAAAAAI1RTU0UAAAAPAAADTGF2ZjU4Ljc2LjEwMAAAAAAAAAAAAAAA//tQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAASW5mbwAAAA8AAAACAAABhADAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMD/////////////////////////////////////////////////////////////////////////////////////////////////AAAAAExhdmM1OC4xMzQAAAAAAAAAAAAAAAAkAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA//sQZAAP8AAAaQAAAAgAAA0gAAABAAABpAAAACAAADSAAAAETEFNRTMuMTAwVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV');
            silentAudio.play().then(() => {
                console.log('Auto-play activated!');
            }).catch(() => {
                console.log('Silent audio failed, but continuing anyway');
            });
            
            // Load translations immediately
            loadTranslations();
        }
        
        async function loadTranslations() {
            try {
                const response = await fetch('/api/translations');
                const translations = await response.json();
                
                const container = document.getElementById('translations-container');
                const totalCount = document.getElementById('total-count');
                
                totalCount.textContent = translations.length;
                
                if (translations.length === 0) {
                    container.innerHTML = `
                        <div class="empty-state">
                            <h2>No translations yet</h2>
                            <p>Start speaking to see translations appear here!</p>
                        </div>
                    `;
                    return;
                }
                
                // Check for new translations and auto-play (only in viewer mode)
                if (translations.length > 0 && autoPlayEnabled && currentMode === 'viewer') {
                    const latestTranslation = translations[0];
                    if (lastTranslationId !== latestTranslation.id && latestTranslation.has_translated_audio) {
                        // New translation detected - auto-play!
                        lastTranslationId = latestTranslation.id;
                        queueAudio(latestTranslation.id, 'translated.mp3');
                    }
                }
                
                container.innerHTML = translations.map(t => `
                    <div class="translation-card">
                        <div class="card-header">
                            <div class="timestamp">📅 ${formatTimestamp(t.timestamp)}</div>
                            <div class="languages">${t.source_language} → ${t.target_language}</div>
                        </div>
                        
                        <div class="text-block original">
                            <div class="text-label">🎤 Original</div>
                            <div class="text-content">${t.original_text}</div>
                        </div>
                        
                        <div class="text-block translated">
                            <div class="text-label">🌍 Translation</div>
                            <div class="text-content">${t.translated_text}</div>
                        </div>
                        
                        <div class="audio-controls">
                            <button class="audio-btn btn-original" 
                                    onclick="playAudioNow('${t.id}', 'original.wav')"
                                    ${!t.has_original_audio ? 'disabled' : ''}>
                                🔊 Play Original
                            </button>
                            <button class="audio-btn btn-translated" 
                                    onclick="playAudioNow('${t.id}', 'translated.mp3')"
                                    ${!t.has_translated_audio ? 'disabled' : ''}>
                                🔊 Play Translation
                            </button>
                        </div>
                    </div>
                `).join('');
                
            } catch (error) {
                console.error('Error loading translations:', error);
                document.getElementById('translations-container').innerHTML = `
                    <div class="empty-state">
                        <h2>Error loading translations</h2>
                        <p>${error.message}</p>
                    </div>
                `;
            }
        }
        
        function queueAudio(timestamp, filename) {
            // Add to queue
            audioQueue.push({ timestamp, filename });
            
            // Start playing if not already playing
            if (!isPlaying) {
                playNextInQueue();
            }
        }
        
        function playNextInQueue() {
            if (audioQueue.length === 0) {
                isPlaying = false;
                return;
            }
            
            isPlaying = true;
            const { timestamp, filename } = audioQueue.shift();
            
            const url = `/api/audio/${timestamp}/${filename}`;
            currentAudio = new Audio(url);
            
            currentAudio.onended = () => {
                // Play next in queue when current finishes
                playNextInQueue();
            };
            
            currentAudio.onerror = (e) => {
                console.error('Audio playback error:', e);
                // Skip to next on error
                playNextInQueue();
            };
            
            currentAudio.play().catch(err => {
                console.error('Play failed:', err);
                playNextInQueue();
            });
        }
        
        function playAudioNow(timestamp, filename) {
            // Manual play - stop queue and play immediately
            audioQueue = [];
            
            if (currentAudio) {
                currentAudio.pause();
                currentAudio = null;
            }
            
            isPlaying = false;
            queueAudio(timestamp, filename);
        }
        
        function formatTimestamp(timestamp) {
            // Format: 20260216_143052 -> 2026-02-16 14:30:52
            const year = timestamp.substr(0, 4);
            const month = timestamp.substr(4, 2);
            const day = timestamp.substr(6, 2);
            const hour = timestamp.substr(9, 2);
            const minute = timestamp.substr(11, 2);
            const second = timestamp.substr(13, 2);
            
            return `${year}-${month}-${day} ${hour}:${minute}:${second}`;
        }
        
        // Auto-refresh every 2 seconds (faster for better responsiveness)
        setInterval(() => {
            if (autoPlayEnabled || currentMode === 'presenter') {
                loadTranslations();
            }
        }, 2000);
        
        // Restore saved mode preference
        window.addEventListener('DOMContentLoaded', () => {
            const savedMode = localStorage.getItem('translationViewerMode') || 'viewer';
            setMode(savedMode);
        });
        
        // Don't load initially - wait for user to activate
        // loadTranslations() will be called after activation
    </script>
</body>
</html>
"""


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Translation Viewer Server')
    parser.add_argument('--host', default='127.0.0.1', 
                       help='Host to bind to (use 0.0.0.0 for network access)')
    parser.add_argument('--port', type=int, default=5000, 
                       help='Port to bind to')
    
    args = parser.parse_args()
    
    print("\n" + "="*60)
    print("🌍 Translation Viewer Server")
    print("="*60)
    print(f"\nServer starting on http://{args.host}:{args.port}")
    
    if args.host == '0.0.0.0':
        import socket
        local_ip = socket.gethostbyname(socket.gethostname())
        print(f"\n📱 Access from other devices on your network:")
        print(f"   http://{local_ip}:{args.port}")
    
    print("\nPress Ctrl+C to stop")
    print("="*60 + "\n")
    
    app.run(host=args.host, port=args.port, debug=False)
