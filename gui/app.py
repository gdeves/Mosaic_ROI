# gui/app.py
# Fenêtre principale de l'application

from pathlib import Path

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout,
    QPushButton, QProgressBar, QTextEdit, QSplitter,
    QLabel, QMessageBox,
)
from PyQt5.QtCore import Qt, QThread

from core.io        import load_correspondence
from gui.panels     import PathPanel, ParamPanel, RoiPanel, OutputPanel
from gui.worker     import MosaicWorker
from gui.style      import APP_STYLE
import json

SETTINGS_FILE = Path.home() / ".mosaic_assembler.json"


class MosaicApp(QMainWindow):
    """Fenêtre principale de l'assembleur de mosaïques."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("MOSAIC ASSEMBLER")
        self.setMinimumSize(1100, 900)
        self.setStyleSheet(APP_STYLE)
        self._worker_thread = None
        self._corr_cache    = {}
        self._build_ui()
        self._load_settings()

    # -----------------------------------------------------------------------
    # Construction de l'UI
    # -----------------------------------------------------------------------

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setSpacing(8)
        root.setContentsMargins(12, 12, 12, 12)

        # Titre
        title = QLabel("◈  MOSAIC ASSEMBLER  ◈")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignCenter)
        root.addWidget(title)

        # Splitter principal
        splitter = QSplitter(Qt.Horizontal)
        root.addWidget(splitter)

        # ---- Panneau gauche ----
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setSpacing(8)
        left_layout.setContentsMargins(0, 0, 4, 0)

        self.path_panel   = PathPanel()
        self.param_panel  = ParamPanel()
        self.roi_panel    = RoiPanel()
        self.output_panel = OutputPanel()

        left_layout.addWidget(self.path_panel)
        left_layout.addWidget(self.param_panel)
        left_layout.addWidget(self.roi_panel)
        left_layout.addWidget(self.output_panel)

        self.run_btn = QPushButton("▶   LANCER L'ASSEMBLAGE")
        self.run_btn.setObjectName("run_btn")
        self.run_btn.clicked.connect(self._run)
        left_layout.addWidget(self.run_btn)

        self.progress = QProgressBar()
        self.progress.setValue(0)
        left_layout.addWidget(self.progress)
        left_layout.addStretch()

        splitter.addWidget(left)

        # ---- Panneau droit (console) ----
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(4, 0, 0, 0)

        log_label = QLabel("Console")
        log_label.setStyleSheet(
            "color: #6070a0; font-size: 10px; letter-spacing: 2px;")
        right_layout.addWidget(log_label)

        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        right_layout.addWidget(self.log_view)

        btn_clear = QPushButton("Effacer")
        btn_clear.clicked.connect(self.log_view.clear)
        btn_clear.setFixedWidth(80)
        right_layout.addWidget(btn_clear, alignment=Qt.AlignRight)

        splitter.addWidget(right)
        splitter.setSizes([560, 520])

        # ---- Connexions inter-panneaux ----
        self.path_panel.paths_changed.connect(self._load_info)
        self.roi_panel.selection_changed.connect(self._on_selection_changed)
        self.param_panel.params_changed.connect(self._on_selection_changed)

    # -----------------------------------------------------------------------
    # Slots
    # -----------------------------------------------------------------------

    def _log(self, msg: str):
        self.log_view.append(msg)
        self.log_view.verticalScrollBar().setValue(
            self.log_view.verticalScrollBar().maximum())

    def _load_info(self):
        paths = self.path_panel.get_paths()
        roi_dir   = paths["roi_dir"]
        corr_path = paths["corr_path"]

        if not roi_dir or not Path(roi_dir).exists():
            self._log("⚠ Répertoire ROIs introuvable")
            return

        n = self.roi_panel.populate(roi_dir, log_fn=self._log)
        self._log(f"→ {n} fichiers JSON trouvés")

        if corr_path and Path(corr_path).exists():
            try:
                filter_type = self.param_panel.get_params()["filter_type"] or None
                corr = load_correspondence(corr_path, filter_type=filter_type)
                self._corr_cache[corr_path] = corr
                samples = sorted(set(v["sample"] for v in corr.values()))
                self._log(f"→ {len(corr)} entrées CSV | "
                          f"samples : {', '.join(samples)}")
            except Exception as e:
                self._log(f"⚠ Erreur CSV : {e}")

    def _on_selection_changed(self):
        paths  = self.path_panel.get_paths()
        params = self.param_panel.get_params()
        corr_path   = paths["corr_path"]
        output_dir  = paths["output_dir"]
        filter_type = params["filter_type"]

        if corr_path not in self._corr_cache:
            if corr_path and Path(corr_path).exists():
                try:
                    self._corr_cache[corr_path] = load_correspondence(
                        corr_path, filter_type=filter_type or None)
                except Exception:
                    return
            else:
                return

        corr = self._corr_cache.get(corr_path, {})
        selected_jsons = self.roi_panel.get_selected_jsons()

        self.roi_panel.update_sample(corr, filter_type)
        self.output_panel.update(
            corr, selected_jsons, filter_type,
            params["merge_sessions"], output_dir)

    def _run(self):
        selected = self.roi_panel.get_selected_jsons()
        if not selected:
            QMessageBox.warning(self, "Attention",
                                "Sélectionnez au moins une ROI.")
            return

        paths  = self.path_panel.get_paths()
        params = self.param_panel.get_params()

        for key, label in [
            ("corr_path",  "Correspondances"),
            ("roi_dir",    "ROIs"),
            ("image_dir",  "Images"),
            ("output_dir", "Sortie"),
        ]:
            if not paths[key] or not Path(paths[key]).exists():
                QMessageBox.warning(
                    self, "Chemin manquant",
                    f"{label} : chemin invalide\n{paths[key]}")
                return

        worker_params = {
            "selected_jsons": selected,
            **paths,
            **params,
        }

        self.run_btn.setEnabled(False)
        self.progress.setValue(0)
        self._log("\n" + "═" * 50)
        self._log(f"LANCEMENT — {len(selected)} ROI(s)")
        self._log("═" * 50)

        self._save_settings()

        self._worker = MosaicWorker(worker_params)
        self._worker_thread = QThread()
        self._worker.moveToThread(self._worker_thread)
        self._worker_thread.started.connect(self._worker.run)
        self._worker.log.connect(self._log)
        self._worker.progress.connect(self.progress.setValue)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker_thread.start()

    def _on_finished(self):
        self._worker_thread.quit()
        self.run_btn.setEnabled(True)
        self.progress.setValue(100)
        self._log("\n✓ TERMINÉ")

    def _on_error(self, msg: str):
        self._worker_thread.quit()
        self.run_btn.setEnabled(True)
        self._log(f"\n✗ ERREUR :\n{msg}")
        


    def _load_settings(self):
        if SETTINGS_FILE.exists():
            try:
                with open(SETTINGS_FILE) as f:
                    settings = json.load(f)
                base = settings.get("last_base", "")
                if base:
                    self.path_panel.base_edit.setText(base)
                    self.path_panel.roi_edit.setText(settings.get("last_roi", ""))
                    self.path_panel.images_edit.setText(settings.get("last_images", ""))
                    self.path_panel.corr_edit.setText(settings.get("last_corr", ""))
                    self.path_panel.output_edit.setText(settings.get("last_output", ""))
            except Exception:
                pass
    
    def _save_settings(self):
        paths = self.path_panel.get_paths()
        with open(SETTINGS_FILE, "w") as f:
            json.dump({
                "last_base"   : paths["base"],
                "last_roi"    : paths["roi_dir"],
                "last_images" : paths["image_dir"],
                "last_corr"   : paths["corr_path"],
                "last_output" : paths["output_dir"],
            }, f)
