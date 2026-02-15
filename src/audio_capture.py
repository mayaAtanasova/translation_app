"""
Audio capture module for microphone input
Handles device selection and audio streaming
"""

import pyaudio
import struct
import sys
import os

# Add parent directory to path to import config
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import settings


class AudioCapture:
    """Manages audio input from microphone"""
    
    def __init__(self, device_index=None):
        """
        Initialize audio capture
        
        Args:
            device_index: Specific audio device to use (None = default)
        """
        self.audio = pyaudio.PyAudio()
        self.device_index = device_index
        self.stream = None
        
        # Audio format settings
        self.sample_rate = settings.SAMPLE_RATE
        self.chunk_size = int(settings.SAMPLE_RATE * settings.CHUNK_DURATION_MS / 1000)
        self.channels = settings.CHANNELS
        self.format = pyaudio.paInt16
        
    def list_devices(self):
        """
        List all available audio input devices
        
        Returns:
            List of tuples: (index, name, channels)
        """
        devices = []
        info = self.audio.get_host_api_info_by_index(0)
        num_devices = info.get('deviceCount')
        
        for i in range(num_devices):
            device_info = self.audio.get_device_info_by_host_api_device_index(0, i)
            
            # Only include input devices
            if device_info.get('maxInputChannels') > 0:
                devices.append({
                    'index': i,
                    'name': device_info.get('name'),
                    'channels': device_info.get('maxInputChannels'),
                    'sample_rate': int(device_info.get('defaultSampleRate'))
                })
        
        return devices
    
    def print_devices(self):
        """Print all available input devices"""
        devices = self.list_devices()
        print("\n" + "="*60)
        print("Available Audio Input Devices:")
        print("="*60)
        
        for device in devices:
            print(f"[{device['index']}] {device['name']}")
            print(f"    Channels: {device['channels']}, Sample Rate: {device['sample_rate']} Hz")
        
        print("="*60 + "\n")
        return devices
    
    def select_device_interactive(self):
        """
        Interactively select an audio device
        
        Returns:
            Selected device index
        """
        devices = self.print_devices()
        
        while True:
            try:
                choice = input("Select device index (or press Enter for default): ").strip()
                
                if choice == "":
                    print("Using default microphone")
                    return None
                
                device_index = int(choice)
                
                # Validate device exists
                if any(d['index'] == device_index for d in devices):
                    selected = next(d for d in devices if d['index'] == device_index)
                    print(f"Selected: {selected['name']}")
                    return device_index
                else:
                    print(f"Invalid device index: {device_index}")
                    
            except ValueError:
                print("Please enter a valid number")
    
    def start_stream(self):
        """Start capturing audio from microphone"""
        try:
            self.stream = self.audio.open(
                format=self.format,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                input_device_index=self.device_index,
                frames_per_buffer=self.chunk_size
            )
            print(f"✓ Audio stream started (Sample Rate: {self.sample_rate} Hz)")
            return True
            
        except Exception as e:
            print(f"✗ Failed to start audio stream: {e}")
            return False
    
    def read_chunk(self):
        """
        Read one audio chunk from the stream
        
        Returns:
            bytes: Raw audio data
        """
        if not self.stream:
            raise RuntimeError("Audio stream not started")
        
        try:
            data = self.stream.read(self.chunk_size, exception_on_overflow=False)
            return data
        except Exception as e:
            print(f"Error reading audio chunk: {e}")
            return None
    
    def generator(self):
        """
        Generate audio chunks continuously
        
        Yields:
            bytes: Audio data chunks
        """
        while True:
            chunk = self.read_chunk()
            if chunk:
                yield chunk
            else:
                break
    
    def stop_stream(self):
        """Stop the audio stream"""
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None
            print("✓ Audio stream stopped")
    
    def cleanup(self):
        """Clean up resources"""
        self.stop_stream()
        self.audio.terminate()
        print("✓ Audio resources cleaned up")
    
    def __enter__(self):
        """Context manager entry"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.cleanup()


def test_audio_capture():
    """Test audio capture functionality"""
    print("\n" + "="*60)
    print("Testing Audio Capture")
    print("="*60)
    
    with AudioCapture() as capture:
        devices = capture.print_devices()
        
        if devices:
            print(f"\nFound {len(devices)} input device(s)")
            print("Testing default microphone for 3 seconds...")
            
            if capture.start_stream():
                import time
                start_time = time.time()
                chunks_captured = 0
                
                while time.time() - start_time < 3:
                    chunk = capture.read_chunk()
                    if chunk:
                        chunks_captured += 1
                
                print(f"✓ Captured {chunks_captured} audio chunks")
        else:
            print("✗ No input devices found")


if __name__ == "__main__":
    test_audio_capture()
