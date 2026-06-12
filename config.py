# config.py
# Constantes globales du projet

PIXEL_SIZE   = 0.5      # µm/pixel
IMG_EXT      = "_stim.tif"
FILTER_TYPE  = "STIM"   # "STIM", "PIXE", ou "" pour tout
BACKGROUND   = 0        # valeur de fond du canevas
OVERLAP_PX   = 30       # overlap théorique entre sous-ROIs (pixels)
CROP_TOP     = 1        # lignes à supprimer en haut de chaque image
CROP_LEFT    = 2       # colonnes à supprimer à gauche de chaque image
