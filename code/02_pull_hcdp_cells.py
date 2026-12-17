import csv, json, os, sys, time
import urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor

from paths import ROOT
KEY = os.environ["HCDP_KEY"]
BASE = "https://api.hcdp.ikewai.org/raster/timeseries"
RAW = f"{ROOT}/data/hcdp_cells/raw"
os.makedirs(RAW, exist_ok=True)
START, END = "2011-01-01", sys.argv[1] if len(sys.argv) > 1 else "2026-12-14"

VARS = {
    "rain": {"datatype": "rainfall", "production": "new", "period": "day"},
    "tmin": {"datatype": "temperature", "aggregation": "min", "period": "day"},
    "tmax": {"datatype": "temperature", "aggregation": "max", "period": "day"},
}

def fetch(cell, var):
    out = f"{RAW}/{int(cell['cell_id']):03d}_{var}.json"
    if os.path.exists(out):
        return out
    q = {"start": START, "end": END, "lat": float(cell["lat"]), "lng": float(cell["lng"]), "extent": "statewide", **VARS[var]}
    req = urllib.request.Request(f"{BASE}?{urllib.parse.urlencode(q)}", headers={"Authorization": f"Bearer {KEY}"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                body = r.read().decode()
            json.loads(body)
            open(out, "w").write(body)
            return out
        except Exception as e:
            err = e; time.sleep(2 + 3 * attempt)
    raise RuntimeError(f"{cell['cell_id']} {var}: {err}")

cells = list(csv.DictReader(open(f"{ROOT}/data/hcdp_cells/cells.csv")))
jobs = [(c, v) for c in cells for v in VARS]
with ThreadPoolExecutor(max_workers=8) as ex:
    for i, _ in enumerate(ex.map(lambda j: fetch(*j), jobs), 1):
        if i % 50 == 0 or i == len(jobs):
            print(f"{i}/{len(jobs)}", flush=True)
