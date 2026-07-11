from PyQt5.QtWidgets import *
from PyQt5.QtCore import *


class NotificationsWidget(QGroupBox):
    log_signal = pyqtSignal(str, str)

    def __init__(self, db):
        super().__init__("Уведомления")
        self.db = db
        self.today_count = 0
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        counter_layout = QHBoxLayout()
        counter_layout.addWidget(QLabel("Отправлено сегодня"))
        self.count_label = QLabel("0")
        self.count_label.setProperty("class", "statValue")
        counter_layout.addWidget(self.count_label)
        counter_layout.addStretch()
        layout.addLayout(counter_layout)
        form_layout = QVBoxLayout()
        form_layout.addWidget(QLabel("Сообщение"))
        self.message_input = QTextEdit()
        self.message_input.setPlaceholderText("Текст сообщения для всех родителей...")
        self.message_input.setMaximumHeight(80)
        form_layout.addWidget(self.message_input)
        btn_layout = QHBoxLayout()
        self.send_all_btn = QPushButton("Отправить всем")
        self.send_all_btn.setProperty('class', 'primary')
        self.send_all_btn.clicked.connect(self.send_to_all)
        self.send_all_btn.setMinimumHeight(40)
        btn_layout.addWidget(self.send_all_btn)
        form_layout.addLayout(btn_layout)
        layout.addLayout(form_layout)
        layout.addWidget(QLabel("Последние события"))
        self.notifications_list = QListWidget()
        self.notifications_list.setMinimumHeight(150)
        layout.addWidget(self.notifications_list)

    def update_notifications(self):
        entries = self.db.get_last_entries(15)
        self.notifications_list.clear()
        for entry in entries:
            item = QListWidgetItem()
            widget = QWidget()
            row_layout = QHBoxLayout(widget)
            row_layout.setContentsMargins(8, 4, 8, 4)
            name_label = QLabel(entry['name'])
            name_label.setStyleSheet("font-weight: 600; color: #fafafa;")
            row_layout.addWidget(name_label, 1)
            event_text = entry['event'][:40] + '...' if len(entry['event']) > 40 else entry['event']
            event_label = QLabel(event_text)
            if 'Вход' in entry['event']:
                event_label.setProperty('class', 'success')
            elif 'Выход' in entry['event']:
                event_label.setProperty('class', 'warning')
            else:
                event_label.setProperty('class', 'muted')
            row_layout.addWidget(event_label)
            time_label = QLabel(entry['time'])
            time_label.setProperty('class', 'muted')
            row_layout.addWidget(time_label)
            item.setSizeHint(widget.sizeHint())
            self.notifications_list.addItem(item)
            self.notifications_list.setItemWidget(item, widget)
        self.today_count = self.db.get_today_entries()
        self.count_label.setText(str(self.today_count))

    def send_to_all(self):
        message = self.message_input.toPlainText().strip()
        if not message:
            QMessageBox.warning(self, "Ошибка", "Введите сообщение")
            return
        if not self.db.is_internet_available():
            QMessageBox.critical(self, "Ошибка", "Нет подключения к интернету!")
            return
        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Отправить сообщение всем родителям?\n\n{message}",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            try:
                import os
                from dotenv import load_dotenv
                from config import ENV_FILE
                from maxapi import Bot
                import asyncio
                load_dotenv(ENV_FILE)
                BOT_TOKEN = os.getenv("MAX_BOT_TOKEN")
                if not BOT_TOKEN:
                    QMessageBox.critical(self, "Ошибка", "Токен бота не загружен!")
                    return
                tokens = self.db.get_tokens()
                parents = set()
                for token in tokens:
                    if token.get('parent_id'):
                        parents.add(token['parent_id'])
                if not parents:
                    QMessageBox.warning(self, "Ошибка", "Нет привязанных родителей")
                    return
                bot = Bot(BOT_TOKEN)
                sent_count = 0
                failed = []
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                for parent_id in parents:
                    try:
                        loop.run_until_complete(
                            bot.send_message(
                                chat_id=int(parent_id),
                                text=f"📢 *Сообщение от администрации:*\n\n{message}",
                                format="markdown"
                            )
                        )
                        sent_count += 1
                    except Exception as e:
                        failed.append(str(parent_id))
                loop.close()
                if failed:
                    QMessageBox.warning(self, "Частичный успех",
                                        f"Отправлено: {sent_count}\nНе доставлено: {len(failed)}")
                else:
                    QMessageBox.information(self, "Успех",
                                            f"Сообщение отправлено {sent_count} родителям")
                self.log_signal.emit(f"Отправлено сообщение {sent_count} родителям", 'blue')
                self.message_input.clear()
            except Exception as e:
                self.log_signal.emit(f"Ошибка отправки: {e}", 'red')
                QMessageBox.critical(self, "Ошибка", f"Ошибка отправки: {e}")
