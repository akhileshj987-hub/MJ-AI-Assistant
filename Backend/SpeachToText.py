from pathlib import Path
import time

import mtranslate as mt
import speech_recognition as sr
from dotenv import dotenv_values

BASE_DIR = Path(__file__).resolve().parent.parent
TEMP_DIR = BASE_DIR / "Frontend" / "Files"
TEMP_DIR.mkdir(parents=True, exist_ok=True)

env_vars = dotenv_values(BASE_DIR / ".env")
InputLanguage = env_vars.get("InputLanguage", "en-US")


def SetAssistanceStatus(status):
    status_file = TEMP_DIR / "Status.data"
    for _ in range(5):
        try:
            status_file.write_text(status, encoding="utf-8")
            return
        except PermissionError:
            time.sleep(0.03)


def QueryModifier(query):
    query = query.lower().strip()

    if not query:
        return ""

    questions = ["how", "what", "who", "where", "when", "why", "which"]
    is_question = any(query.startswith(word) for word in questions)

    if query[-1] in ".?!":
        query = query[:-1]

    query += "?" if is_question else "."
    return query.capitalize()


def UniversalTranslator(text):
    return mt.translate(text, "en", "auto").capitalize()


def SpeechRecognition():
    recognizer = sr.Recognizer()
    recognizer.dynamic_energy_threshold = True
    recognizer.pause_threshold = 0.8
    recognizer.non_speaking_duration = 0.4
    language = InputLanguage if "-" in InputLanguage else f"{InputLanguage}-US"

    with sr.Microphone() as source:
        SetAssistanceStatus("Adjusting microphone...")
        recognizer.adjust_for_ambient_noise(source, duration=0.6)

        SetAssistanceStatus("Listening...")
        try:
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=7)
        except sr.WaitTimeoutError:
            SetAssistanceStatus("Available...")
            return ""

    SetAssistanceStatus("Recognizing...")

    try:
        text = recognizer.recognize_google(audio, language=language)
    except sr.UnknownValueError:
        SetAssistanceStatus("Could not understand.")
        return ""
    except sr.RequestError:
        SetAssistanceStatus("Speech service error.")
        return ""

    if not InputLanguage.lower().startswith("en"):
        text = UniversalTranslator(text)

    return QueryModifier(text)


if __name__ == "__main__":
    print("Speak after Listening...")
    while True:
        result = SpeechRecognition()
        if result:
            print(result)
