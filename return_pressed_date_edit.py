from PyQt5.QtCore import pyqtSignal, Qt
from PyQt5.QtWidgets import QDateEdit

class ReturnPressDateEdit(QDateEdit):
    returnPressed = pyqtSignal()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.returnPressed.emit()
            event.accept()
        else:
            super().keyPressEvent(event)
