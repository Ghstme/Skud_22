"""
Виджет со списком токенов
"""

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *


class TokensWidget(QWidget):
    """Виджет со списком токенов"""

    log_signal = pyqtSignal(str, str)

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.all_tokens = []
        self.search_text = ""
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)

        # Поиск
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Поиск по имени или токену...")
        self.search_input.textChanged.connect(self.filter_tokens)
        layout.addWidget(self.search_input)

        # Список
        self.tokens_list = QListWidget()
        self.tokens_list.setMinimumHeight(200)
        layout.addWidget(self.tokens_list)

        # Статистика
        stats_layout = QHBoxLayout()
        self.total_label = QLabel("Всего: 0")
        self.total_label.setStyleSheet("color: #a6adc8; font-size: 12px;")
        stats_layout.addWidget(self.total_label)

        self.connected_label = QLabel("✅ Подключено: 0")
        self.connected_label.setStyleSheet("color: #a6e3a1; font-size: 12px;")
        stats_layout.addWidget(self.connected_label)

        stats_layout.addStretch()
        layout.addLayout(stats_layout)

        # Кнопки
        btn_layout = QHBoxLayout()

        self.refresh_btn = QPushButton("🔄 Обновить")
        self.refresh_btn.clicked.connect(self.update_tokens)
        btn_layout.addWidget(self.refresh_btn)

        self.export_btn = QPushButton("📤 Экспорт")
        self.export_btn.clicked.connect(self.export_tokens)
        btn_layout.addWidget(self.export_btn)

        layout.addLayout(btn_layout)

        self.update_tokens()

    def update_tokens(self):
        """Обновление списка токенов"""
        self.all_tokens = self.db.get_tokens()
        self.display_tokens()
        self.update_stats()
        self.log_signal.emit(f"🔄 Обновлено {len(self.all_tokens)} токенов", 'text')

    def display_tokens(self):
        """Отображение токенов с фильтрацией"""
        self.tokens_list.clear()

        search = self.search_text.lower()

        for token in self.all_tokens:
            # Фильтрация
            if search and search not in token['name'].lower() and search not in token['token'].lower():
                continue

            is_connected = bool(token.get('parent_id'))

            # Создаем элемент списка
            item = QListWidgetItem()

            # Создаем виджет для элемента
            widget = QWidget()

            # Цвет фона
            if is_connected:
                bg_color = "#2a4a2a"
                border_color = "#a6e3a1"
            else:
                bg_color = "#3a2a2a"
                border_color = "#f38ba8"

            widget.setStyleSheet(f"""
                QWidget {{
                    background-color: {bg_color};
                    border-left: 4px solid {border_color};
                    border-radius: 4px;
                    padding: 2px;
                }}
            """)

            # Layout для виджета
            layout = QHBoxLayout(widget)
            layout.setContentsMargins(8, 4, 8, 4)

            # Имя
            name_label = QLabel(f"👤 {token['name']}")
            name_label.setStyleSheet("font-weight: bold; font-size: 13px; color: #cdd6f4;")
            layout.addWidget(name_label, 2)

            # Класс
            class_label = QLabel(f"📚 {token['class']}")
            class_label.setStyleSheet("color: #89b4fa; font-size: 12px;")
            layout.addWidget(class_label)

            # Токен
            token_label = QLabel(f"🔑 {token['token']}")
            token_label.setStyleSheet("color: #f9e2af; font-size: 13px; font-weight: bold;")
            layout.addWidget(token_label)

            # Статус
            if is_connected:
                status_label = QLabel("✅ Подключен")
                status_label.setStyleSheet("color: #a6e3a1; font-size: 11px; font-weight: bold;")
            else:
                status_label = QLabel("❌ Не подключен")
                status_label.setStyleSheet("color: #f38ba8; font-size: 11px; font-weight: bold;")
            layout.addWidget(status_label)

            # Устанавливаем размер
            item.setSizeHint(QSize(0, 38))

            # Добавляем элемент в список
            self.tokens_list.addItem(item)
            self.tokens_list.setItemWidget(item, widget)

    def filter_tokens(self, text):
        """Фильтрация токенов"""
        self.search_text = text
        self.display_tokens()

    def update_stats(self):
        """Обновление статистики"""
        total = len(self.all_tokens)
        connected = sum(1 for t in self.all_tokens if t.get('parent_id'))

        self.total_label.setText(f"Всего: {total}")
        self.connected_label.setText(f"✅ Подключено: {connected}")

    def export_tokens(self):
        """Экспорт токенов"""
        if not self.all_tokens:
            QMessageBox.warning(self, "Ошибка", "Нет данных для экспорта")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить как", "tokens_export.csv", "CSV файлы (*.csv)"
        )

        if not file_path:
            return

        try:
            import csv
            with open(file_path, 'w', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=['token', 'card', 'name', 'class', 'parent_id'])
                writer.writeheader()
                writer.writerows(self.all_tokens)

            QMessageBox.information(self, "Успех", f"Экспортировано {len(self.all_tokens)} записей")
            self.log_signal.emit(f"📤 Экспортировано {len(self.all_tokens)} токенов", 'green')
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка экспорта: {e}")