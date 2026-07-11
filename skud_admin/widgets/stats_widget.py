from PyQt5.QtWidgets import *


class StatsWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QHBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(0, 0, 0, 0)
        self.cards = {}
        stats_data = [
            ('users', 'ПОЛЬЗОВАТЕЛИ', '0', ''),
            ('last_read', 'ПОСЛЕДНЕЕ ЧТЕНИЕ', '--:--', ''),
            ('status', 'СТАТУС', '—', ''),
            ('today', 'СЕГОДНЯ', '0', ''),
        ]
        for key, label, default, color in stats_data:
            card = self.create_card(label, default, color)
            self.cards[key] = card
            layout.addWidget(card)
        layout.addStretch()

    def create_card(self, label, default, color=''):
        frame = QFrame()
        frame.setProperty('class', 'statCard')
        g_layout = QVBoxLayout(frame)
        g_layout.setSpacing(4)
        g_layout.setContentsMargins(16, 14, 16, 14)
        label_widget = QLabel(label)
        label_widget.setProperty('class', 'statLabel')
        g_layout.addWidget(label_widget)
        value = QLabel(default)
        value.setProperty('class', 'statValue')
        value.setWordWrap(True)
        if color:
            value.setProperty('status', color)
        g_layout.addWidget(value)
        frame.value_label = value
        return frame

    def update_stats(self, db):
        stats = db.get_stats()
        self.cards['users'].value_label.setText(str(stats.get('parents', 0)))
        last_read = stats.get('last_read', '--:--')
        self.cards['last_read'].value_label.setText(last_read if last_read else '--:--')
        status = stats.get('status', 'unknown')
        if status == 'online':
            self.cards['status'].value_label.setText('Онлайн')
            self.cards['status'].value_label.setProperty('status', 'online')
        elif status == 'offline':
            self.cards['status'].value_label.setText('Офлайн')
            self.cards['status'].value_label.setProperty('status', 'offline')
        else:
            self.cards['status'].value_label.setText('—')
            self.cards['status'].value_label.setProperty('status', 'unknown')
        self.cards['today'].value_label.setText(str(stats.get('today', 0)))
        for card in self.cards.values():
            card.value_label.style().unpolish(card.value_label)
            card.value_label.style().polish(card.value_label)
