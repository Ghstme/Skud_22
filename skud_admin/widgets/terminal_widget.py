import re
from pathlib import Path
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *


class TerminalWidget(QWidget):
    log_signal = pyqtSignal(str, str)
    LOG_PATTERN = re.compile(r'^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}) - (\w+) - (.*)$')

    def __init__(self, log_file=None):
        super().__init__()
        self.log_path = Path(log_file) if log_file else None
        self._file_pos = 0
        self._watcher = None
        self.init_ui()
        self._init_log_source()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.terminal = QTextEdit()
        self.terminal.setObjectName("terminal")
        self.terminal.setReadOnly(True)
        self.terminal.setMinimumHeight(120)
        self.terminal.setMaximumHeight(180)
        layout.addWidget(self.terminal)
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self.clear_btn = QPushButton("Очистить")
        self.clear_btn.setObjectName("clearBtn")
        self.clear_btn.setProperty("class", "ghost")
        self.clear_btn.clicked.connect(self.clear_terminal)
        btn_layout.addWidget(self.clear_btn)
        layout.addLayout(btn_layout)
        self.poll_timer = QTimer(self)
        self.poll_timer.timeout.connect(self._poll_log)
        self.poll_timer.start(1000)

    def _init_log_source(self):
        if not self.log_path:
            self._append_system_line("Файл логов бота не указан", 'red')
            return
        if not self.log_path.exists():
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            self.log_path.touch()
            self._append_system_line("Ожидание логов бота...", 'text2')
        self._read_new_lines(initial=True)
        self._watcher = QFileSystemWatcher(self)
        self._watcher.addPath(str(self.log_path))
        self._watcher.fileChanged.connect(self._on_log_changed)
        self._watcher.fileChanged.connect(lambda: None)

    def _on_log_changed(self, _path):
        self._read_new_lines()
        if self.log_path and self.log_path.exists():
            watched = self._watcher.files()
            if str(self.log_path) not in watched:
                self._watcher.addPath(str(self.log_path))

    def _poll_log(self):
        if self.log_path and self.log_path.exists():
            self._read_new_lines()

    def _read_new_lines(self, initial=False):
        if not self.log_path or not self.log_path.exists():
            return
        try:
            size = self.log_path.stat().st_size
            if size < self._file_pos:
                self._file_pos = 0
                if not initial:
                    self.terminal.clear()
            with open(self.log_path, 'r', encoding='utf-8', errors='replace') as f:
                f.seek(self._file_pos)
                lines = f.readlines()
                self._file_pos = f.tell()
            if initial and lines:
                lines = lines[-200:]
            for line in lines:
                self._append_log_line(line.rstrip('\n'))
        except OSError:
            pass

    def _append_log_line(self, line):
        if not line.strip():
            return
        match = self.LOG_PATTERN.match(line)
        if match:
            timestamp, level, message = match.groups()
            time_short = timestamp.split(' ')[1].split(',')[0]
            color = self._level_color(level)
            self.terminal.append(
                f'<span style="color: #52525b;">[{time_short}]</span> '
                f'<span style="color: #71717a;">{level}</span> '
                f'<span style="color: {color};">{self._escape_html(message)}</span>'
            )
        else:
            self.terminal.append(f'<span style="color: #d4d4d8;">{self._escape_html(line)}</span>')
        scrollbar = self.terminal.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def _append_system_line(self, text, color='text'):
        colors = {
            'green': '#22c55e', 'red': '#ef4444', 'yellow': '#eab308',
            'blue': '#3b82f6', 'text': '#d4d4d8', 'text2': '#71717a',
        }
        color_code = colors.get(color, '#d4d4d8')
        self.terminal.append(f'<span style="color: {color_code};">{self._escape_html(text)}</span>')

    @staticmethod
    def _level_color(level):
        level = level.upper()
        if level == 'WARNING':
            return '#eab308'
        if level == 'ERROR':
            return '#ef4444'
        if level == 'DEBUG':
            return '#71717a'
        return '#d4d4d8'

    @staticmethod
    def _escape_html(text):
        return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

    def append_log(self, text, color='text'):
        self._append_system_line(text, color)

    def clear_terminal(self):
        self.terminal.clear()
        self._file_pos = 0
        if self.log_path and self.log_path.exists():
            self.log_path.write_text('', encoding='utf-8')
