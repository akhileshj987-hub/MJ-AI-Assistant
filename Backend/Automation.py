import asyncio
import os
import subprocess
import webbrowser
import shutil
import winreg
from pathlib import Path
import re
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "Data"

APP_ALIASES = {
    "chrome": "chrome.exe",
    "google chrome": "chrome.exe",
    "edge": "msedge.exe",
    "microsoft edge": "msedge.exe",
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "calc": "calc.exe",
    "cmd": "cmd.exe",
    "command prompt": "cmd.exe",
    "powershell": "powershell.exe",
    "paint": "mspaint.exe",
    "wordpad": "write.exe",
}

SYSTEM_COMMANDS = {
    "mute": ["nircmd.exe", "mutesysvolume", "1"],
    "unmute": ["nircmd.exe", "mutesysvolume", "0"],
    "volume up": ["powershell", "-Command", "(New-Object -ComObject WScript.Shell).SendKeys([char]175)"],
    "volume down": ["powershell", "-Command", "(New-Object -ComObject WScript.Shell).SendKeys([char]174)"],
}

WEBSITE_ALIASES = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "gmail": "https://mail.google.com",
    "facebook": "https://www.facebook.com",
    "instagram": "https://www.instagram.com",
    "whatsapp web": "https://web.whatsapp.com",
}


def clean_task(task, prefix):
    return task.removeprefix(prefix).strip().strip(".?!")


def song_from_youtube_open_command(task):
    task = task.strip().lower()
    patterns = [
        r"^open\s+youtube\s+(?:and\s+)?(?:start\s+)?(?:playing|play)\s+(.+)$",
        r"^youtube\s+(?:and\s+)?(?:start\s+)?(?:playing|play)\s+(.+)$",
        r"^play\s+(.+?)\s+(?:on|in)\s+youtube$",
    ]
    for pattern in patterns:
        match = re.search(pattern, task)
        if match:
            song = match.group(1).strip(" ,.-?!")
            song = re.sub(r"^(song|music|video)\s+", "", song).strip()
            if song:
                return song
    return None


def app_path_from_registry(exe_name):
    subkey = fr"Software\Microsoft\Windows\CurrentVersion\App Paths\{exe_name}"
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(root, subkey) as key:
                value, _ = winreg.QueryValueEx(key, "")
                if value and Path(value).exists():
                    return value
        except OSError:
            pass
    return None


