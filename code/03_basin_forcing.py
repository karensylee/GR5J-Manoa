import csv, json, glob, os
import numpy as np
import pandas as pd

from paths import ROOT
RAW = f"{ROOT}/data/hcdp_cells/raw"
cells = pd.read_csv(f"{ROOT}/data/hcdp_cells/cells.csv")
ids = cells["cell_id"].tolist()
VARS = {"rain": "P", "tmin": "Tmin", "tmax": "Tmax"}

frames = {}
for var, name in VARS.items():
    cols = {}
    for cid in ids:
        d = json.load(open(f"{RAW}/{cid:03d}_{var}.json"))
        cols[cid] = pd.Series({k[:10]: v for k, v in d.items()}, dtype=float)
    m = pd.DataFrame(cols)
    m.index = pd.to_datetime(m.index)
    frames[name] = m

idx = pd.date_range(min(f.index.min() for f in frames.values()), max(f.index.max() for f in frames.values()), freq="D")
out = pd.DataFrame(index=idx)
for name, m in frames.items():
    m = m.reindex(idx)
    out[name] = m.mean(axis=1, skipna=True)
    out[f"{name}_n_cells_missing"] = m.isna().sum(axis=1)
    if name == "P":
        out["P_min_cell"] = m.min(axis=1)
        out["P_max_cell"] = m.max(axis=1)

out["P_interp_flag"] = out["P"].isna().astype(int)
out["P"] = out["P"].interpolate(method="linear", limit=3)
out.index.name = "Date"
out = out.reset_index()
out["Date"] = out["Date"].dt.strftime("%Y-%m-%d")
out.round(4).to_csv(f"{ROOT}/data/forcing_hcdp_basin.csv", index=False)

print("days:", len(out), out["Date"].iloc[0], "to", out["Date"].iloc[-1])
print("missing basin-mean days  P:", int(out["P"].isna().sum()), " Tmin:", int(out["Tmin"].isna().sum()), " Tmax:", int(out["Tmax"].isna().sum()))
print("cells with any missing day (P/Tmin/Tmax):", int((out["P_n_cells_missing"] > 0).sum()), int((out["Tmin_n_cells_missing"] > 0).sum()), int((out["Tmax_n_cells_missing"] > 0).sum()))
print("Tmin>Tmax days:", int((out["Tmin"] > out["Tmax"]).sum()))
ann = out.assign(y=out["Date"].str[:4]).groupby("y").agg(P=("P", "sum"), n=("P", "count"), Tmin=("Tmin", "mean"), Tmax=("Tmax", "mean"))
print(ann.round(1).to_string())
