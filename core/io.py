# core/io.py
# Fonctions de lecture des fichiers ROI, JSON et correspondances

import json
import csv
from pathlib import Path


def load_correspondence(filepath: str, filter_type: str | None = None) -> dict:
    """
    Lit le CSV avec header. Retourne dict { roi_stem -> {mpa, sample, type} }.
    Colonnes attendues : ROI, MPA, Sample, TYPE.
    Si filter_type est spécifié, seules les lignes avec TYPE == filter_type sont gardées.
    """
    mapping = {}
    with open(filepath, newline="") as f:
        sample = f.read(2048)
        f.seek(0)
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        reader  = csv.DictReader(f, dialect=dialect)
        for row in reader:
            roi       = row.get("ROI",    "").strip()
            mpa       = row.get("MPA",    "").strip()
            sample_val = row.get("Sample", "").strip()
            type_     = row.get("TYPE",   "").strip()
            if roi and mpa and (filter_type is None or type_ == filter_type):
                mapping[roi] = {"mpa": mpa, "sample": sample_val, "type": type_}
    return mapping


def load_roi_json(json_path: str) -> dict:
    """
    Lit un fichier metadata JSON de ROI principale.
    Retourne : nbx, nby, step_um, roi_files, stage_x, stage_y, roi_name.
    """
    with open(json_path) as f:
        data = json.load(f)

    nbx      = data["geometry"]["grid_size"]["nbx"]
    nby      = data["geometry"]["grid_size"]["nby"]
    step_um  = data["geometry"]["step_size_um"]
    roi_files = [Path(p.replace("\\", "/")).stem
                 for p in data["files"]["data_files"]]
    stage_x  = data["scan_parameters"].get("Stage position X", 0.0)
    stage_y  = data["scan_parameters"].get("Stage position Y", 0.0)
    roi_name = data.get("roi_name",
                        Path(json_path).stem.replace("_metadata", ""))

    return {
        "nbx"      : nbx,
        "nby"      : nby,
        "step_um"  : step_um,
        "roi_files": roi_files,
        "stage_x"  : stage_x,
        "stage_y"  : stage_y,
        "roi_name" : roi_name,
    }


def parse_sub_header(txt_path: str) -> dict:
    """
    Lit les 2 premières lignes d'un fichier sub_XX.txt.
    Retourne : x_um, y_um, width_um, height_um, pixel_size.
    """
    with open(txt_path) as f:
        keys   = f.readline().strip().split('\t')
        values = f.readline().strip().split('\t')

    keys   = [k.strip() for k in keys]
    values = [v.strip() for v in values]
    row    = {keys[i]: float(values[i])
              for i in range(min(len(keys), len(values)))}

    return {
        "x_um"      : row["ROI_X"],
        "y_um"      : row["ROI_y"],
        "width_um"  : row["Width (um)"],
        "height_um" : row["Height (um)"],
        "pixel_size": row["Pixel size (um)"],
    }

def load_tile_configuration(filepath: str) -> list:
    """
    Lit un fichier TileConfiguration.txt (format Fiji).
    Retourne une liste de dicts {tif, x, y}.
    """
    entries = []
    with open(filepath) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("dim"):
                continue
            # format : nom.tif; ; (x, y)
            parts = line.split(";")
            if len(parts) < 3:
                continue
            name = parts[0].strip()
            coords = parts[2].strip().strip("()")
            x, y = [float(v.strip()) for v in coords.split(",")]
            entries.append({"name": name, "x": int(round(x)), "y": int(round(y))})
    return entries
