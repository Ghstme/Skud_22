from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *


class TokensWidget(QWidget):
    log_signal = pyqtSignal(str, str)

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.all_tokens = []
        self.search_text = ""
        self.search_field = "name"
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        top_panel = QFrame()
        top_panel.setProperty("class", "panel")
        top_layout = QHBoxLayout(top_panel)
        top_layout.setContentsMargins(12, 8, 12, 8)
        top_layout.setSpacing(10)
        search_label = QLabel("Поиск")
        search_label.setProperty("class", "muted")
        top_layout.addWidget(search_label)
        self.search_field_combo = QComboBox()
        self.search_field_combo.addItems(["По имени", "По токену", "По карте", "По классу"])
        self.search_field_combo.setCurrentIndex(0)
        self.search_field_combo.currentIndexChanged.connect(self.on_search_field_changed)
        top_layout.addWidget(self.search_field_combo)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Введите текст...")
        self.search_input.textChanged.connect(self.filter_tokens)
        top_layout.addWidget(self.search_input, 1)
        self.info_label = QLabel("0 записей")
        self.info_label.setProperty("class", "muted")
        self.info_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        top_layout.addWidget(self.info_label)
        layout.addWidget(top_panel)
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["Имя", "Класс", "Токен", "Карта", "Родитель", "Статус"])
        self.table.setAlternatingRowColors(False)
        self.table.setShowGrid(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        header = self.table.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        for i in range(1, 6):
            header.setSectionResizeMode(i, QHeaderView.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table)
        bottom_panel = QFrame()
        bottom_panel.setProperty("class", "panel")
        bottom_layout = QHBoxLayout(bottom_panel)
        bottom_layout.setContentsMargins(12, 8, 12, 8)
        bottom_layout.setSpacing(16)
        self.total_label = QLabel("Всего: 0")
        self.total_label.setProperty("class", "muted")
        bottom_layout.addWidget(self.total_label)
        self.connected_label = QLabel("Подключено: 0")
        self.connected_label.setProperty("class", "accent")
        bottom_layout.addWidget(self.connected_label)
        self.not_connected_label = QLabel("Не подключено: 0")
        self.not_connected_label.setProperty("class", "danger")
        bottom_layout.addWidget(self.not_connected_label)
        bottom_layout.addStretch()
        self.refresh_btn = QPushButton("Обновить")
        self.refresh_btn.setFixedHeight(34)
        self.refresh_btn.clicked.connect(self.update_tokens)
        bottom_layout.addWidget(self.refresh_btn)
        self.export_btn = QPushButton("Экспорт CSV")
        self.export_btn.setProperty("class", "primary")
        self.export_btn.setFixedHeight(34)
        self.export_btn.clicked.connect(self.export_tokens)
        bottom_layout.addWidget(self.export_btn)
        layout.addWidget(bottom_panel)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.update_tokens()

    def on_search_field_changed(self, index):
        fields = ["name", "token", "card", "class"]
        self.search_field = fields[index]
        self.filter_tokens(self.search_input.text())

    def update_tokens(self):
        try:
            self.all_tokens = self.db.get_tokens()
            if not self.all_tokens:
                self.info_label.setText("Нет данных")
                self.info_label.setProperty("class", "warning")
                self._refresh_label(self.info_label)
                self.log_signal.emit("Список токенов пуст", 'yellow')
            else:
                self.info_label.setText(f"{len(self.all_tokens)} записей")
                self.info_label.setProperty("class", "muted")
                self._refresh_label(self.info_label)
                self.log_signal.emit(f"Загружено {len(self.all_tokens)} токенов", 'green')
            self.display_tokens()
            self.update_stats()
        except Exception as e:
            self.info_label.setText(f"Ошибка: {e}")
            self.info_label.setProperty("class", "danger")
            self._refresh_label(self.info_label)
            self.log_signal.emit(f"Ошибка загрузки токенов: {e}", 'red')

    def display_tokens(self):
        search = self.search_text.lower()
        search_map = {"name": "name", "token": "token", "card": "card", "class": "class"}
        filtered = [t for t in self.all_tokens if
                    not search or search in t[search_map.get(self.search_field, "name")].lower()]
        self.info_label.setText(f"{len(filtered)} из {len(self.all_tokens)}")
        self.table.setRowCount(len(filtered))
        for row, token in enumerate(filtered):
            is_connected = bool(token.get('parent_id'))
            parent_color = QColor("#3b82f6" if is_connected else "#ef4444")
            status_color = QColor("#22c55e" if is_connected else "#ef4444")
            items = [
                (token['name'], None, None),
                (token['class'], Qt.AlignCenter, None),
                (token['token'], Qt.AlignCenter, None),
                (token['card'], Qt.AlignCenter, None),
                (token.get('parent_id', '—'), Qt.AlignCenter, parent_color),
                ("Подключен" if is_connected else "Нет родителя", Qt.AlignCenter, status_color),
            ]
            for col, (text, align, color) in enumerate(items):
                item = QTableWidgetItem(text)
                if align:
                    item.setTextAlignment(align)
                if color:
                    item.setForeground(color)
                self.table.setItem(row, col, item)
            self.table.setRowHeight(row, 36)

    def filter_tokens(self, text):
        self.search_text = text
        self.display_tokens()

    def update_stats(self):
        total = len(self.all_tokens)
        connected = sum(1 for t in self.all_tokens if t.get('parent_id'))
        self.total_label.setText(f"Всего: {total}")
        self.connected_label.setText(f"Подключено: {connected}")
        self.not_connected_label.setText(f"Не подключено: {total - connected}")

    def _refresh_label(self, label):
        label.style().unpolish(label)
        label.style().polish(label)

    def export_tokens(self):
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
            self.log_signal.emit(f"Экспортировано {len(self.all_tokens)} токенов", 'green')
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка экспорта: {e}")
