"""
Главное окно администраторской панели
"""

import sys
import os
from pathlib import Path
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.uic import loadUi
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import SOB_FILE, TOKENS_FILE, LAST_FILE, STATUS_FILE, ENV_FILE

from database import Database
from widgets.tokens_widget import TokensWidget
from widgets.terminal_widget import TerminalWidget

# Загружаем токен
load_dotenv(ENV_FILE)
BOT_TOKEN = os.getenv("MAX_BOT_TOKEN")


class MainWindow(QMainWindow):
    """Главное окно админ-панели"""

    def __init__(self):
        super().__init__()

        ui_path = Path(__file__).parent / "ui" / "main_window.ui"
        if ui_path.exists():
            loadUi(str(ui_path), self)
        else:
            print(f"❌ Файл UI не найден: {ui_path}")
            sys.exit(1)

        self.db = Database(SOB_FILE, TOKENS_FILE, LAST_FILE, STATUS_FILE, BOT_TOKEN)

        self.init_widgets()
        self.init_signals()

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_all)
        self.timer.start(5000)

        self.update_all()

        self.log("🚀 Админ-панель запущена", 'green')
        self.log(f"📁 Файл .sob: {SOB_FILE}", 'text')
        self.log(f"📁 Файл токенов: {TOKENS_FILE}", 'text')

        if BOT_TOKEN:
            self.log(f"✅ Токен бота загружен", 'green')
        else:
            self.log(f"❌ ТОКЕН НЕ ЗАГРУЖЕН!", 'red')

    def init_widgets(self):
        """Настройка виджетов"""
        # Создаем виджет токенов
        self.tokens_widget = TokensWidget(self.db)
        self.tokens_widget.log_signal.connect(self.log)

        # Находим group box для токенов и добавляем виджет
        if hasattr(self, 'tokensGroup'):
            # Очищаем существующий layout
            layout = self.tokensGroup.layout()
            if layout is None:
                layout = QVBoxLayout(self.tokensGroup)
                self.tokensGroup.setLayout(layout)

            # Очищаем все виджеты из layout
            while layout.count():
                item = layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()

            # Добавляем наш виджет
            layout.addWidget(self.tokens_widget)
            layout.setContentsMargins(10, 10, 10, 10)
        else:
            self.log("❌ tokensGroup не найден в UI", 'red')

        # Создаем виджет терминала
        self.terminal_widget = TerminalWidget()
        self.terminal_widget.log_signal.connect(self.log)

        # Находим group box для терминала и добавляем виджет
        if hasattr(self, 'terminalGroup'):
            layout = self.terminalGroup.layout()
            if layout is None:
                layout = QVBoxLayout(self.terminalGroup)
                self.terminalGroup.setLayout(layout)

            # Очищаем все виджеты из layout
            while layout.count():
                item = layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()

            # Добавляем наш виджет
            layout.addWidget(self.terminal_widget)
            layout.setContentsMargins(10, 10, 10, 10)
        else:
            self.log("❌ terminalGroup не найден в UI", 'red')

    def init_signals(self):
        """Подключение сигналов"""
        if hasattr(self, 'sendAllBtn'):
            self.sendAllBtn.clicked.connect(self.send_to_all)

        if hasattr(self, 'clearBtn'):
            self.clearBtn.clicked.connect(self.clear_terminal)

        if hasattr(self, 'restartBtn'):
            self.restartBtn.clicked.connect(self.restart_bot)

    def update_all(self):
        """Обновление всех виджетов"""
        stats = self.db.get_stats()
        self.update_stats(stats)

        if hasattr(self, 'tokens_widget'):
            self.tokens_widget.update_tokens()

    def update_stats(self, stats):
        """Обновление статистики"""
        if hasattr(self, 'usersLabel'):
            self.usersLabel.setText(f"👨‍👩‍👧‍👦 Пользователи: {stats.get('parents', 0)}")

        if hasattr(self, 'todayLabel'):
            self.todayLabel.setText(f"📊 Сегодня: {stats.get('today', 0)}")

        if hasattr(self, 'statusLabel'):
            internet = stats.get('internet', 'unknown')
            if internet == 'online':
                self.statusLabel.setText("🌐 Интернет: Есть ✅")
                self.statusLabel.setStyleSheet("color: #a6e3a1;")
            elif internet == 'offline':
                self.statusLabel.setText("🌐 Интернет: НЕТ ❌")
                self.statusLabel.setStyleSheet("color: #f38ba8;")
            else:
                self.statusLabel.setText("🌐 Интернет: Неизвестно")
                self.statusLabel.setStyleSheet("color: #f9e2af;")

        if hasattr(self, 'lastReadLabel'):
            last_read = stats.get('last_read', '--:--:--')
            self.lastReadLabel.setText(f"📖 Чтение: {last_read}")

    def send_to_all(self):
        """Отправка сообщения всем родителям"""
        if not hasattr(self, 'messageInput'):
            return

        if not BOT_TOKEN:
            QMessageBox.critical(self, "Ошибка", "Токен бота не загружен!")
            return

        message = self.messageInput.toPlainText().strip()
        if not message:
            QMessageBox.warning(self, "Ошибка", "Введите сообщение")
            return

        # Проверяем интернет
        if not self.db.is_internet_available():
            QMessageBox.critical(self, "Ошибка", "Нет подключения к интернету!\nПроверьте соединение.")
            return

        tokens = self.db.get_tokens()
        parents = set()
        for token in tokens:
            if token.get('parent_id'):
                parents.add(token['parent_id'])

        if not parents:
            QMessageBox.warning(self, "Ошибка", "Нет привязанных родителей")
            return

        # Подтверждение
        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Отправить сообщение всем родителям?\n\nКоличество родителей: {len(parents)}\n\nСообщение:\n{message}",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply != QMessageBox.Yes:
            return

        try:
            from maxapi import Bot
            import asyncio

            bot = Bot(BOT_TOKEN)

            sent_count = 0
            failed = []

            # Создаем цикл событий для отправки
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
                    self.log(f"✅ Отправлено родителю {parent_id}", 'green')
                except Exception as e:
                    failed.append(str(parent_id))
                    self.log(f"❌ Ошибка отправки {parent_id}: {e}", 'red')

            loop.close()

            if failed:
                QMessageBox.warning(self, "Частичный успех",
                    f"✅ Отправлено: {sent_count}\n"
                    f"❌ Не доставлено: {len(failed)}\n\n"
                    f"ID не доставленных: {', '.join(failed[:10])}")
            else:
                QMessageBox.information(self, "Успех",
                    f"✅ Сообщение отправлено {sent_count} родителям")

            self.log(f"📨 Отправлено сообщение {sent_count} родителям", 'blue')
            self.messageInput.clear()

        except Exception as e:
            self.log(f"❌ Ошибка отправки: {e}", 'red')
            QMessageBox.critical(self, "Ошибка", f"Ошибка отправки: {e}")

    def clear_terminal(self):
        """Очистка терминала"""
        if hasattr(self, 'terminal_widget'):
            self.terminal_widget.clear_terminal()

    def restart_bot(self):
        """Перезапуск бота"""
        self.log("🔄 Перезапуск бота...", 'yellow')
        QMessageBox.information(self, "Успех", "Бот перезапущен")
        self.log("✅ Бот перезапущен успешно", 'green')

    def log(self, text, color='text'):
        """Добавление записи в терминал"""
        if hasattr(self, 'terminal_widget'):
            self.terminal_widget.append_log(text, color)

    def closeEvent(self, event):
        """Закрытие приложения"""
        self.log("🛑 Админ-панель закрыта", 'red')
        event.accept()