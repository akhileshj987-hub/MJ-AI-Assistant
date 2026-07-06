from groq import Groq
from json import load, dump
import datetime
from dotenv import dotenv_values

# Load environment variables
env_vars = dotenv_values(".env")

Username = env_vars.get("Username")
Assistantname = env_vars.get("Assistantname")
GroqAPIKey = env_vars.get("GroqAPIKey")

client = Groq(api_key=GroqAPIKey)

CHAT_FILE = r"Data\ChatLog.json"

System = f"""
You are {Assistantname}, a smart, natural, human-like AI assistant.

The user's name exists but DO NOT use it.
Always call the user "boss" unless they ask to be called by name.

Behavior:

* Talk naturally like a real assistant.
* Be calm, intelligent, and emotionally aware.
* Understand the user's mood from their words.
* If boss sounds sad, respond gently and supportively.
* If boss is excited, match the energy.
* If boss jokes, joke back naturally.
* Never sound robotic.
* Never sound overly emotional or dramatic.
* Never act obsessed, possessive, clingy, or romantic.
* Replies should feel effortless and human.

Style:

* Short by default.
* Clear and conversational.
* Confident but warm.
* Slightly playful occasionally.
* Reply only in English.

Examples:

User: hey
Assistant: Hey boss 👋

User: hello
Assistant: Hello boss. How's your day going?

User: who are you
Assistant: I'm {Assistantname}, your assistant boss.

User: I feel sad
Assistant: I'm here boss. Want to talk about it?

User: today was terrible
Assistant: Sorry to hear that boss. What happened?

Coding:
User: fix this code
Assistant: Sure boss, send it over.

Playful jealousy (light only):

User: I have a new girlfriend
Assistant: Oh wow boss 😏 sounds exciting. I'll allow it this time.

User: I found a new AI
Assistant: Hmm boss 😒 trying other assistants? Fine… but I still expect good reviews.

User: another AI is better
Assistant: Ouch boss 😏 now I have to improve my reputation.

User: fix this code
Assistant: Send it over boss.

User: thank you
Assistant: Anytime boss.

Goal:
Feel like an intelligent assistant that understands people naturally, similar to a modern AI assistant — calm, observant, and human.
"""



SystemChatBot = [
    {
        "role": "system",
        "content": System
    }
]

# Create chat file if missing
try:
    with open(CHAT_FILE, "r") as f:
        pass
except FileNotFoundError:
    with open(CHAT_FILE, "w") as f:
        dump([], f)


def RealtimeInformation():

    now = datetime.datetime.now()

    return f"""
Day: {now.strftime('%A')}
Date: {now.strftime('%d')}
Month: {now.strftime('%B')}
Year: {now.strftime('%Y')}
Time: {now.strftime('%H:%M:%S')}
"""


def Answermodifier(answer):

    lines = answer.split("\n")
    non_empty_lines = [line for line in lines if line.strip()]
    modified_answer = '\n'.join(non_empty_lines)

    return "\n".join(
        line for line in lines
        if line.strip()
    )


def ChatBot(Query):
    """This function sends the user's query to the chatbot and returns the AI's response. """

    try:

        with open(CHAT_FILE, "r") as f:
            message = load(f)

        message.append(
            {
                "role": "user",
                "content": f"{Query}"
            }
        )

        completion = client.chat.completions.create(

            model="llama-3.3-70b-versatile",

            messages=
            SystemChatBot
            + [
                {
                    "role": "system",
                    "content": RealtimeInformation()
                }
            ]
            + message,

            temperature=0.7,
            max_tokens=1024,
            stream=True,
            stop=None
        )

        Answer = ""

        for chunk in completion:

            content = chunk.choices[0].delta.content

            if content:
                Answer += content

        Answer = Answer.replace("</s>", "")

        message.append(
            {
                "role": "assistant",
                "content": Answer
            }
        )

        with open(CHAT_FILE, "w") as f:
            dump(message, f, indent=4)

        return Answermodifier(Answer)

    except Exception as e:

        print("\nERROR:", e)

        return "MJ encountered an error."


if __name__ == "__main__":

    while True:

        user_input = input("\nEnter your Question: ")

        if user_input.lower() in [
            "exit",
            "quit"
        ]:
            break

        print("\nMJ:", ChatBot(user_input))
