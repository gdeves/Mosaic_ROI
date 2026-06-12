# main.py
# Point d'entrée de l'application

import sys
from PyQt5.QtWidgets import QApplication
from gui.app import MosaicApp
import os
os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = ""


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = MosaicApp()
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