def resolve_app_command(app_name):
    command = APP_ALIASES.get(app_name, app_name)
    exe_name = command if command.endswith(".exe") else f"{command}.exe"

    found = shutil.which(command) or shutil.which(exe_name)
    if found:
        return found

    registry_path = app_path_from_registry(exe_name)
    if registry_path:
        return registry_path

    known_paths = [
        Path(os.environ.get("ProgramFiles", "")) / "Google" / "Chrome" / "Application" / "chrome.exe",
        Path(os.environ.get("ProgramFiles(x86)", "")) / "Google" / "Chrome" / "Application" / "chrome.exe",
        Path(os.environ.get("LocalAppData", "")) / "Google" / "Chrome" / "Application" / "chrome.exe",
        Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        Path(os.environ.get("ProgramFiles", "")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
    ]
    for path in known_paths:
        if path.exists() and path.name.lower() == exe_name.lower():
            return str(path)

    return command


def open_app_or_site(name):
    name = name.strip().lower()
    if not name:
        return False

    if name in WEBSITE_ALIASES:
        webbrowser.open(WEBSITE_ALIASES[name])
        return True

    if "." in name or name.startswith(("http://", "https://")):
        url = name if name.startswith(("http://", "https://")) else f"https://{name}"
        webbrowser.open(url)
        return True

    command = resolve_app_command(name)
    try:
        subprocess.Popen([command], shell=False)
        return True
    except Exception:
        try:
            os.startfile(command)
            return True
        except Exception:
            webbrowser.open(f"https://www.google.com/search?q={name.replace(' ', '+')}")
            return False


def close_app(name):
    name = name.strip().lower()
    if not name:
        return

    process = APP_ALIASES.get(name, name)
    if not process.endswith(".exe"):
        process = f"{process}.exe"

    subprocess.run(["taskkill", "/f", "/im", process], capture_output=True, text=True)


def first_youtube_video_url(query):
    search_url = f"https://www.youtube.com/results?search_query={quote_plus(query)}"
    request = Request(search_url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=5) as response:
        html = response.read().decode("utf-8", errors="ignore")

    match = re.search(r'"videoId":"([^"]{11})"', html) or re.search(r"watch\?v=([^&\"']{11})", html)
    if match:
        return f"https://www.youtube.com/watch?v={match.group(1)}&autoplay=1"
    return None


def play_on_youtube(query):
    if query:
        try:
            video_url = first_youtube_video_url(query)
            if video_url:
                webbrowser.open(video_url)
                return
        except Exception:
            pass

        try:
            import pywhatkit

            pywhatkit.playonyt(query, open_video=True)
        except Exception:
            webbrowser.open(f"https://www.youtube.com/results?search_query={quote_plus(query)}")


def google_search(query):
    if query:
        webbrowser.open(f"https://www.google.com/search?q={quote_plus(query)}")


def youtube_search(query):
    if query:
        webbrowser.open(f"https://www.youtube.com/results?search_query={quote_plus(query)}")


def fallback_content(topic):
    lower = topic.lower()
    topic = re.sub(r"\b(in|on)\s+note\s*pad\b", "", topic, flags=re.IGNORECASE).strip()
    topic = re.sub(r"\b(in|on)\s+notepad\b", "", topic, flags=re.IGNORECASE).strip()

    for prefix in ("write ", "type "):
        if lower.startswith(prefix):
            text = topic[len(prefix):].strip()
            if text:
                return text[0].upper() + text[1:] + "\n"

    if "letter" in lower or "application" in lower or "leave" in lower:
        reason = "fever" if "fever" in lower else "personal reasons"
        return (
            "To,\n"
            "The Concerned Authority,\n\n"
            "Subject: Leave application\n\n"
            "Respected Sir/Madam,\n\n"
            f"I am writing to request leave due to {reason}. I am unable to attend my regular duties and need time to recover. "
            "Kindly grant me leave for the required period.\n\n"
            "I will be grateful for your understanding.\n\n"
            "Yours sincerely,\n"
            "Akhilesh\n"
        )
    if "email" in lower:
        return (
            "Subject: Request\n\n"
            "Dear Sir/Madam,\n\n"
            "I hope you are doing well. I am writing to make a polite request regarding the matter mentioned. "
            "Please let me know if any further information is required.\n\n"
            "Thank you.\n\n"
            "Regards,\n"
            "Akhilesh\n"
        )
    return f"{topic.capitalize()}\n\nThis is a clean draft about {topic}. You can edit it as needed.\n"


def write_content(topic):
    topic = topic.strip()
    if not topic:
        topic = "a short letter"

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    file_path = DATA_DIR / "generated_content.txt"

    topic = re.sub(r"\b(in|on)\s+note\s*pad\b", "", topic, flags=re.IGNORECASE).strip()
    topic = re.sub(r"\b(in|on)\s+notepad\b", "", topic, flags=re.IGNORECASE).strip()
    lower = topic.lower()
    if lower.startswith(("write ", "type ")) or any(word in lower for word in ["letter", "application", "leave", "email", "note"]):
        content = fallback_content(topic)
        file_path.write_text(content, encoding="utf-8")
        subprocess.Popen(["notepad.exe", str(file_path)], shell=False)
        return True

    from Backend.Chatbot import ChatBot

    prompt = (
        "Write the requested content fully and cleanly. "
        "Do not mention that you are an AI. Request: "
        f"{topic}"
    )
    content = ChatBot(prompt)
    if not content or "encountered an error" in content.lower():
        content = fallback_content(topic)
    file_path.write_text(content, encoding="utf-8")
    subprocess.Popen(["notepad.exe", str(file_path)], shell=False)
    return True


def system_task(command):
    command = command.strip().lower()
    for key, action in SYSTEM_COMMANDS.items():
        if key in command:
            try:
                subprocess.Popen(action, shell=False)
            except FileNotFoundError:
                pass
            return


async def run_one(task):
    task = task.strip()
    youtube_song = song_from_youtube_open_command(task)
    if youtube_song:
        await asyncio.to_thread(play_on_youtube, youtube_song)
        return

    if task.startswith("open "):
        await asyncio.to_thread(open_app_or_site, clean_task(task, "open"))
    elif task.startswith("close "):
        await asyncio.to_thread(close_app, clean_task(task, "close"))
    elif task.startswith("play "):
        await asyncio.to_thread(play_on_youtube, clean_task(task, "play"))
    elif task.startswith("google search "):
        await asyncio.to_thread(google_search, clean_task(task, "google search"))
    elif task.startswith("youtube search "):
        await asyncio.to_thread(youtube_search, clean_task(task, "youtube search"))
    elif task.startswith("content "):
        await asyncio.to_thread(write_content, clean_task(task, "content"))
    elif task.startswith("system "):
        await asyncio.to_thread(system_task, clean_task(task, "system"))


async def Automation(commands):
    await asyncio.gather(*(run_one(command) for command in commands))
    return True
