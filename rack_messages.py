"""Shared non-native message boxes for the monitor, cue deck and output dialog."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox as QtMessageBox

DIALOG_STYLE="""
            QDialog#cueEditor, QMessageBox {background:#242526;color:#e8e8e6}
            QLabel {color:#dadbdc;background:transparent}
            QLineEdit {background:#111314;color:#ffc16b;padding:6px 8px;
                       border:1px solid #535556;border-radius:2px;
                       selection-background-color:#ffc16b;selection-color:#101111}
            QLineEdit:focus {border-color:#dfaa60}
            QPushButton {min-width:62px;color:#f1f1ef;background:#3c3d3f;
                         border:1px solid #595b5e;padding:1px 9px}
            QPushButton:hover {background:#505153}
            QPushButton:default {border-color:#dfaa60;color:#ffca80}
            QPushButton:pressed {background:#171819}
        
            QMessageBox QLabel {color:#e8e8e6;background:transparent}
            QMessageBox QPushButton {min-height:28px}
"""

class QMessageBox(QtMessageBox):
    @classmethod
    def _ask(cls,parent,title,text,icon,buttons,default):
        owner=parent
        while owner is not None and not hasattr(owner,'language'):
            owner=owner.parentWidget()
        lang=getattr(owner,'language',0)
        box=cls(parent)
        box.setOption(cls.Option.DontUseNativeDialog,True)
        box.setStyleSheet(DIALOG_STYLE)
        box.setWindowTitle(title)
        box.setTextFormat(Qt.PlainText)
        box.setText(text)
        box.setIcon(icon)
        box.setStandardButtons(buttons)
        for key,labels in ((cls.Ok,('确定','OK','確定')),
                           (cls.Yes,('是','Yes','はい')),
                           (cls.No,('否','No','いいえ'))):
            button=box.button(key)
            if button is not None:button.setText(labels[lang])
        box.setDefaultButton(default)
        box.setEscapeButton(default)
        try:
            box.exec()
            return box.standardButton(box.clickedButton()) if box.clickedButton() else default
        finally:
            box.deleteLater()

    @classmethod
    def warning(cls,parent,title,text):
        return cls._ask(parent,title,text,cls.Warning,cls.Ok,cls.Ok)

    @classmethod
    def question(cls,parent,title,text,buttons,default):
        return cls._ask(parent,title,text,cls.Question,buttons,default)
