"""Inputs for runs C, D and E: run B's file (HCDP basin-mean T and USGS Qobs) with rainfall replaced.
C: HCDP 250 m cell at Lyon. D: Lyon gauge. E: Lyon gauge assigned to the previous day (last day keeps its own value).
Days without the replacement source keep the basin-mean P; they fall before the model warm-up."""
import pandas as pd
from paths import ROOT, FP

b = pd.read_csv(ROOT / "data/model_input_hcdp250.csv", parse_dates=["Date"]).set_index("Date")
gauge = pd.read_csv(ROOT / "data/ref/original_airgr_input_filled.csv", parse_dates=["Date"]).set_index("Date").P
cell = pd.read_csv(FP / "data/hcdp/hcdp_lyon_daily_mm.csv", parse_dates=["Date"]).set_index("Date").HCDP_rainfall_mm
shifted = gauge.shift(-1, freq="D").combine_first(gauge)

for name, p in [("hcdp_lyon_point", cell), ("gauge_P_hcdp_pet", gauge), ("gauge_shifted", shifted)]:
    out = b.copy()
    out["P"] = p.reindex(out.index).combine_first(out.P)
    out.reset_index().assign(Date=lambda x: x.Date.dt.strftime("%Y-%m-%d")).to_csv(
        ROOT / f"data/model_input_{name}.csv", index=False)
    print(name, len(out), "rows")
