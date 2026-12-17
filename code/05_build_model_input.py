import pandas as pd
from paths import ROOT
f = pd.read_csv(f"{ROOT}/data/forcing_hcdp_basin.csv", parse_dates=["Date"])
q = pd.read_csv(f"{ROOT}/data/ref/original_airgr_input_filled.csv", parse_dates=["Date"])[["Date", "Qobs"]]
m = f[["Date", "P", "Tmin", "Tmax", "P_interp_flag"]].merge(q, on="Date", how="left")
m = m[m["Date"] <= "2026-03-02"]
m[["Date", "P", "Tmin", "Tmax", "Qobs"]].assign(Date=lambda x: x.Date.dt.strftime("%Y-%m-%d")).round(4).to_csv(f"{ROOT}/data/model_input_hcdp250.csv", index=False)
print(len(m), "rows; Qobs NA:", int(m.Qobs.isna().sum()), "; P interpolated days:", int(m.P_interp_flag.sum()))
