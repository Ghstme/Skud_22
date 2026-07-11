"""
Виджет со списком токенов - таблица с поиском
"""

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *


class TokensWidget(QWidget):
    """Виджет со списком токенов в виде таблицы"""

    log_signal = pyqtSignal(str, str)

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.all_tokens = []
        self.search_text = ""
        self.search_field = "name"  # name, token, card, class
        self.init_ui()

    def init_ui(self):
        # Главный layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # ========== ВЕРХНЯЯ ПАНЕЛЬ (поиск + фильтр) ==========
        top_panel = QWidget()
        top_panel.setStyleSheet("""
            QWidget {
                background-color: #181825;
                border-radius: 10px;
                padding: 8px 12px;
            }
        """)
        top_layout = QHBoxLayout(top_panel)
        top_layout.setContentsMargins(8, 4, 8, 4)
        top_layout.setSpacing(10)

        # Метка "Поиск"
        search_label = QLabel("🔍 Поиск:")
        search_label.setStyleSheet("color: #cdd6f4; font-size: 13px; font-weight: 500;")
        top_layout.addWidget(search_label)

        # Выпадающий список для выбора поля поиска
        self.search_field_combo = QComboBox()
        self.search_field_combo.addItems([
            "👤 По имени",
            "🔑 По токену",
            "🪪 По карте",
            "📚 По классу"
        ])
        self.search_field_combo.setCurrentIndex(0)
        self.search_field_combo.currentIndexChanged.connect(self.on_search_field_changed)
        self.search_field_combo.setStyleSheet("""
            QComboBox {
                background-color: #12121f;
                border: 1px solid #2a2a42;
                border-radius: 6px;
                padding: 5px 12px;
                color: #cdd6f4;
                font-size: 13px;
                min-width: 130px;
                min-height: 30px;
            }
            QComboBox:hover {
                border-color: #3a3a5a;
            }
            QComboBox:focus {
                border-color: #6c8cff;
            }
            QComboBox::drop-down {
                border: none;
                width: 18px;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-top: 4px solid #7f8cbf;
                margin-right: 4px;
            }
            QComboBox QAbstractItemView {
                background-color: #1a1a2e;
                border: 1px solid #2a2a42;
                border-radius: 6px;
                selection-background-color: #2a2a4a;
                color: #cdd6f4;
                padding: 4px;
            }
        """)
        top_layout.addWidget(self.search_field_combo)

        # Поле ввода поиска
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Введите текст для поиска...")
        self.search_input.textChanged.connect(self.filter_tokens)
        self.search_input.setStyleSheet("""
            QLineEdit {
                background-color: #12121f;
                border: 1px solid #2a2a42;
                border-radius: 6px;
                padding: 5px 12px;
                color: #cdd6f4;
                font-size: 13px;
                min-height: 30px;
            }
            QLineEdit:focus {
                border-color: #6c8cff;
            }
            QLineEdit::placeholder {
                color: #5a5a7a;
            }
        """)
        top_layout.addWidget(self.search_input)

        # Информационная метка (количество)
        self.info_label = QLabel("📊 0 записей")
        self.info_label.setStyleSheet("color: #8a8aaa; font-size: 12px;")
        self.info_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        top_layout.addWidget(self.info_label)

        layout.addWidget(top_panel)

        # ========== ТАБЛИЦА ==========
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "👤 Имя", "📚 Класс", "🔑 Токен", "🪪 Карта", "👨‍👩‍👧 Родитель", "📌 Статус"
        ])

        # ОТКЛЮЧАЕМ альтернативные цвета строк
        self.table.setAlternatingRowColors(False)

        # Настройка таблицы
        self.table.setStyleSheet("""
            QTableWidget {
                background-color: #12121f;
                border: 1px solid #2a2a42;
                border-radius: 8px;
                color: #e4e4f0;
                font-size: 13px;
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                gridline-color: #1a1a2e;
            }
            QTableWidget::item {
                padding: 6px 10px;
                border: none;
                background-color: #12121f;
                font-size: 13px;
            }
            QTableWidget::item:selected {
                background-color: #2a2a4a;
            }
            QTableWidget::item:alternate {
                background-color: #12121f;
            }
            QHeaderView::section {
                background-color: #181825;
                border: none;
                border-bottom: 1px solid #2a2a42;
                padding: 8px 10px;
                color: #7f8cbf;
                font-weight: 600;
                font-size: 11px;
                text-transform: uppercase;
                letter-spacing: 0.3px;
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            }
            QTableWidget QTableCornerButton::section {
                background-color: #181825;
                border: none;
            }
        """)

        # Настройка колонок
        header = self.table.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.Stretch)  # Имя - растягивается
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)  # Класс
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)  # Токен
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)  # Карта
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)  # Родитель
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)  # Статус

        # Вертикальные заголовки скрываем
        self.table.verticalHeader().setVisible(False)

        layout.addWidget(self.table)

        # ========== НИЖНЯЯ ПАНЕЛЬ (статистика + кнопки) ==========
        bottom_panel = QWidget()
        bottom_panel.setStyleSheet("""
            QWidget {
                background-color: #181825;
                border-radius: 10px;
                padding: 6px 12px;
            }
        """)
        bottom_layout = QHBoxLayout(bottom_panel)
        bottom_layout.setContentsMargins(8, 4, 8, 4)
        bottom_layout.setSpacing(15)

        # Статистика
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(15)

        self.total_label = QLabel("📊 Всего: 0")
        self.total_label.setStyleSheet("color: #8a8aaa; font-size: 12px; font-weight: 500;")
        stats_layout.addWidget(self.total_label)

        self.connected_label = QLabel("✅ Подключено: 0")
        self.connected_label.setStyleSheet("color: #6c8cff; font-size: 12px; font-weight: 500;")
        stats_layout.addWidget(self.connected_label)

        self.not_connected_label = QLabel("❌ Не подключено: 0")
        self.not_connected_label.setStyleSheet("color: #ff6b6b; font-size: 12px; font-weight: 500;")
        stats_layout.addWidget(self.not_connected_label)

        bottom_layout.addLayout(stats_layout)
        bottom_layout.addStretch()

        # Кнопки
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        self.refresh_btn = QPushButton("🔄 Обновить")
        self.refresh_btn.setFixedHeight(34)
        self.refresh_btn.setMinimumWidth(100)
        self.refresh_btn.clicked.connect(self.update_tokens)
        self.refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #2a2a42;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                color: #cdd6f4;
                font-weight: 500;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #3a3a5a;
            }
            QPushButton:pressed {
                background-color: #1a1a32;
            }
        """)
        btn_layout.addWidget(self.refresh_btn)

        self.export_btn = QPushButton("📤 Экспорт CSV")
        self.export_btn.setFixedHeight(34)
        self.export_btn.setMinimumWidth(100)
        self.export_btn.clicked.connect(self.export_tokens)
        self.export_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #6c8cff, stop:1 #5a6fd8);
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                color: #ffffff;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #7c9cff, stop:1 #6a7fe8);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #5c7cef, stop:1 #4a5fc8);
            }
        """)
        btn_layout.addWidget(self.export_btn)

        bottom_layout.addLayout(btn_layout)

        layout.addWidget(bottom_panel)

        # Устанавливаем политику размера
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        # Загружаем данные
        self.update_tokens()

    def on_search_field_changed(self, index):
        """Обработка смены поля поиска"""
        fields = ["name", "token", "card", "class"]
        self.search_field = fields[index]
        self.filter_tokens(self.search_input.text())

    def update_tokens(self):
        """Обновление списка токенов"""
        try:
            self.all_tokens = self.db.get_tokens()

            if not self.all_tokens:
                self.info_label.setText("📭 Нет данных")
                self.info_label.setStyleSheet("color: #f9e2af; font-size: 12px;")
                self.log_signal.emit("⚠️ Список токенов пуст!", 'yellow')
            else:
                self.info_label.setText(f"📊 {len(self.all_tokens)} записей")
                self.info_label.setStyleSheet("color: #8a8aaa; font-size: 12px;")
                self.log_signal.emit(f"✅ Загружено {len(self.all_tokens)} токенов", 'green')

            self.display_tokens()
            self.update_stats()
        except Exception as e:
            self.info_label.setText(f"❌ Ошибка: {str(e)}")
            self.info_label.setStyleSheet("color: #f38ba8; font-size: 12px;")
            self.log_signal.emit(f"❌ Ошибка загрузки токенов: {e}", 'red')

    def display_tokens(self):
        """Отображение токенов в таблице с фильтрацией"""
        search = self.search_text.lower()

        # Фильтруем данные
        filtered = []
        for token in self.all_tokens:
            if not search:
                filtered.append(token)
                continue

            # Поиск по выбранному полю
            if self.search_field == "name":
                value = token['name'].lower()
            elif self.search_field == "token":
                value = token['token'].lower()
            elif self.search_field == "card":
                value = token['card'].lower()
            elif self.search_field == "class":
                value = token['class'].lower()
            else:
                value = ""

            if search in value:
                filtered.append(token)

        # Обновляем информацию
        self.info_label.setText(f"📊 {len(filtered)} из {len(self.all_tokens)} записей")

        # Настраиваем таблицу
        self.table.setRowCount(len(filtered))

        # Единый шрифт для всех ячеек
        cell_font = QFont("Segoe UI", 12)

        for row, token in enumerate(filtered):
            is_connected = bool(token.get('parent_id'))

            # Имя
            name_item = QTableWidgetItem(token['name'])
            name_item.setFont(cell_font)
            name_item.setBackground(QColor("#12121f"))
            self.table.setItem(row, 0, name_item)

            # Класс
            class_item = QTableWidgetItem(token['class'])
            class_item.setTextAlignment(Qt.AlignCenter)
            class_item.setFont(cell_font)
            class_item.setBackground(QColor("#12121f"))
            self.table.setItem(row, 1, class_item)

            # Токен
            token_item = QTableWidgetItem(token['token'])
            token_item.setTextAlignment(Qt.AlignCenter)
            token_item.setFont(cell_font)
            token_item.setBackground(QColor("#12121f"))
            self.table.setItem(row, 2, token_item)

            # Карта
            card_item = QTableWidgetItem(token['card'])
            card_item.setTextAlignment(Qt.AlignCenter)
            card_item.setFont(cell_font)
            card_item.setBackground(QColor("#12121f"))
            self.table.setItem(row, 3, card_item)

            # Родитель
            parent_text = token.get('parent_id', 'Не подключен')
            parent_item = QTableWidgetItem(parent_text)
            parent_item.setTextAlignment(Qt.AlignCenter)
            parent_item.setFont(cell_font)
            parent_item.setBackground(QColor("#12121f"))
            if is_connected:
                parent_item.setForeground(QColor("#6c8cff"))
            else:
                parent_item.setForeground(QColor("#ff6b6b"))
            self.table.setItem(row, 4, parent_item)

            # Статус
            status_text = "✅ Подключен" if is_connected else "❌ Нет родителя"
            status_item = QTableWidgetItem(status_text)
            status_item.setTextAlignment(Qt.AlignCenter)
            status_item.setFont(cell_font)
            status_item.setBackground(QColor("#12121f"))
            if is_connected:
                status_item.setForeground(QColor("#6c8cff"))
            else:
                status_item.setForeground(QColor("#ff6b6b"))
            self.table.setItem(row, 5, status_item)

        # Настройка высоты строк
        for row in range(len(filtered)):
            self.table.setRowHeight(row, 38)

    def filter_tokens(self, text):
        """Фильтрация токенов"""
        self.search_text = text
        self.display_tokens()

    def update_stats(self):
        """Обновление статистики"""
        total = len(self.all_tokens)
        connected = sum(1 for t in self.all_tokens if t.get('parent_id'))
        not_connected = total - connected

        self.total_label.setText(f"📊 Всего: {total}")
        self.connected_label.setText(f"✅ Подключено: {connected}")
        self.not_connected_label.setText(f"❌ Не подключено: {not_connected}")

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