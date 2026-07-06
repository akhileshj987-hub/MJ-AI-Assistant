from pathlib import Path
import os
import sys

BASE_DIR = Path(__file__).resolve().parent
os.chdir(BASE_DIR)
sys.path.insert(0, str(BASE_DIR))

from Frontend.GUI import (
    GraphicalUserInterface,
    SetAssistantStaus,
    ShowTextToScreen,
    TempDirectoryPath,
    SetMicrophoneStatus,
    AnswerModifier,
    QueryModifier,
    GetMicrophoneStatus,
    GetAssistantStaus
)
from Backend.Model import FirstLayerDMM
from Backend.RealtimeSearchEngine import RealtimeSearchEngine
from Backend.Automation import Automation
from Backend.SpeachToText import SpeechRecognition
from Backend.Chatbot import ChatBot
from Backend.TextToSpeach import TextToSpeach
from dotenv import dotenv_values
from asyncio import run
from time import sleep
import subprocess
import threading
import json

env_var = dotenv_values(".env")
username = env_var.get("Username")
Assistentname = env_var.get("Assistantname")

DefaultMessage = f'''{username} : Hello {Assistentname} , How are you?
{Assistentname} : Welcome {username}. I am doing  well. How may i help you?'''

processes = []
Functions = ["open", "close", "play", "system", "content", "google search", "youtube search"]

def ShowDefaultChatIfNoChats():
    File = open(r'Data\ChatLog.json', "r", encoding='utf-8')
    if len(File.read()) < 5:
        with open(TempDirectoryPath('Database.data'), "w", encoding='utf-8') as file:
            file.write("")

        with open(TempDirectoryPath('Database.data'), "w", encoding='utf-8') as file:
            file.write(DefaultMessage)
    File.close()

def ReadChatLogJson():
    with open(r'Data\ChatLog.json', 'r', encoding='utf-8') as file:
        chatlog_data = json.load(file)
    return chatlog_data

def ChatLogIntegration():
    json_data = ReadChatLogJson()
    formatted_chatlog = ""

    for entry in json_data:
        if entry["role"] == "user":
            formatted_chatlog += f"User: {entry['content']}\n"
        elif entry["role"] == "assistant":
            formatted_chatlog += f"Assistant: {entry['content']}\n"

    formatted_chatlog = formatted_chatlog.replace("User", username + " ")
    formatted_chatlog = formatted_chatlog.replace("Assistant", Assistentname + " ")

    with open(TempDirectoryPath('Database.data'), "w", encoding='utf-8') as file:
        file.write(AnswerModifier(formatted_chatlog))

def ShowChatsOnGUI():
    File = open(TempDirectoryPath('Database.data'), "r", encoding='utf-8')
    Data = File.read()

    if len(str(Data)) > 0:
        lines = Data.split('\n')
        result = '\n'.join(lines)
        File.close()

        File = open(TempDirectoryPath('Responses.data'), "w", encoding='utf-8')
        File.write(result)
        File.close()

def InitialExecution():
    SetMicrophoneStatus("False")
    ShowTextToScreen("")
    ShowDefaultChatIfNoChats()
    ChatLogIntegration()
    ShowChatsOnGUI()

InitialExecution()

def MainExecution():

    TaskExecution = False
    ImageExecution = False
    ImageGenerationQuery = ""

    SetAssistantStaus("Listening...")
    Query = SpeechRecognition()
    if not Query:
        Answer = "I couldn't hear that clearly. Please try again."
        ShowTextToScreen(f"{Assistentname} : {Answer}")
        TextToSpeach(Answer)
        SetAssistantStaus("Available...")
        return False

    ShowTextToScreen(f"{username} : {Query}")
    SetAssistantStaus("Thinking...")
    Decision = FirstLayerDMM(Query)

    print("")
    print(f"Decision : {Decision}")
    print("")

    G = any([i for i in Decision if i.startswith("general")])
    R = any([i for i in Decision if i.startswith("realtime")])

    Merged_query = " and ".join(
        [" ".join(i.split()[1:]) for i in Decision if i.startswith("general") or i.startswith("realtime")]
    )

    for queries in Decision:
        if queries.startswith("generate image"):
            ImageGenerationQuery = str(queries)
            ImageExecution = True

    for queries in Decision:
        if TaskExecution == False:
            if any(queries.startswith(func) for func in Functions):
                SetAssistantStaus("Working...")
                run(Automation(list(Decision)))
                TaskExecution = True
                if not G and not R and not ImageExecution:
                    Answer = "Done."
                    ShowTextToScreen(f"{Assistentname} : {Answer}")
                    TextToSpeach(Answer)
                    SetAssistantStaus("Available...")
                    return True

    if ImageExecution == True:
        with open(r"Frontend\Files\ImageGeneration.data", "w") as file:
            file.write(f"{ImageGenerationQuery}, True")

        try:
            p1 = subprocess.Popen(
                [sys.executable, r'Backend\ImageGeneration.py', ImageGenerationQuery],
                cwd=str(BASE_DIR),
                shell=False
            )
            processes.append(p1)
            if not G and not R:
                Answer = "Sure boss, I am generating the image now."
                ShowTextToScreen(f"{Assistentname} : {Answer}")
                TextToSpeach(Answer)
                SetAssistantStaus("Available...")
                return True
        except Exception as e:
            print(f"Error starting ImageGeneration.py: {e}")
            Answer = "Boss, I could not start image generation. Please check the console for the error."
            ShowTextToScreen(f"{Assistentname} : {Answer}")
            TextToSpeach(Answer)
            SetAssistantStaus("Available...")
            return False

    if G and R or R:
        SetAssistantStaus("Searching...")
        Answer = RealtimeSearchEngine(QueryModifier(Merged_query))
        ShowTextToScreen(f"{Assistentname} : {Answer}")
        SetAssistantStaus("Answering...")
        TextToSpeach(Answer)
        return True

    else:
        for queries in Decision:

            if "general" in queries:
                SetAssistantStaus("Thinking...")
                QueryFinal = queries.replace("general ", "")
                Answer = ChatBot(QueryModifier(QueryFinal))
                ShowTextToScreen(f"{Assistentname} : {Answer}")
                SetAssistantStaus("Answering...")
                TextToSpeach(Answer)
                return True

            elif "realtime" in queries:
                SetAssistantStaus("Searching...")
                QueryFinal = queries.replace("realtime ", "")
                Answer = RealtimeSearchEngine(QueryModifier(QueryFinal))
                ShowTextToScreen(f"{Assistentname} : {Answer}")
                SetAssistantStaus("Answering...")
                TextToSpeach(Answer)
                return True

            elif "exit" in queries:
                QueryFinal = "okay, Bye!"
                Answer = ChatBot(QueryModifier(QueryFinal))
                ShowTextToScreen(f"{Assistentname} : {Answer}")
                TextToSpeach(Answer)
                SetAssistantStaus("Answering...")
                os._exit(1)

def FirstThread():

    while True:

        CurrentStatus = GetMicrophoneStatus()

        if CurrentStatus == "True":
            MainExecution()

        else:
            AIStatus = GetAssistantStaus()

            if "Available..." in AIStatus:
                sleep(0.1)
            else:
                SetAssistantStaus("Available...")

def SecondThread():

    GraphicalUserInterface()

if __name__ == "__main__":
    thread2 = threading.Thread(target=FirstThread, daemon=True)
    thread2.start()
    SecondThread()
