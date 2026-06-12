# core/stitching.py
# Stitching par phase correlation entre images voisines

import copy
from pathlib import Path

import numpy as np
import tifffile

from config import CROP_TOP, CROP_LEFT

from skimage.registration import phase_cross_correlation



def _load_arr(tif_path: str) -> np.ndarray:
    """Charge, croppe et rotate une image TIF."""
    arr = tifffile.imread(tif_path)
    arr = arr[CROP_TOP:-1, CROP_LEFT:]
    arr = np.rot90(arr, k=1)
    return arr.astype(np.float32)


# core/stitching.py
# Stitching par phase correlation entre images voisines




def refine_positions(all_entries: list, log_fn=None) -> list:
    entries = copy.deepcopy(all_entries)
    n = len(entries)
   
    for i in range(n):
        for j in range(i + 1, n):
            a, b = entries[i], entries[j]

            ox0 = max(a["x"], b["x"])
            oy0 = max(a["y"], b["y"])
            ox1 = min(a["x"] + a["w"], b["x"] + b["w"])
            oy1 = min(a["y"] + a["h"], b["y"] + b["h"])
            
            if log_fn:
                log_fn(f"  bbox overlap: ox=({ox0},{ox1}) oy=({oy0},{oy1}) "
                       f"a=({a['x']},{a['y']},{a['w']},{a['h']}) "
                       f"b=({b['x']},{b['y']},{b['w']},{b['h']})")
    
            if ox0 >= ox1 or oy0 >= oy1:
                continue

            arr_a = np.rot90(tifffile.imread(a["tif"])[1:, 1:], k=1).astype(float)
            arr_b = np.rot90(tifffile.imread(b["tif"])[1:, 1:], k=1).astype(float)

            ra = arr_a[oy0 - a["y"] : oy1 - a["y"], ox0 - a["x"] : ox1 - a["x"]]
            rb = arr_b[oy0 - b["y"] : oy1 - b["y"], ox0 - b["x"] : ox1 - b["x"]]

            if ra.size == 0 or rb.size == 0:
                continue

            mask_a = ra > 0
            mask_b = rb > 0

            if mask_a.sum() < 100 or mask_b.sum() < 100:
                if log_fn:
                    log_fn(f"  [SKIP] pas assez de pixels non-nuls : "
                           f"{Path(a['tif']).name} <-> {Path(b['tif']).name}")
                continue

            h = min(ra.shape[0], rb.shape[0])
            w = min(ra.shape[1], rb.shape[1])
            ra, rb = ra[:h, :w], rb[:h, :w]
            mask_a, mask_b = mask_a[:h, :w], mask_b[:h, :w]

            try:
                shift, error, _ = phase_cross_correlation(
                    ra, rb,
                    reference_mask=mask_a,
                    moving_mask=mask_b,
                    upsample_factor=10
                )

                if np.isnan(error):
                    if log_fn:
                       log_fn(f"  [SKIP err=nan] "
                              f"{Path(a['tif']).name} <-> {Path(b['tif']).name}")
                    
               

                dy, dx = int(round(shift[0])), int(round(shift[1]))
                if log_fn:
                    log_fn(f"  [stitch] {Path(a['tif']).name} <-> "
                           f"{Path(b['tif']).name} : shift=({dx},{dy}) err={error:.3f}")

                entries[j]["x"] += dx
                entries[j]["y"] += dy

            except Exception as e:
                if log_fn:
                    log_fn(f"  [stitch FAIL] "
                           f"{Path(a['tif']).name} <-> {Path(b['tif']).name} : {e}")

    return entries
