# gui/panels.py
# Panneaux de l'interface : chemins, ROIs, paramètres, sortie

from pathlib import Path

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QGroupBox, QLabel, QLineEdit, QPushButton,
    QFileDialog, QListWidget, QListWidgetItem,
    QCheckBox, QComboBox, QAbstractItemView,
)
from PyQt5.QtCore import Qt, pyqtSignal

from core.io import load_correspondence, load_roi_json


# ---------------------------------------------------------------------------
# PathPanel — sélection des répertoires et fichiers
# ---------------------------------------------------------------------------

class PathPanel(QGroupBox):
    """Panneau de sélection des chemins (répertoires et fichiers)."""

    paths_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__("Chemins", parent)
        grid = QGridLayout(self)
        grid.setSpacing(6)

        self.base_edit   = self._row(grid, 0, "Répertoire de travail", dir_=True)
        self.roi_edit    = self._row(grid, 1, "Répertoire ROIs",        dir_=True)
        self.images_edit = self._row(grid, 2, "Répertoire images",      dir_=True)
        self.corr_edit   = self._row(grid, 3, "Correspondances CSV",    dir_=False)
        self.output_edit = self._row(grid, 4, "Répertoire sortie",      dir_=True)
        self.tilecfg_edit = self._row(grid, 6, "TileConfiguration (optionnel)", dir_=False)
        
        btn = QPushButton("⟳  Charger les infos")
        btn.clicked.connect(self.paths_changed)
        grid.addWidget(btn, 5, 0, 1, 3)

        # Mise à jour automatique des chemins par défaut quand la base change
        self.base_edit.textChanged.connect(self._fill_defaults)

    def _row(self, grid, row, label, dir_=True):
        grid.addWidget(QLabel(label), row, 0)
        edit = QLineEdit()
        grid.addWidget(edit, row, 1)
        btn = QPushButton("…")
        btn.setFixedWidth(28)
        if dir_:
            btn.clicked.connect(lambda _, e=edit: self._browse_dir(e))
        else:
            btn.clicked.connect(lambda _, e=edit: self._browse_file(e))
        grid.addWidget(btn, row, 2)
        return edit

    def _browse_dir(self, edit):
        d = QFileDialog.getExistingDirectory(
            self, "Sélectionner un répertoire",
            edit.text() or str(Path.home()))
        if d:
            edit.setText(d)

    def _browse_file(self, edit):
        f, _ = QFileDialog.getOpenFileName(
            self, "Sélectionner un fichier",
            edit.text() or str(Path.home()),
            "TXT (*.txt);;Tous (*)")
        if f:
            edit.setText(f)

    def _fill_defaults(self, base_text):
        if not base_text:
            return
        base = Path(base_text)
        if not self.roi_edit.text():
            self.roi_edit.setText(str(base / "rois"))
        if not self.images_edit.text():
            self.images_edit.setText(str(base / "images"))
        if not self.corr_edit.text():
            candidate = base / "correspondances.csv"
            if candidate.exists():
                self.corr_edit.setText(str(candidate))
        if not self.output_edit.text():
            self.output_edit.setText(str(base))

    def get_paths(self) -> dict:
        return {
            "base"      : self.base_edit.text(),
            "roi_dir"   : self.roi_edit.text(),
            "image_dir" : self.images_edit.text(),
            "corr_path" : self.corr_edit.text(),
            "output_dir": self.output_edit.text(),
            "tilecfg_path": self.tilecfg_edit.text()
        }


# ---------------------------------------------------------------------------
# ParamPanel — paramètres d'assemblage
# ---------------------------------------------------------------------------

class ParamPanel(QGroupBox):
    """Panneau des paramètres d'assemblage."""

    params_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__("Paramètres", parent)
        layout = QGridLayout(self)
        layout.setSpacing(6)

        layout.addWidget(QLabel("Pixel size (µm)"), 0, 0)
        self.ps_edit = QLineEdit("0.5")
        self.ps_edit.setFixedWidth(60)
        layout.addWidget(self.ps_edit, 0, 1)

        layout.addWidget(QLabel("Extension image"), 0, 2)
        self.ext_edit = QLineEdit("_stim.tif")
        layout.addWidget(self.ext_edit, 0, 3)

        layout.addWidget(QLabel("Filtre TYPE"), 1, 0)
        self.type_combo = QComboBox()
        self.type_combo.addItems(["STIM", "PIXE", ""])
        layout.addWidget(self.type_combo, 1, 1)

        self.merge_chk = QCheckBox("Fusionner les sessions")
        self.merge_chk.setChecked(False)
        layout.addWidget(self.merge_chk, 1, 2)

        self.stitch_chk = QCheckBox("Stitching intra-session")
        self.stitch_chk.setChecked(True)
        layout.addWidget(self.stitch_chk, 1, 3)

        for w in [self.type_combo, self.merge_chk, self.stitch_chk]:
            w.installEventFilter(self)
        self.type_combo.currentTextChanged.connect(self.params_changed)
        self.merge_chk.stateChanged.connect(self.params_changed)

    def get_params(self) -> dict:
        try:
            ps = float(self.ps_edit.text())
        except ValueError:
            ps = 0.5
        return {
            "pixel_size"    : ps,
            "img_ext"       : self.ext_edit.text(),
            "filter_type"   : self.type_combo.currentText(),
            "merge_sessions": self.merge_chk.isChecked(),
            "do_stitch"     : self.stitch_chk.isChecked(),
            "overlap_px"    : 40,
        }


