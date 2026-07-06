import asyncio
import random
import re
import subprocess
import threading
import time
from pathlib import Path

import edge_tts
import speech_recognition as sr
from dotenv import dotenv_values

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "Data"
ENV_FILE = BASE_DIR / ".env"

env_vars = dotenv_values(ENV_FILE)
AssistantVoice = (env_vars.get("AssistantVoice") or "en-US-JennyNeural").strip()
if AssistantVoice.lower() != "en-us-jennyneural":
    AssistantVoice = "en-US-JennyNeural"

STOP_WORDS = ("stop", "stop it", "shut up", "quiet", "enough")


def _clean_for_voice(text):
    text = str(text or "").strip()
    text = re.sub(r"\s+", " ", text)
    return text


async def TextToAudioFile(text):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    file_path = DATA_DIR / "speech.mp3"
    if file_path.exists():
        try:
            file_path.unlink()
        except PermissionError:
            pass

    communicate = edge_tts.Communicate(text, AssistantVoice, pitch="+5Hz", rate="+13%")
    await communicate.save(str(file_path))
    return file_path


def _listen_for_stop(stop_event):
    recognizer = sr.Recognizer()
    recognizer.dynamic_energy_threshold = True
    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.2)
            while not stop_event.is_set():
                try:
                    audio = recognizer.listen(source, timeout=0.25, phrase_time_limit=1.5)
                    heard = recognizer.recognize_google(audio, language="en-US").lower()
                    if any(word in heard for word in STOP_WORDS):
                        stop_event.set()
                        return
                except (sr.WaitTimeoutError, sr.UnknownValueError):
                    continue
                except Exception:
                    return
    except Exception:
        return


def play_audio(file_path):
    ps_command = f"""
Add-Type -AssemblyName PresentationCore
$player = New-Object System.Windows.Media.MediaPlayer
$player.Open([Uri]'{file_path.as_uri()}')
$player.Volume = 1
$player.Play()
while ($player.NaturalDuration.HasTimeSpan -eq $false) {{ Start-Sleep -Milliseconds 50 }}
$duration = $player.NaturalDuration.TimeSpan.TotalMilliseconds
Start-Sleep -Milliseconds ([int]$duration + 300)
$player.Stop()
$player.Close()
"""
    stop_event = threading.Event()
    listener = threading.Thread(target=_listen_for_stop, args=(stop_event,), daemon=True)
    listener.start()

    process = subprocess.Popen(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_command],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    started = time.time()
    while process.poll() is None:
        if stop_event.is_set():
            process.terminate()
            try:
                process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                process.kill()
            return False
        if time.time() - started > 60:
            process.kill()
            return False
        time.sleep(0.08)
    stop_event.set()
    return True


def TTS(text, func=lambda r=None: True):
    text = _clean_for_voice(text)
    if not text:
        return False

    try:
        file_path = asyncio.run(TextToAudioFile(text))
        return play_audio(file_path)
    except Exception as e:
        print(f"Error in TTS: {e}")
        return False


def TextToSpeach(Text, func=lambda r=None: True):
    Text = _clean_for_voice(Text)

    responses = [
        "The rest of the result has been printed to the chat screen, kindly check it out sir.",
        "The rest of the text is now on the chat screen, sir, please check it.",
        "You can see the rest of the text on the chat screen, sir.",
        "The remaining part of the text is now on the chat screen, sir.",
        "The rest of the answer is now on the chat screen, sir.",
    ]

    sentences = Text.split(".")
    if len(sentences) > 4 and len(Text) >= 250:
        spoken_text = " ".join(sentences[:2]).strip() + ". " + random.choice(responses)
        return TTS(spoken_text, func)

    return TTS(Text, func)


if __name__ == "__main__":
    TextToSpeach("Hello boss, this is Jenny voice.")
