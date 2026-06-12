# gui/style.py
# Feuille de style Qt pour l'application

APP_STYLE = """
QMainWindow, QWidget {
    background: #1a1a2e;
    color: #e0e0e0;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 12px;
}
QGroupBox {
    border: 1px solid #4a4a6a;
    border-radius: 6px;
    margin-top: 10px;
    padding: 8px;
    font-weight: bold;
    color: #a0a0ff;
    font-size: 11px;
    letter-spacing: 1px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 6px;
}
QLineEdit {
    background: #0f0f1a;
    border: 1px solid #3a3a5a;
    border-radius: 4px;
    padding: 4px 8px;
    color: #c0d0ff;
    selection-background-color: #4040aa;
}
QLineEdit:focus { border: 1px solid #7070ff; }
QPushButton {
    background: #2a2a4a;
    border: 1px solid #5050aa;
    border-radius: 4px;
    padding: 5px 14px;
    color: #c0c0ff;
    font-weight: bold;
}
QPushButton:hover  { background: #3a3a6a; border-color: #8080ff; }
QPushButton:pressed { background: #1a1a3a; }
QPushButton#run_btn {
    background: #1a3a6a;
    border: 1px solid #4080ff;
    color: #80c0ff;
    font-size: 13px;
    padding: 8px 24px;
}
QPushButton#run_btn:hover { background: #2a4a8a; }
QListWidget {
    background: #0f0f1a;
    border: 1px solid #3a3a5a;
    border-radius: 4px;
    color: #c0d0ff;
}
QListWidget::item:selected { background: #2a2a6a; color: #ffffff; }
QListWidget::item:hover    { background: #1a1a4a; }
QTextEdit {
    background: #0a0a14;
    border: 1px solid #2a2a4a;
    border-radius: 4px;
    color: #80ff80;
    font-family: 'Consolas', monospace;
    font-size: 11px;
}
QProgressBar {
    background: #0f0f1a;
    border: 1px solid #3a3a5a;
    border-radius: 4px;
    text-align: center;
    color: #c0d0ff;
    height: 18px;
}
QProgressBar::chunk { background: #3060c0; border-radius: 3px; }
QComboBox {
    background: #0f0f1a;
    border: 1px solid #3a3a5a;
    border-radius: 4px;
    padding: 4px 8px;
    color: #c0d0ff;
}
QComboBox::drop-down { border: none; }
QComboBox QAbstractItemView {
    background: #1a1a2e;
    color: #c0d0ff;
    selection-background-color: #2a2a6a;
}
QCheckBox { color: #c0d0ff; spacing: 6px; }
QCheckBox::indicator {
    width: 14px; height: 14px;
    border: 1px solid #5050aa;
    border-radius: 3px;
    background: #0f0f1a;
}
QCheckBox::indicator:checked { background: #4060c0; }
QLabel         { color: #a0b0d0; }
QLabel#title   {
    color: #8090ff;
    font-size: 18px;
    font-weight: bold;
    letter-spacing: 3px;
}
QSplitter::handle { background: #3a3a5a; width: 2px; }
"""
