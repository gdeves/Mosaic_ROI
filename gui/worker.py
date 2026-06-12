# gui/worker.py
# Worker QThread pour l'assemblage en arrière-plan

from pathlib import Path
import config
from PyQt5.QtCore import QObject, pyqtSignal
import tifffile
import numpy as np
from core.io       import load_correspondence, load_roi_json
from core.assembler import collect_entries, assemble_mosaic,write_tile_configuration
from core.stitching import refine_positions


class MosaicWorker(QObject):
    """
    Exécute l'assemblage dans un thread séparé pour ne pas bloquer l'UI.

    Signaux
    -------
    log(str)      : message de log
    progress(int) : avancement 0-100
    finished()    : assemblage terminé sans erreur
    error(str)    : traceback en cas d'erreur
    """

    log      = pyqtSignal(str)
    progress = pyqtSignal(int)
    finished = pyqtSignal()
    error    = pyqtSignal(str)

    def __init__(self, params: dict):
        super().__init__()
        self.params = params

    def run(self):
        try:
            self._run()
            self.finished.emit()
        except Exception:
            import traceback
            self.error.emit(traceback.format_exc())

    def _run(self):
        p = self.params

        corr = load_correspondence(
            p["corr_path"],
            filter_type=p["filter_type"] or None,
        )
        self.log.emit(f"Correspondance : {len(corr)} entrées "
                      f"(filtre={p['filter_type']})")

        selected_jsons = p["selected_jsons"]
        pixel_size     = p["pixel_size"]
        img_ext        = p["img_ext"]
        roi_dir        = p["roi_dir"]
        image_dir      = p["image_dir"]
        output_dir     = p["output_dir"]
        merge          = p["merge_sessions"]
        do_stitch      = p.get("do_stitch", False)
        overlap_px     = p.get("overlap_px", 20)

        meta0 = load_roi_json(selected_jsons[0]) if selected_jsons else None

        session_entries = []
        meta_list       = []
        


        # ---- Collecte + stitching intra-session ----
        for idx, json_path in enumerate(selected_jsons):
            meta = load_roi_json(json_path)
            meta_list.append(meta)
            self.log.emit(f"\n[Session {idx+1}] {meta['roi_name']} "
                          f"— {len(meta['roi_files'])} sous-ROIs")

            offset_x, offset_y = 0, 0
            if idx > 0 and merge and meta0:
                offset_x = int(round(
                    (meta["stage_x"] - meta0["stage_x"]) * 1000 / pixel_size))
                offset_y = int(round(
                    (meta0["stage_y"] - meta["stage_y"]) * 1000 / pixel_size))
                self.log.emit(f"  Offset stage : dx={offset_x}px  dy={offset_y}px")

            #Récupération des positions relatives des images via tileconfig
            tilecfg_path = p.get("tilecfg_path", "")
            
            if tilecfg_path and Path(tilecfg_path).exists() and not do_stitch:
                from core.io import load_tile_configuration
                tile_entries = load_tile_configuration(tilecfg_path)
                # Fusionner les positions avec les chemins tif depuis corr
                image_dir = p["image_dir"]
                img_ext   = p["img_ext"]
                entries = []
                for t in tile_entries:
                    # Retrouver le chemin complet
                    tif_path = Path(image_dir) / t["name"]
                    if not tif_path.exists():
                        # Essayer sans extension
                        stem = Path(t["name"]).stem
                        tif_path = Path(image_dir) / (stem + img_ext)
                    if tif_path.exists():
                        # Lire la taille depuis le fichier
                        arr = tifffile.imread(str(tif_path))
                        arr = np.rot90(arr[config.CROP_TOP:, config.CROP_LEFT:], k=1)
                        h, w = arr.shape
                        entries.append({"tif": str(tif_path),
                                        "x": t["x"], "y": t["y"],
                                        "w": w, "h": h})
                self.log.emit(f"  {len(entries)} images chargées depuis TileConfiguration")
            else:

                entries = collect_entries(
                    json_path, corr, roi_dir, image_dir, img_ext,
                    pixel_size, offset_x=offset_x, offset_y=offset_y,
                    log_fn=self.log.emit,
                )
            self.log.emit(f"  {len(entries)} images trouvées")

            if do_stitch and len(entries) > 1:
                self.log.emit("  Stitching intra-session...")
                entries = refine_positions(entries, 
                                           log_fn=self.log.emit)

            session_entries.append(entries)
            self.progress.emit(int((idx + 1) / len(selected_jsons) * 60))
            
        #Export du fichier de configuration
        filter_type = p["filter_type"]
        for idx, (entries, meta) in enumerate(zip(session_entries, meta_list)):
            sample   = self._get_sample(corr, meta)
            roi_name = meta["roi_name"]
            tile_cfg_path = str(Path(output_dir) /
                                f"TileConfiguration_{sample}_{roi_name}_{filter_type}.txt")
            write_tile_configuration(entries, tile_cfg_path, log_fn=self.log.emit)
        write_tile_configuration(entries, tile_cfg_path, log_fn=self.log.emit)

        # ---- Assemblage ----
        if merge:
            all_entries = [e for s in session_entries for e in s]
            roi_names   = "_".join(m["roi_name"] for m in meta_list)
            sample      = self._get_sample(corr, meta_list[0])
            out_path    = str(Path(output_dir) /
                              f"mosaic_{sample}_{roi_names}_{p['filter_type']}.tif")
            self.log.emit(f"\nAssemblage fusionné → {Path(out_path).name}")
            assemble_mosaic(all_entries, out_path, log_fn=self.log.emit)
            self.progress.emit(100)
        else:
            for idx, (entries, meta) in enumerate(zip(session_entries, meta_list)):
                sample   = self._get_sample(corr, meta)
                out_path = str(Path(output_dir) /
                               f"mosaic_{sample}_{meta['roi_name']}"
                               f"_{p['filter_type']}.tif")
                self.log.emit(f"\nAssemblage session {idx+1} → {Path(out_path).name}")
                assemble_mosaic(entries, out_path, log_fn=self.log.emit)
                self.progress.emit(60 + int((idx + 1) / len(session_entries) * 40))

    @staticmethod
    def _get_sample(corr: dict, meta: dict) -> str:
        for roi_stem in meta["roi_files"]:
            if roi_stem in corr:
                return corr[roi_stem]["sample"]
        return "unknown"
