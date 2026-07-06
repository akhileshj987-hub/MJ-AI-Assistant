import cohere
import re
from dotenv import dotenv_values
from rich import print


# =========================
# Load API Key
# =========================

env_vars = dotenv_values(".env")

COHERE_API_KEY = env_vars.get("CoheraAPIKey")

if not COHERE_API_KEY:
    raise Exception("CoheraAPIKey missing in .env")


# =========================
# Create Client
# =========================

co = cohere.Client(COHERE_API_KEY)


# =========================
# Valid Functions
# =========================
# defined a list as a funcs
funcs = [
    "exit",
    "general",
    "realtime",
    "open",
    "close",
    "play",
    "generate image",
    "system",
    "content",
    "google search",
    "youtube search",
    "reminder"
]

command_prefixes = [
    "open",
    "close",
    "play",
    "generate image",
    "system",
    "content",
    "google search",
    "youtube search",
]

content_starts = [
    "write",
    "type",
    "create",
    "make",
    "draft",
]


def LocalDecision(prompt):
    query = prompt.lower().strip().strip(".?!")

    if not query:
        return ["general"]

    if query in ["exit", "quit", "bye", "goodbye", "stop"]:
        return ["exit"]

    def clean_song_name(song):
        song = song.strip(" ,.-?!")
        song = re.sub(r"^(song|music|video)\s+", "", song)
        song = re.sub(r"\s+(on|in)\s+youtube$", "", song).strip()
        return song

    youtube_play_patterns = [
        r"^(?:open\s+)?youtube\s+(?:and\s+)?play\s+(.+)$",
        r"^open\s+youtube\s+(?:and\s+)?(?:start\s+)?(?:playing|play)\s+(.+)$",
        r"^play\s+(.+?)\s+(?:on|in)\s+youtube$",
        r"^(?:can\s+you\s+|please\s+|kindly\s+)?play\s+(.+)$",
    ]
    for pattern in youtube_play_patterns:
        match = re.search(pattern, query)
        if match:
            song = clean_song_name(match.group(1))
            if song:
                return [f"play {song}"]

    image_phrases = [
        "generate image of",
        "generate an image of",
        "generate a image of",
        "create image of",
        "create an image of",
        "make image of",
        "make an image of",
        "generate image",
        "generate an image",
        "generate a image",
        "create image",
        "create an image",
        "make image",
        "make an image",
        "draw",
    ]
    for phrase in image_phrases:
        if query.startswith(phrase):
            prompt = query.removeprefix(phrase).strip()
            return [f"generate image {prompt}"]

    content_markers = ["write", "type", "letter", "application", "email", "note"]
    has_content_marker = any(re.search(rf"\b{re.escape(marker)}\b", query) for marker in content_markers)
    if ("notepad" in query or "note pad" in query) and has_content_marker:
        for marker in content_markers:
            match = re.search(rf"\b{re.escape(marker)}\b", query)
            if match:
                content = query[match.start():].strip()
                if content.startswith("write me "):
                    content = content.removeprefix("write me ").strip()
                return [f"content {content}"]
        return [f"content {query}"]

    if query.startswith(("write in notepad ", "write on notepad ", "type in notepad ", "type on notepad ")):
        content = query.split("notepad", 1)[1].strip()
        return [f"content {content}"]

    for prefix in command_prefixes:
        if query.startswith(prefix + " "):
            return [query]

    if query.startswith("search google for "):
        return [f"google search {query.removeprefix('search google for ').strip()}"]

    if query.startswith("search youtube for "):
        return [f"youtube search {query.removeprefix('search youtube for ').strip()}"]

    if query.startswith("search for "):
        return [f"google search {query.removeprefix('search for ').strip()}"]

    if query.startswith("write me "):
        return [f"content {query.removeprefix('write me ').strip()}"]

    if query.startswith("write "):
        return [f"content {query.removeprefix('write ').strip()}"]

    for prefix in content_starts:
        if query.startswith(prefix + " ") and any(word in query for word in ["letter", "application", "email", "essay", "note", "notepad"]):
            return [f"content {query.removeprefix(prefix).strip()}"]

    return None


# =========================
# YOUR PREAMBLE
# =========================

