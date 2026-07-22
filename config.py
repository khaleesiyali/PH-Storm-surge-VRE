import os

DATA_DIR = os.environ.get("DATA_DIR", "data")
OUT_DIR = os.environ.get("OUT_DIR", "outputs")

EMS_BUILDINGS = os.path.join(
    DATA_DIR, "cebu-odette-vector",
    "EMSR556_AOI02_GRA_PRODUCT_builtUpP_r1_v1.shp")
EMS_HYDRO = os.path.join(
    DATA_DIR, "cebu-odette-vector",
    "EMSR556_AOI02_GRA_PRODUCT_hydrographyL_r1_v1.shp")
NOAH_FLOOD = os.path.join(DATA_DIR, "100yrsCebu", "PH072200000_FH_100yr.shp")
SSA_FILES = {
    n: os.path.join(DATA_DIR, f"Cebu{n}", f"Cebu_StormSurge_{n}.shp")
    for n in ["SSA1", "SSA2", "SSA3", "SSA4"]
}

WORKING_CRS = 32651  # UTM 51N, metres

TEAL, DARK, RED, GREY, LIGHT = "#1C8C7D", "#0F4C44", "#cc0000", "#5C6B66", "#ABD7CF"


def ensure_out():
    os.makedirs(OUT_DIR, exist_ok=True)
    return OUT_DIR


def save(fig, name):
    ensure_out()
    path = os.path.join(OUT_DIR, name)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    print("saved", path)
    return path


def require_data():
    missing = [p for p in [EMS_BUILDINGS, EMS_HYDRO, NOAH_FLOOD, *SSA_FILES.values()]
               if not os.path.exists(p)]
    if missing:
        raise FileNotFoundError(
            "Missing input shapefiles:\n  " + "\n  ".join(missing) +
            f"\n\nSet DATA_DIR (currently '{DATA_DIR}') to the folder that "
            "contains them. See README.md for the expected layout.")
