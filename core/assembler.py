# core/assembler.py
# Collecte des entrées et assemblage du canevas mosaïque

import copy
from pathlib import Path

import numpy as np
import tifffile

from core.io import load_roi_json, parse_sub_header
from config import CROP_TOP, CROP_LEFT


def collect_entries(
    json_path  : str,
    corr       : dict,
    roi_dir    : str,
    image_dir  : str,
    img_ext    : str,
    pixel_size : float | None,
    offset_x   : int = 0,
    offset_y   : int = 0,
    log_fn     = None,
) -> list:
    """
    Itère sur les sous-ROIs d'un JSON, cherche chaque ROI dans le dict de
    correspondance, et retourne la liste des entrées (tif, x, y, w, h).

    Parameters
    ----------
    json_path  : chemin vers ROI_XXX_metadata.json
    corr       : dict { roi_stem -> {mpa, sample, type} }
    roi_dir    : répertoire contenant les fichiers sub_XX.txt
    image_dir  : répertoire contenant les images .tif
    img_ext    : extension des images (ex: "_stim.tif")
    pixel_size : résolution en µm/pixel (None = lu depuis le header)
    offset_x   : décalage en pixels sur x (offset de stage)
    offset_y   : décalage en pixels sur y (offset de stage)
    log_fn     : fonction de log optionnelle (ex: print)
    """
    meta     = load_roi_json(json_path)
    nbx, nby = meta["nbx"], meta["nby"]
    cx, cy   = nbx / 2.0, nby / 2.0
    roi_base = Path(roi_dir)
    img_base = Path(image_dir)

    entries = []
    for roi_stem in meta["roi_files"]:
        if roi_stem not in corr:
            if log_fn:
                log_fn(f"  [SKIP] {roi_stem} absent de la correspondance")
            continue

        img_stem = corr[roi_stem]["mpa"]
        txt_path = roi_base / (roi_stem + ".txt")
        tif_path = img_base / (img_stem + img_ext)

        if not txt_path.exists():
            if log_fn:
                log_fn(f"  [WARN] ROI txt introuvable : {txt_path}")
            continue
        if not tif_path.exists():
            if log_fn:
                log_fn(f"  [WARN] Image introuvable   : {tif_path}")
            continue

        hdr  = parse_sub_header(str(txt_path))
        ps   = pixel_size or hdr["pixel_size"]
        w_px = int(round(hdr["width_um"]  / ps))
        h_px = int(round(hdr["height_um"] / ps))
        x_px = int(round(cx + hdr["x_um"] / ps)) + offset_x
        y_px = int(round(cy - hdr["y_um"] / ps - hdr["height_um"] / ps)) + offset_y

        entries.append({
            "tif": str(tif_path),
            "x"  : x_px, "y": y_px,
            "w"  : w_px, "h": h_px,
        })
        if log_fn:
            log_fn(f"  {(img_stem + img_ext):35s}  "
                   f"pos=({x_px:5d},{y_px:5d})  taille=({w_px}x{h_px})")

    return entries


def assemble_mosaic(
    all_entries : list,
    output_path : str,
    background  : int = 0,
    log_fn      = None,
) -> None:
    """
    Assemble les entrées sur un canevas 2D 16 bits et sauvegarde en TIFF.

    Parameters
    ----------
    all_entries : liste de dicts {tif, x, y, w, h}
    output_path : chemin de sortie
    background  : valeur de fond (0 = noir)
    log_fn      : fonction de log optionnelle
    """
    if not all_entries:
        if log_fn:
            log_fn("[ERREUR] Aucune entrée valide.")
        return

    entries = copy.deepcopy(all_entries)

    # Décalage si positions négatives
    min_x = min(e["x"] for e in entries)
    min_y = min(e["y"] for e in entries)
    if min_x < 0:
        for e in entries: e["x"] -= min_x
    if min_y < 0:
        for e in entries: e["y"] -= min_y

    canvas_w = max(e["x"] + e["w"] for e in entries)
    canvas_h = max(e["y"] + e["h"] for e in entries)

    dtype = tifffile.imread(entries[0]["tif"]).dtype
    if log_fn:
        log_fn(f"  Canevas : {canvas_w} x {canvas_h} px | dtype={dtype}")

    canvas = np.full((canvas_h, canvas_w), background, dtype=dtype)

    placed = 0
    for e in entries:
        arr = tifffile.imread(e["tif"])
        arr = arr[CROP_TOP:, CROP_LEFT:]   # crop bords noirs
        arr = np.rot90(arr, k=1)             # rotation 90° antihoraire

        ah, aw = arr.shape
        if (aw, ah) != (e["w"], e["h"]):
            from PIL import Image as _PIL
            arr = np.array(
                _PIL.fromarray(arr).resize((e["w"], e["h"]), _PIL.LANCZOS)
            )

        x0, y0 = e["x"], e["y"]
        h, w   = arr.shape
        x1, y1 = x0 + w, y0 + h

        if x0 >= canvas_w or y0 >= canvas_h or x1 <= 0 or y1 <= 0:
            if log_fn:
                log_fn(f"  [SKIP hors canevas] {Path(e['tif']).name}")
            continue

        x0c, y0c = max(x0, 0), max(y0, 0)
        x1c, y1c = min(x1, canvas_w), min(y1, canvas_h)
        canvas[y0c:y1c, x0c:x1c] = arr[
            y0c - y0 : y0c - y0 + (y1c - y0c),
            x0c - x0 : x0c - x0 + (x1c - x0c)
        ]
        placed += 1

    if log_fn:
        log_fn(f"  {placed}/{len(entries)} images collées.")

    tifffile.imwrite(output_path, canvas)
    if log_fn:
        log_fn(f"  Sauvegardé → {output_path}")
        
def write_tile_configuration(entries: list, output_path: str, log_fn=None) -> None:
    lines = [
        "# Fiji TileConfiguration",
        "# Généré automatiquement depuis les fichiers ROI",
        "dim = 2",
        "",
    ]
    for e in entries:
        name = Path(e["tif"]).name
        lines.append(f"{name}; ; ({e['x']:.1f}, {e['y']:.1f})")
    Path(output_path).write_text("\n".join(lines))
    if log_fn:
        log_fn(f"  TileConfiguration → {output_path}")
