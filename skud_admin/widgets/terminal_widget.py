"""
Виджет терминала событий
"""

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from datetime import datetime


class TerminalWidget(QWidget):
    """Виджет терминала"""

    log_signal = pyqtSignal(str, str)

    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)

        # Терминал
        self.terminal = QTextEdit()
        self.terminal.setReadOnly(True)
        self.terminal.setMinimumHeight(120)
        self.terminal.setMaximumHeight(200)
        self.terminal.setFont(QFont("Consolas", 10))
        self.terminal.setStyleSheet("""
            QTextEdit {
                background-color: #1a1a2e;
                border: 2px solid #45456a;
                border-radius: 8px;
                color: #cdd6f4;
                padding: 5px;
            }
        """)
        layout.addWidget(self.terminal)

    def append_log(self, text, color='text'):
        """Добавление записи в терминал"""
        colors = {
            'green': '#a6e3a1',
            'red': '#f38ba8',
            'yellow': '#f9e2af',
            'blue': '#89b4fa',
            'text': '#cdd6f4',
            'text2': '#a6adc8'
        }
        color_code = colors.get(color, '#cdd6f4')
        timestamp = datetime.now().strftime('%H:%M:%S')

        self.terminal.append(f'<span style="color: {color_code};">[{timestamp}] {text}</span>')

        # Прокрутка вниз
        scrollbar = self.terminal.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def clear_terminal(self):
        """Очистка терминала"""
        self.terminal.clear()
        self.log_signal.emit("🧹 Терминал очищен", 'yellow')