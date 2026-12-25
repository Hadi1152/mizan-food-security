"""تنزيل المصادر وحفظها في data/raw مع تاريخ التنزيل. التشغيل: python -m src.download"""
import gzip
import io
import json
from datetime import date

import pandas as pd
import requests

from . import config as c
from . import worldbank


def fetch(url, path, params=None):
    r = requests.get(url, params=params, timeout=300)
    r.raise_for_status()
    path.write_bytes(gzip.compress(r.content) if path.suffix == ".gz" else r.content)
    print(f"{path.name}: {len(r.content) / 1e6:.1f} MB")


def world_bank():
    """ملف البنك الدولي كبير (53 MB)، فنحفظ منه أعمدة السلع الخمس وسعر الصرف فقط."""
    raw = {k: io.BytesIO(requests.get(c.URLS[k], timeout=300).content) for k in ("wb_food", "wb_fx")}
    slim_world_bank(raw["wb_food"], raw["wb_fx"])


def slim_world_bank(food, fx):
    key = ["geo_id", "DATES"]
    names = list(worldbank.COLUMNS)
    d = pd.read_csv(food, usecols=["adm1_name", "mkt_name", *key, *names, *("c_" + n for n in names)])
    x = pd.read_csv(fx, usecols=[*key, "c_exchange_rate_unofficial"])
    d.merge(x, on=key, how="left").to_csv(c.WB_FILE, index=False)


def main():
    c.RAW.mkdir(parents=True, exist_ok=True)
    fetch(c.URLS["wheat"], c.WHEAT_FILE)
    fetch(c.URLS["wfp"], c.WFP_FILE)
    world_bank()
    for name, (lat, lon) in c.STATIONS.items():
        fetch(c.URLS["power"], c.RAW / f"power_daily_{name}.csv", {
            "parameters": "PRECTOTCORR,T2M,T2M_MAX", "community": "AG", "latitude": lat,
            "longitude": lon, "start": c.CLIMATE_START, "end": c.CLIMATE_END, "format": "CSV"})
    today = date.today().isoformat()
    c.SOURCES.write_text(json.dumps({"downloaded": today}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
