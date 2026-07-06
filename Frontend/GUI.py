from PyQt5.QtWidgets import QApplication, QMainWindow, QTextEdit, QStackedWidget, QWidget, QLineEdit, QGridLayout, QHBoxLayout, QPushButton, QFrame, QLabel, QSizePolicy, QVBoxLayout
from PyQt5.QtGui import QIcon, QPainter, QMovie, QTextBlockFormat, QFont, QPixmap, QColor, QTextCharFormat
from PyQt5.QtCore import Qt, QSize, QTimer
from dotenv import dotenv_values
from pathlib import Path
import sys
import os
import time

BASE_DIR = Path(__file__).resolve().parents[1]
env_vars = dotenv_values(BASE_DIR / ".env")
Assistantname = env_vars.get("Assistantname")
old_chat_message = ""
TempDirPath = str(BASE_DIR / "Frontend" / "Files")
GraphicsDirPath = str(BASE_DIR / "Frontend" / "Graphics")


def SafeReadFile(path, default=""):
    for _ in range(5):
        try:
            with open(path, "r", encoding="utf-8") as file:
                return file.read()
        except (PermissionError, FileNotFoundError):
            time.sleep(0.03)
    return default


def SafeWriteFile(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for _ in range(5):
        try:
            with open(path, "w", encoding="utf-8") as file:
                file.write(text)
            return
        except PermissionError:
            time.sleep(0.03)

def AnswerModifier(Answer):
    lines = Answer.split('\n')
    non_empty_lines = [line for line in lines if line.strip()]
    modified_answer = '\n'.join(non_empty_lines)
    return modified_answer

def QueryModifier(Query):
    new_query = Query.lower().strip()
    query_words = new_query.split()
    question_words = ["how", "what", "who", "where", "when", "why", "which", "whose", "whom", "can you", "what's", "where's", "how's"]

    if any(word + " " in new_query for word in question_words):
        if query_words[-1][-1] in ['.', '?', '!']:
            new_query = new_query[:-1] + "?"
        else:
            new_query += "?"
    else:
        if query_words[-1][-1] in ['.', '?', '!']:
            new_query = new_query[:-1] + "."
        else:
            new_query += "."

    return new_query.capitalize()

def SetMicrophoneStatus(Command):
    SafeWriteFile(rf'{TempDirPath}\Mic.data', Command)

def GetMicrophoneStatus():
    return SafeReadFile(rf'{TempDirPath}\Mic.data', "False")

def SetAssistantStaus(Status):
    SafeWriteFile(rf'{TempDirPath}\Status.data', Status)

def GetAssistantStaus():
    return SafeReadFile(rf'{TempDirPath}\Status.data', "Available...")

def MicButtonInitialed():
    SetMicrophoneStatus("False")

def MicButtonClosed():
    SetMicrophoneStatus("True")

def GraphicsDirectoryPath(Filename):
    path = rf'{GraphicsDirPath}\{Filename}'
    return path

def TempDirectoryPath(Filename):
    path = rf'{TempDirPath}\{Filename}'
    return path

def ShowTextToScreen(Text):
    SafeWriteFile(rf'{TempDirPath}\Responses.data', Text)

class ChatSection(QWidget):

    def __init__(self):
        super(ChatSection, self).__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(-10, 40, 40, 100)
        layout.setSpacing(-100)

        self.chat_text_edit = QTextEdit()
        self.chat_text_edit.setReadOnly(True)
        self.chat_text_edit.setTextInteractionFlags(Qt.NoTextInteraction)
        self.chat_text_edit.setFrameStyle(QFrame.NoFrame)
        layout.addWidget(self.chat_text_edit)

        self.setStyleSheet("background-color: black;")
        layout.setSizeConstraint(QVBoxLayout.SetDefaultConstraint)
        layout.setStretch(1, 1)
        self.setSizePolicy(QSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding))

        text_color = QColor(Qt.blue)
        text_color_text = QTextCharFormat()
        text_color_text.setForeground(text_color)
        self.chat_text_edit.setCurrentCharFormat(text_color_text)

        self.gif_lable = QLabel()
        self.gif_lable.setStyleSheet("border: none;")
        movie = QMovie(GraphicsDirectoryPath('Mj.gif'))
        max_gif_size_W = 480
        max_gif_size_H = 270
        movie.setScaledSize(QSize(max_gif_size_W, max_gif_size_H))
        self.gif_lable.setAlignment(Qt.AlignRight | Qt.AlignBottom)
        self.gif_lable.setMovie(movie)
        movie.start()
        layout.addWidget(self.gif_lable)

        self.lable = QLabel("")
        self.lable.setStyleSheet("color : white; font-size:16px; margin-right: 195px; border : none; margin-top: -30px;")
        self.lable.setAlignment(Qt.AlignRight)
        layout.addWidget(self.lable)

        layout.setSpacing(-10)
        layout.addWidget(self.gif_lable)

        font = QFont()
        font.setPointSize(13)
        self.chat_text_edit.setFont(font)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.loadMessages)
        self.timer.timeout.connect(self.SpeechRecogText)
        self.timer.start(100)

        self.chat_text_edit.viewport().installEventFilter(self)

        self.setStyleSheet("""
                QScrollBar:vertical {
                border: none;
                width: 10px;
                margin: 0px 0px 0px 0px;
                }
                QScrollBar::handle:vertical {
                background: white;
                min-height: 20px;
                }
                QScrollBar::add-line:vertical {
                background: black;
                subcontrol-position: bottom;
                subcontrol-origin: margin;
                height: 10px;
                }
                QScrollBar::sub-line:vertical {
                background: black;
                subcontrol-position: top;
                subcontrol-origin: margin;
                height: 10px;
                }
                QScrollBar::up-arrow:vertical, QScrollBar::down-arrow:vertical {
                border: none;
                background: none;
                color: none;
                }
                QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: none;
                }
        """)

    def loadMessages(self):
        global old_chat_message

        messages = SafeReadFile(TempDirectoryPath('Responses.data'))

        if None == messages:
            pass
        elif len(messages) <= 1:
            pass
        elif str(old_chat_message) == str(messages):
            pass
        else:
            self.addMessage(message=messages, color='White')
            old_chat_message = messages

    def SpeechRecogText(self):
        messages = SafeReadFile(TempDirectoryPath('Status.data'), "Available...")
        self.lable.setText(messages)

    def addMessage(self, message, color):
        cursor = self.chat_text_edit.textCursor()
        format = QTextCharFormat()
        formatm = QTextBlockFormat()
        formatm.setTopMargin(10)
        formatm.setLeftMargin(10)
        format.setForeground(QColor(color))
        cursor.setCharFormat(format)
        cursor.setBlockFormat(formatm)
        cursor.insertText(message + "\n")
        self.chat_text_edit.setTextCursor(cursor)