# ---------------------------------------------------------------------------
# RoiPanel — liste des ROIs disponibles + samples
# ---------------------------------------------------------------------------

class RoiPanel(QGroupBox):
    """Panneau de sélection des ROIs et affichage des samples."""

    selection_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__("ROIs disponibles  (sélection multiple)", parent)
        layout = QVBoxLayout(self)

        self.roi_list = QListWidget()
        self.roi_list.setSelectionMode(QAbstractItemView.MultiSelection)
        self.roi_list.setMinimumHeight(160)
        self.roi_list.itemSelectionChanged.connect(self.selection_changed)
        layout.addWidget(self.roi_list)

        btn_row = QHBoxLayout()
        btn_all  = QPushButton("Tout sélectionner")
        btn_none = QPushButton("Désélectionner")
        btn_all.clicked.connect(self.roi_list.selectAll)
        btn_none.clicked.connect(self.roi_list.clearSelection)
        btn_row.addWidget(btn_all)
        btn_row.addWidget(btn_none)
        layout.addLayout(btn_row)

        # Sample (lecture seule)
        sample_group = QGroupBox("Sample (contraint par la ROI)")
        sample_layout = QVBoxLayout(sample_group)
        self.sample_label = QLabel("—")
        self.sample_label.setStyleSheet("color: #80ff80; font-weight: bold;")
        sample_layout.addWidget(self.sample_label)
        layout.addWidget(sample_group)

    def populate(self, roi_dir: str, log_fn=None) -> int:
        """Cherche les JSON dans roi_dir et remplit la liste."""
        self.roi_list.clear()
        json_files = sorted(Path(roi_dir).glob("*_metadata.json"))
        for jf in json_files:
            try:
                meta = load_roi_json(str(jf))
                item = QListWidgetItem(
                    f"{meta['roi_name']}  ({len(meta['roi_files'])} sous-ROIs)")
                item.setData(Qt.UserRole, str(jf))
                self.roi_list.addItem(item)
            except Exception as e:
                if log_fn:
                    log_fn(f"  ⚠ {jf.name} : {e}")
        return len(json_files)

    def update_sample(self, corr: dict, filter_type: str):
        """Met à jour le sample affiché selon les ROIs sélectionnées."""
        selected = self.roi_list.selectedItems()
        if not selected:
            self.sample_label.setText("—")
            return
        samples = set()
        for item in selected:
            meta = load_roi_json(item.data(Qt.UserRole))
            for roi_stem in meta["roi_files"]:
                if roi_stem in corr:
                    samples.add(corr[roi_stem]["sample"])
                    break
        self.sample_label.setText(", ".join(sorted(samples)) if samples else "—")

    def get_selected_jsons(self) -> list:
        return [item.data(Qt.UserRole)
                for item in self.roi_list.selectedItems()]


# ---------------------------------------------------------------------------
# OutputPanel — affichage du nom de fichier de sortie
# ---------------------------------------------------------------------------

class OutputPanel(QGroupBox):
    """Affiche le nom prévu du/des fichier(s) de sortie."""

    def __init__(self, parent=None):
        super().__init__("Fichier(s) de sortie", parent)
        layout = QVBoxLayout(self)
        self.label = QLabel("—")
        self.label.setStyleSheet(
            "color: #80ff80; font-family: monospace; font-size: 11px;")
        self.label.setWordWrap(True)
        layout.addWidget(self.label)

    def update(self, corr: dict, selected_jsons: list,
               filter_type: str, merge: bool, output_dir: str):
        if not selected_jsons:
            self.label.setText("—")
            return

        meta_list = [load_roi_json(j) for j in selected_jsons]

        def get_sample(meta):
            for roi_stem in meta["roi_files"]:
                if roi_stem in corr:
                    return corr[roi_stem]["sample"]
            return "unknown"

        if merge:
            sample    = get_sample(meta_list[0])
            roi_names = "_".join(m["roi_name"] for m in meta_list)
            names     = [f"mosaic_{sample}_{roi_names}_{filter_type}.tif"]
        else:
            names = [
                f"mosaic_{get_sample(m)}_{m['roi_name']}_{filter_type}.tif"
                for m in meta_list
            ]

        out = Path(output_dir) if output_dir else Path(".")
        self.label.setText("\n".join(str(out / n) for n in names))
