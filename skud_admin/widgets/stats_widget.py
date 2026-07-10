"""
Виджет статистики
"""

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *


class StatsWidget(QWidget):
    """Виджет с карточками статистики"""

    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QHBoxLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(0, 0, 0, 0)

        # Карточки статистики
        self.cards = {}
        stats_data = [
            ('users', '👨‍👩‍👧‍👦 Количество пользователей', '0', 'blue'),
            ('last_read', '📖 Файл турникет: последнее чтение', '--:--:--', 'yellow'),
            ('status', '🟢 Статус БОТА', 'Неизвестно', ''),
            ('today', '📨 Количество отправленных за сегодня', '0', 'green'),
        ]

        for key, label, default, color in stats_data:
            card = self.create_card(label, default, color)
            self.cards[key] = card
            layout.addWidget(card)

        layout.addStretch()

    def create_card(self, label, default, color=''):
        """Создание карточки статистики"""
        group = QGroupBox()
        group.setMinimumHeight(100)
        group.setMinimumWidth(220)
        g_layout = QVBoxLayout(group)
        g_layout.setSpacing(5)
        g_layout.setContentsMargins(15, 10, 15, 10)

        label_widget = QLabel(label)
        label_widget.setProperty('class', 'label')
        g_layout.addWidget(label_widget)

        value = QLabel(default)
        value.setProperty('class', 'value')
        value.setWordWrap(True)
        if color:
            value.setProperty('class', color)
        g_layout.addWidget(value)

        group.value_label = value

        return group

    def update_stats(self, db):
        """Обновление статистики"""
        stats = db.get_stats()

        # Пользователи (родители)
        self.cards['users'].value_label.setText(str(stats.get('parents', 0)))

        # Последнее чтение файла
        last_read = stats.get('last_read', '--:--:--')
        self.cards['last_read'].value_label.setText(last_read if last_read else '--:--:--')

        # Статус бота
        status = stats.get('status', 'unknown')
        if status == 'online':
            self.cards['status'].value_label.setText('🟢 Онлайн')
            self.cards['status'].value_label.setProperty('class', 'green')
        elif status == 'offline':
            self.cards['status'].value_label.setText('🔴 Офлайн')
            self.cards['status'].value_label.setProperty('class', 'red')
        else:
            self.cards['status'].value_label.setText('⚪ Неизвестно')
            self.cards['status'].value_label.setProperty('class', 'text')

        # Отправленные за сегодня
        self.cards['today'].value_label.setText(str(stats.get('today', 0)))

        # Обновляем стиль
        for card in self.cards.values():
            card.value_label.style().unpolish(card.value_label)
            card.value_label.style().polish(card.value_label)