class InitialScreen(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        desktop = QApplication.desktop()
        scree_width = desktop.screenGeometry().width()
        scree_height = desktop.screenGeometry().height()

        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(0, 0, 0, 0)

        gif_lable = QLabel()
        movie = QMovie(GraphicsDirectoryPath('MJ.gif'))
        gif_lable.setMovie(movie)
        max_gif_size_H = int(scree_width / 16 * 9)
        movie.setScaledSize(QSize(scree_width, max_gif_size_H))
        gif_lable.setAlignment(Qt.AlignCenter)
        movie.start()
        gif_lable.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self.icon_label = QLabel()
        pixmap = QPixmap(GraphicsDirectoryPath('Mic_on.png'))
        new_pixmap = pixmap.scaled(60, 60)
        self.icon_label.setPixmap(new_pixmap)
        self.icon_label.setFixedSize(150, 150)
        self.icon_label.setAlignment(Qt.AlignCenter)

        self.toggled = False
        self.load_icon(GraphicsDirectoryPath('Mic_off.png'), 60, 60)
        MicButtonInitialed()
        self.icon_label.mousePressEvent = self.toggle_icon

        self.label = QLabel("")
        self.label.setStyleSheet("color: white; font-size:16px ; margin-bottom:0;")

        content_layout.addWidget(gif_lable, alignment=Qt.AlignCenter)
        content_layout.addWidget(self.label, alignment=Qt.AlignCenter)
        content_layout.addWidget(self.icon_label, alignment=Qt.AlignCenter)
        content_layout.setContentsMargins(0, 0, 0, 150)

        self.setLayout(content_layout)
        self.setFixedHeight(scree_height)
        self.setFixedWidth(scree_width)
        self.setStyleSheet("background-color: black;")

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.SpeechRecogText)
        self.timer.start(100)

    def SpeechRecogText(self):
        messages = SafeReadFile(TempDirectoryPath('Status.data'), "Available...")
        self.label.setText(messages)

    def load_icon(self, path, width=60, height=60):
        pixmap = QPixmap(path)
        new_pixmap = pixmap.scaled(width, height)
        self.icon_label.setPixmap(new_pixmap)

    def toggle_icon(self, event=None):
        if self.toggled:
            self.load_icon(GraphicsDirectoryPath('Mic_off.png'), 60, 60)
            MicButtonInitialed()
        else:
            self.load_icon(GraphicsDirectoryPath('Mic_on.png'), 60, 60)
            MicButtonClosed()

        self.toggled = not self.toggled

