from googlesearch import search
from groq import Groq
from json import load, dump
import datetime
from dotenv import dotenv_values
import os


env_vars = dotenv_values(".env")

Username = env_vars.get("Username",)
Assistantname = env_vars.get("Assistantname",)
GroqAPIKey = env_vars.get("GroqAPIKey")


client = Groq(api_key=GroqAPIKey)

# ==========================
# File Setup
# ==========================

CHAT_FILE = r"Data\ChatLog.json"

os.makedirs("Data", exist_ok=True)

# Create file if missing or empty
if not os.path.exists(CHAT_FILE) or os.path.getsize(CHAT_FILE) == 0:
    with open(CHAT_FILE, "w") as f:
        dump([], f)


# ==========================
# System Prompt
# ==========================

System = f"""
You are {Assistantname}.

Talk like a smart personal assistant.

Rules:
- Talk conversationally.
- Sound like you are speaking directly to the user.
- Keep answers medium length.
- Use "boss" naturally (not every sentence).
- Avoid robotic or Wikipedia style.
- Avoid bullet points unless asked.
- Explain in simple language.
- If search results exist, use them.
- If search results are empty, answer from your own knowledge.
- Do not say:
"I don't have access"
"I cannot find information"
unless truly necessary.

Examples:

User: who is elvish yadav
Assistant:
Elvish Yadav is an Indian YouTuber and content creator, boss. He became widely popular for comedy videos and later won Bigg Boss OTT 2. His style is mostly comedy and entertainment.

User: what is time
Assistant:
Current time is 11:30 PM, boss.

User: tell me about tesla
Assistant:
Tesla is an electric vehicle company founded by Elon Musk and focuses on EVs and clean energy, boss.
"""

# ==========================
# Google Search
# ==========================


from googlesearch import search


def GoogleSearch(query):

    try:

        results = list(
            search(
                query,
                advanced=True,
                num_results=5
            )
        )

        # If search gives nothing
        if not results:

            return (
                "No live search results found. "
                "Answer using your own knowledge."
            )

        answer = (
            f"Real-Time Search Results "
            f"for '{query}':\n\n"
        )

        count = 0

        for r in results:

            title = (
                r.title
                if hasattr(r, "title")
                else ""
            )

            desc = (
                r.description
                if hasattr(r, "description")
                else ""
            )

            answer += (
                f"{count+1}.\n"
                f"Title: {title}\n"
                f"Description: {desc}\n\n"
            )

            count += 1

        return answer

    except Exception as e:

        return (
            "Search failed. "
            "Answer using general knowledge.\n"
            f"{str(e)}"
        )

# ==========================
# Clean Output
# ==========================


def AnswerModifier(answer):
    lines = answer.split("\n")

    non_empty = [
        line
        for line in lines
        if line.strip()
    ]
    return "\n".join(non_empty)


# ==========================
# Initial Messages
# ==========================

SystemChatBot = [
    {
        "role": "system",
        "content": System
    },
    {
        "role": "user",
        "content": "Hi"
    },
    {
        "role": "assistant",
        "content": "Hello, how can I help you?"
    }
]


# ==========================
# Date Time Information
# ==========================


def Information():

    data = ""

    current_date_time = datetime.datetime.now()

    day = current_date_time.strftime("%A")
    date = current_date_time.strftime("%d")
    month = current_date_time.strftime("%B")
    year = current_date_time.strftime("%Y")

    hour = current_date_time.strftime("%I")
    minute = current_date_time.strftime("%M")
    second = current_date_time.strftime("%S")
    am_pm = current_date_time.strftime("%p")

    data += "Use This Real-time Information if needed:\n"
    data += f"Day: {day}\n"
    data += f"Date: {date}\n"
    data += f"Month: {month}\n"
    data += f"Year: {year}\n"
    data += f"Time: {hour}:{minute}:{second} {am_pm}\n"

    return data


# ==========================
# Safe JSON Loader
# ==========================


def LoadChat():

    try:
        with open(CHAT_FILE, "r") as f:
            return load(f)

    except Exception:

        with open(CHAT_FILE, "w") as f:
            dump([], f)

        return []


# ==========================
# Save Chat
# ==========================


def SaveChat(messages):

    with open(CHAT_FILE, "w") as f:
        dump(
            messages,
            f,
            indent=4
        )


# ==========================
# Main Engine
# ==========================


def RealtimeSearchEngine(prompt):

    global SystemChatBot

    messages = LoadChat()

    messages.append(
        {
            "role": "user",
            "content": prompt
        }
    )

    search_data = GoogleSearch(prompt)

    SystemChatBot.append(
        {
            "role": "system",
            "content": search_data
        }
    )

    try:

        completion = client.chat.completions.create(

            model="llama-3.3-70b-versatile",

            messages=
            SystemChatBot
            + [
                {
                    "role": "system",
                    "content": Information()
                }
            ]
            + messages,

            temperature=0.7,

            max_tokens=2048,

            top_p=1,

            stream=True
        )

        Answer = ""

        for chunk in completion:

            content = (
                chunk
                .choices[0]
                .delta
                .content
            )

            if content:
                Answer += content

        Answer = (
            Answer
            .strip()
            .replace("</s>", "")
        )

    except Exception as e:

        Answer = (
            f"Error generating response:\n{str(e)}"
        )

    messages.append(
        {
            "role": "assistant",
            "content": Answer
        }
    )

    SaveChat(messages)

    SystemChatBot.pop()

    return AnswerModifier(Answer)


# ==========================
# Run
# ==========================

if __name__ == "__main__":

    while True:

        prompt = input("\nEnter your query: ")

        if prompt.lower() == "exit":
            break

        print(
            "\n"
            + RealtimeSearchEngine(prompt)
        )