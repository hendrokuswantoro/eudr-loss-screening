# Copyright (c) 2026 Hendro Kuswantoro
"""Study area, analysis grid and source datasets."""
from rasterio.transform import from_origin

AOI_WGS84 = (104.60, -4.10, 105.08, -3.63)
CRS = "EPSG:32748"
PIXEL_M = 30
GRID_WEST, GRID_NORTH = 455580, 9598770
WIDTH, HEIGHT = 1777, 1732
TRANSFORM = from_origin(GRID_WEST, GRID_NORTH, PIXEL_M, PIXEL_M)
PIXEL_HA = PIXEL_M**2 / 10_000

CUTOFF_YEAR = 2020
LAST_YEAR = 2025
MIN_CANOPY = 30
MIN_PATCH_HA = 0.5

HANSEN = ("/vsicurl/https://storage.googleapis.com/earthenginepartners-hansen/"
          "GFC-2025-v1.13/Hansen_GFC-2025-v1.13_{layer}_00N_100E.tif")
WORLDCOVER = ("/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v100/2020/map/"
              "ESA_WorldCover_10m_2020_v100_{tile}_Map.tif")
WORLDCOVER_TILES = ("S06E102", "S06E105")
WORLDCOVER_TREE = 10
PALM_URL = "https://zenodo.org/records/13379129/files/GlobalOilPalm_OP-{layer}.zip?download=1"
PALM_MD5 = {"extent": "d81337e3b6016a3ba2e5a47274a6f646", "YoP": "7c7404d8ffd8d290c36c191c118b5ad1"}
PALM_CELL = 49357

SENTINEL = ("/vsicurl/https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/"
            "48/M/VA/{year}/{month}/{scene}/{band}.tif")
SCENES_2020 = ("S2B_48MVA_20200417_0_L2A", "S2B_48MVA_20200626_0_L2A",
               "S2B_48MVA_20200706_0_L2A", "S2A_48MVA_20201208_0_L2A")
SCENES_2025 = ("S2B_48MVA_20250720_0_L2A", "S2B_48MVA_20250809_0_L2A", "S2A_48MVA_20250826_0_L2A")