class MessageScreen(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        desktop = QApplication.desktop()
        screen_width = desktop.screenGeometry().width()
        screen_height = desktop.screenGeometry().height()

        layout = QVBoxLayout()
        label = QLabel("")
        layout.addWidget(label)

        chat_section = ChatSection()
        layout.addWidget(chat_section)

        self.setLayout(layout)
        self.setStyleSheet("background-color: black;")
        self.setFixedHeight(screen_height)
        self.setFixedWidth(screen_width)

class CustomTopBar(QWidget):

    def __init__(self, parent, stacked_widget):
        super().__init__(parent)
        self.current_screen = None
        self.stacked_widget = stacked_widget
        self.draggable = True
        self.offset = None
        self.initUI()

    def initUI(self):
        self.setFixedHeight(54)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 6, 10, 6)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignVCenter)

        title_lable = QLabel(f" {str(Assistantname).capitalize()} AI")
        title_lable.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 18px;
                font-weight: 600;
                background-color: transparent;
                padding-left: 8px;
            }
        """)

        home_button = QPushButton(" Home")
        home_button.setIcon(QIcon(GraphicsDirectoryPath("Home.png")))

        message_button = QPushButton(" Chat")
        message_button.setIcon(QIcon(GraphicsDirectoryPath("Chats.png")))

        minimize_button = QPushButton()
        minimize_button.setIcon(QIcon(GraphicsDirectoryPath('Minimize2.png')))
        minimize_button.clicked.connect(self.minimizeWindow)

        self.maximize_button = QPushButton()
        self.maximize_icon = QIcon(GraphicsDirectoryPath("Maximize.png"))
        self.restore_icon = QIcon(GraphicsDirectoryPath("Minimize.png"))
        self.maximize_button.setIcon(self.maximize_icon)
        self.maximize_button.clicked.connect(self.maximizeWindow)

        close_button = QPushButton()
        close_button.setIcon(QIcon(GraphicsDirectoryPath("Close.png")))
        close_button.clicked.connect(self.closeWindow)

        nav_style = """
            QPushButton {
                color: white;
                background-color: #242424;
                border: 1px solid #3a3a3a;
                border-radius: 6px;
                padding: 7px 14px;
                font-size: 14px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #333333;
                border: 1px solid #555555;
            }
            QPushButton:pressed {
                background-color: #1a1a1a;
            }
        """

        window_button_style = """
            QPushButton {
                background-color: transparent;
                border: none;
                border-radius: 6px;
                padding: 7px;
                min-width: 34px;
                max-width: 34px;
                min-height: 32px;
                max-height: 32px;
            }
            QPushButton:hover {
                background-color: #333333;
            }
            QPushButton:pressed {
                background-color: #1a1a1a;
            }
        """

        close_button_style = """
            QPushButton {
                background-color: transparent;
                border: none;
                border-radius: 6px;
                padding: 7px;
                min-width: 34px;
                max-width: 34px;
                min-height: 32px;
                max-height: 32px;
            }
            QPushButton:hover {
                background-color: #c42b1c;
            }
            QPushButton:pressed {
                background-color: #8f1f14;
            }
        """

        home_button.setStyleSheet(nav_style)
        message_button.setStyleSheet(nav_style)
        minimize_button.setStyleSheet(window_button_style)
        self.maximize_button.setStyleSheet(window_button_style)
        close_button.setStyleSheet(close_button_style)

        home_button.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(0))
        message_button.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(1))

        layout.addWidget(title_lable)
        layout.addStretch(1)
        layout.addWidget(home_button)
        layout.addWidget(message_button)
        layout.addStretch(1)
        layout.addWidget(minimize_button)
        layout.addWidget(self.maximize_button)
        layout.addWidget(close_button)

        self.setStyleSheet("""
            CustomTopBar {
                background-color: #111111;
                border-bottom: 1px solid #2c2c2c;
            }
        """)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#111111"))
        super().paintEvent(event)

    def minimizeWindow(self):
        self.parent().showMinimized()

    def maximizeWindow(self):
        if self.parent().isMaximized():
            self.parent().showNormal()
            self.maximize_button.setIcon(self.maximize_icon)
        else:
            self.parent().showMaximized()
            self.maximize_button.setIcon(self.restore_icon)

    def closeWindow(self):
        self.parent().close()

    def mousePressEvent(self, event):
        if self.draggable:
            self.offset = event.pos()

    def mouseMoveEvent(self, event):
        if self.draggable and self.offset:
            new_pos = event.globalPos() - self.offset
            self.parent().move(new_pos)

class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.initUI()

    def initUI(self):
        desktop = QApplication.desktop()
        screen_width = desktop.screenGeometry().width()
        screen_height = desktop.screenGeometry().height()

        stacked_widget = QStackedWidget(self)
        initial_screen = InitialScreen()
        message_screen = MessageScreen()

        stacked_widget.addWidget(initial_screen)
        stacked_widget.addWidget(message_screen)

        self.setGeometry(0, 0, screen_width, screen_height)
        self.setStyleSheet("background-color: black;")

        top_bar = CustomTopBar(self, stacked_widget)
        self.setMenuWidget(top_bar)
        self.setCentralWidget(stacked_widget)

def GraphicalUserInterface():
    app = QApplication(sys.argv)
    Window = MainWindow()
    Window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    GraphicalUserInterface()