#Define the preamble that guides the AI model on how to categorize queries. 
preamble = """
You are a very accurate Decision-Making Model, which decides what kind of a query is given to you.
You will decide whether a query is a 'general' query, a 'realtime' query, or is asking to perform any task or automation like 'open facebook, instagram', 'can you write a application and open it in notepad'
*** Do not answer any query, just decide what kind of query is given to you. ***
-> Respond with 'general ( query )' if a query can be answered by a llm model (conversational ai chatbot) and doesn't require any up to date information like if the query is 'who was akbar?' respond with 'general who was akbar?', if the query is 'how can i study more effectively?' respond with 'general how can i study more effectively?', if the query is 'can you help me with this math problem?' respond with 'general can you help me with this math problem?', if the query is 'Thanks, i really liked it.' respond with 'general thanks, i really liked it.' , if the query is 'what is python programming language?' respond with 'general what is python programming language?', etc. Respond with 'general (query)' if a query doesn't have a proper noun or is incomplete like if the query is 'who is he?' respond with 'general who is he?', if the query is 'what's his networth?' respond with 'general what's his networth?', if the query is 'tell me more about him.' respond with 'general tell me more about him.', and so on even if it require up-to-date information to answer. Respond with 'general (query)' if the query is asking about time, day, date, month, year, etc like if the query is 'what's the time?' respond with 'general what's the time?'.
-> Respond with 'realtime ( query )' if a query can not be answered by a llm model (because they don't have realtime data) and requires up to date information like if the query is 'who is indian prime minister' respond with 'realtime who is indian prime minister', if the query is 'tell me about facebook's recent update.' respond with 'realtime tell me about facebook's recent update.', if the query is 'tell me news about coronavirus.' respond with 'realtime tell me news about coronavirus.', etc and if the query is asking about any individual or thing like if the query is 'who is akshay kumar' respond with 'realtime who is akshay kumar', if the query is 'what is today's news?' respond with 'realtime what is today's news?', if the query is 'what is today's headline?' respond with 'realtime what is today's headline?', etc.
-> Respond with 'open (application name or website name)' if a query is asking to open any application like 'open facebook', 'open telegram', etc. but if the query is asking to open multiple applications, respond with 'open 1st application name, open 2nd application name' and so on.
-> Respond with 'close (application name)' if a query is asking to close any application like 'close notepad', 'close facebook', etc. but if the query is asking to close multiple applications or websites, respond with 'close 1st application name, close 2nd application name' and so on.
-> Respond with 'play (song name)' if a query is asking to play any song like 'play afsanay by ys', 'play let her go', etc. but if the query is asking to play multiple songs, respond with 'play 1st song name, play 2nd song name' and so on.
-> Respond with 'generate image (image prompt)' if a query is requesting to generate a image with given prompt like 'generate image of a lion', 'generate image of a cat', etc. but if the query is asking to generate multiple images, respond with 'generate image 1st image prompt, generate image 2nd image prompt' and so on.
-> Respond with 'reminder (datetime with message)' if a query is requesting to set a reminder like 'set a reminder at 9:00pm on 25th june for my business meeting.' respond with 'reminder 9:00pm 25th june business meeting'.
-> Respond with 'system (task name)' if a query is asking to mute, unmute, volume up, volume down , etc. but if the query is asking to do multiple tasks, respond with 'system 1st task, system 2nd task', etc.
-> Respond with 'content (topic)' if a query is asking to write any type of content like application, codes, emails or anything else about a specific topic but if the query is asking to write multiple types of content, respond with 'content 1st topic, content 2nd topic' and so on.
-> Respond with 'google search (topic)' if a query is asking to search a specific topic on google but if the query is asking to search multiple topics on google, respond with 'google search 1st topic, google search 2nd topic' and so on.
-> Respond with 'youtube search (topic)' if a query is asking to search a specific topic on youtube but if the query is asking to search multiple topics on youtube, respond with 'youtube search 1st topic, youtube search 2nd topic' and so on.
*** If the query is asking to perform multiple tasks like 'open facebook, telegram and close whatsapp' respond with 'open facebook, open telegram, close whatsapp' ***
*** If the user is saying goodbye or wants to end the conversation like 'bye jarvis.' respond with 'exit'.***
*** Respond with 'general (query)' if you can't decide the kind of query or if a query is asking to perform a task which is not mentioned above. ***
"""

# =========================
# YOUR CHAT HISTORY
# =========================

chatHistory = [
    {"role": "User", "message": "how are you"},
    {"role": "Chatbot", "message": "general how are you?"},

    {"role": "User", "message": "do you like pizza?"},
    {"role": "Chatbot", "message": "general do you like pizza?"},

    {"role": "User", "message": "open chrome and tell me about mahatma gandhi"},
    {"role": "Chatbot", "message": "open chrome, general tell me about mahatma gandhi"},

    {"role": "User", "message": "open chrome and firefox"},
    {"role": "Chatbot", "message": "open chrome, open firefox"},

    {
        "role": "User",
        "message": "what is today's date and remind me that i have dancing performance on 5th aug at 11pm"
    },

    {
        "role": "Chatbot",
        "message": "general what is today's date, reminder 11pm 5th aug dancing performance"
    },

    {"role": "User", "message": "chat with me"},
    {"role": "Chatbot", "message": "general chat with me"}
]


# =========================
# Main Function
# =========================

def FirstLayerDMM(prompt):

    try:
        local_decision = LocalDecision(prompt)
        if local_decision:
            return local_decision

        response = co.chat(
            model="command-a-03-2025",
            message=prompt,
            preamble=preamble,
            temperature=0.3,
            chat_history=chatHistory
        )

        result = response.text.lower().strip()

        temp = []

        parts = result.split(",")

        for task in parts:

            task = task.strip()

            for func in funcs:

                if task.startswith(func):

                    temp.append(task)

                    break

        if len(temp) == 0:

            temp.append(
                f"general {prompt}"
            )

        return temp

    except Exception as e:

        return [str(e)]


# =========================
# RUN
# =========================

if __name__ == "__main__":

    while True:

        user = input(">>> ")

        if user.lower() == "exit":

            print("Goodbye")

            break

        print(
            FirstLayerDMM(user)
        )
