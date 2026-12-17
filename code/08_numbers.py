"""Every data value in paper_v2 comes from here: writes paper_v2/numbers.tex, paper_v2/tables/*.tex
and output/v2_stats/*.csv (derived series used by the figures)."""
import json, math
from pathlib import Path
import numpy as np, pandas as pd
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import unary_union

from paths import ROOT, GIS, FP, HW10, HW12
OUT, V2 = ROOT / "output", ROOT / "paper_v2"
STATS = OUT / "v2_stats"
for p in (V2 / "tables", STATS):
    p.mkdir(parents=True, exist_ok=True)

M = {}


def num(x, nd=0):
    s = f"{abs(x):,.{nd}f}"
    return ("\\ensuremath{-}" if x < 0 and float(s.replace(",", "")) != 0 else "") + s


def put(name, val, nd=None):
    assert name.isalpha() and name not in M, name
    M[name] = val if nd is None else num(val, nd)


def pct(x, nd=0):
    return num(x, nd) + "\\%"


def latex_date(d):
    return pd.Timestamp(d).strftime("%-d %B %Y")


# ---------------- HW10 watershed ----------------
r10 = json.load(open(HW10 / "work/results.json"))
put("areaDEM", r10["area_km2_flowacc"], 2)
put("areaCells", r10["flowacc_cells_at_pour_point"], 0)
put("areaUSGSmi", r10["usgs_area_mi2"], 2)
put("areaUSGS", r10["usgs_area_km2"], 2)
put("areaDiff", pct(r10["area_diff_pct"], 1))
put("streamThreshold", r10["stream_threshold"], 0)
put("streamKm", r10["stream_km_in_watershed"][str(r10["stream_threshold"])], 1)
put("nhdKm", r10["nhd_km_in_watershed"], 1)
put("snapOffset", r10["snap_offset_m"], 0)
put("demCell", r10["cell_size_m"], 0)

ds = pd.read_csv(FP / "data/data_summary.csv")
dsv = lambda s, i: ds.loc[(ds.section == s) & (ds.item == i), "value"].iloc[0]
for k, i in [("elevMin", "elevation_min"), ("elevMean", "elevation_mean"), ("elevMedian", "elevation_median"), ("elevMax", "elevation_max")]:
    put(k, float(dsv("watershed", i)), 0)
put("latPET", dsv("watershed", "centroid_latitude_for_PET"))
put("gaugeLat", float(dsv("Q_gauge", "latitude")), 3)
put("gaugeLon", -float(dsv("Q_gauge", "longitude")), 3)
put("lyonElev", float(dsv("P_station", "elevation")), 0)
put("lyonToGauge", float(dsv("P_station", "distance_to_gauge")), 2)
put("recStart", latex_date(dsv("period", "start")))
put("recEnd", latex_date(dsv("period", "end")))
put("recDays", int(dsv("period", "days")), 0)
put("missP", int(dsv("missing_days", "P")), 0)
put("missPpct", pct(100 * int(dsv("missing_days", "P")) / int(dsv("period", "days")), 1))
put("missT", int(dsv("missing_days", "Tmax")), 0)
put("missTpct", pct(100 * int(dsv("missing_days", "Tmax")) / int(dsv("period", "days")), 1))
put("missQ", int(dsv("missing_days", "Qobs")), 0)
put("provFrom", latex_date(dsv("Q_gauge", "provisional_from")))

gf = pd.read_csv(FP / "output/gap_fill_summary.csv")
for per, P in [("cal", "Cal"), ("val", "Val")]:
    g = gf[gf.period == per]
    put("fillObs" + P, pct(g[(g.variable == "P") & (g.method == "observed")].pct.sum(), 1))
    put("fillMD" + P, pct(g[(g.variable == "P") & (g.method == "multi-day total spread")].pct.sum(), 1))
    put("fillNb" + P, pct(g[(g.variable == "P") & g.method.str.startswith("scaled")].pct.sum(), 1))
    put("fillT" + P, pct(g[(g.variable != "P") & (g.method != "observed")].pct.sum(), 1))

grad = pd.read_csv(FP / "data/precip_gradient.csv").set_index("id")
for k, sid in [("UH", "USC00518815"), ("ManoaLow", "USC00516122"), ("Pauoa", "USC00517810")]:
    put("grad" + k + "Elev", grad.loc[sid, "elev_m"], 0)
    put("grad" + k + "P", grad.loc[sid, "annual_P_mm"], 0)
    put("grad" + k + "Ratio", pct(100 * grad.loc[sid, "ratio_to_lyon"]))

# ---------------- HW12 discharge and baseflow ----------------
d12 = pd.read_csv(HW12 / "output/discharge_summary.csv").set_index("statistic")["value"]
put("hwStart", latex_date(d12["Record start"]))
put("hwEnd", latex_date(d12["Record end"]))
put("hwDays", int(d12["Days with data"]), 0)
put("hwMissing", int(d12["Missing days in record"]), 0)
for k, s in [("hwMean", "Mean"), ("hwMax", "Max"), ("hwMin", "Min"), ("hwQone", "Quantile 25%"), ("hwMedian", "Quantile 50%"), ("hwQthree", "Quantile 75%")]:
    put(k, d12[s])
cfs2mm = 0.3048 ** 3 * 86400 / (r10["area_km2_flowacc"] * 1e6) * 1000
put("hwMeanMM", float(d12["Mean"]) * cfs2mm, 2)
put("hwMedianMM", float(d12["Quantile 50%"]) * cfs2mm, 2)
put("hwMaxMM", float(d12["Max"]) * cfs2mm, 1)
put("hwMeanMedianRatio", float(d12["Mean"]) / float(d12["Quantile 50%"]), 1)
bf = pd.read_csv(OUT / "v2_baseflow/baseflow_shares.csv").set_index("scope")["baseflow_pct"]
put("bfLH", pct(bf["record"], 1))
put("bfLHwyA", pct(bf["WY2012"], 1))
put("bfLHwyB", pct(bf["WY2026"], 1))
put("bfJakeman", pct(bf["record_jakeman_HW12"], 1))

# ---------------- HCDP forcing ----------------
fb = pd.read_csv(ROOT / "data/forcing_hcdp_basin.csv", parse_dates=["Date"])
cells = pd.read_csv(ROOT / "data/hcdp_cells/cells.csv")
put("hcdpCells", len(cells), 0)
put("hcdpStart", latex_date(fb.Date.min()))
put("hcdpEnd", latex_date(fb.Date.max()))
put("hcdpDays", len(fb), 0)
put("hcdpInterpDays", int(fb.P_interp_flag.sum()), 0)
put("hcdpInterpDate", latex_date(fb.loc[fb.P_interp_flag == 1, "Date"].iloc[0]))
mi = pd.read_csv(ROOT / "data/model_input_hcdp250.csv", parse_dates=["Date"])
put("inputDays", len(mi), 0)
put("inputStart", latex_date(mi.Date.min()))
put("inputEnd", latex_date(mi.Date.max()))

cal = ("2012-10-01", "2019-09-30")
val = ("2019-10-01", "2026-03-02")
cell_tot = []
for cid in cells.cell_id:
    d = json.load(open(ROOT / f"data/hcdp_cells/raw/{cid:03d}_rain.json"))
    s = pd.Series({pd.Timestamp(k[:10]): v for k, v in d.items()}, dtype=float)
    s = s[(s.index >= cal[0]) & (s.index <= cal[1])]
    cell_tot.append(s.sum() / (len(s) / 365.25))
cell_tot = np.array(cell_tot)
pd.DataFrame({"cell_id": cells.cell_id, "lng": cells.lng, "lat": cells.lat, "P_cal_mm_yr": cell_tot.round(1)}).to_csv(STATS / "cell_rain_cal.csv", index=False)
put("cellPmin", cell_tot.min(), 0)
put("cellPmax", cell_tot.max(), 0)

lyc = pd.read_csv(FP / "data/hcdp/hcdp_lyon_daily_mm.csv", parse_dates=["Date"]).rename(columns={"HCDP_rainfall_mm": "Pcell"})
gin = pd.read_csv(ROOT / "data/ref/original_airgr_input_filled.csv", parse_dates=["Date"])
cm = gin[gin.P_fill == "observed"].merge(lyc, on="Date").dropna(subset=["P", "Pcell"])
put("lyonCellCommonDays", len(cm), 0)
put("lyonCellCommonP", cm.Pcell.mean() * 365.25, 0)
put("lyonGaugeCommonP", cm.P.mean() * 365.25, 0)
put("lyonCellToGauge", pct(100 * cm.Pcell.sum() / cm.P.sum()))
put("lyonCellStart", str(cm.Date.min().year))
put("lyonCellEnd", str(cm.Date.max().year))
put("lyonCellGaugeR", np.corrcoef(cm.P, cm.Pcell)[0, 1], 2)
cm1 = gin[gin.P_fill == "observed"][["Date", "P"]].assign(Date=lambda x: x.Date - pd.Timedelta(days=1)).merge(lyc, on="Date").dropna()
put("lyonCellGaugeRshift", np.corrcoef(cm1.P, cm1.Pcell)[0, 1], 2)

meta = json.load(open(ROOT / "data/ref/hcdp_station_metadata.json"))["result"]
to_utm = Transformer.from_crs("EPSG:4326", "EPSG:26904", always_xy=True)
ws = unary_union([shape(f["geometry"]) for f in json.load(open(GIS / "watershed_poly.geojson"))["features"]])
cx, cy = ws.centroid.x, ws.centroid.y
near, lyon_rec = set(), set()
for r in meta:
    v = r["value"]
    try:
        x, y = to_utm.transform(float(v["lng"]), float(v["lat"]))
    except (KeyError, TypeError, ValueError):
        continue
    if math.hypot(x - cx, y - cy) <= 5000:
        key = (v.get("skn"), v.get("name"))
        near.add(key)
        if "lyon" in str(v.get("name", "")).lower():
            lyon_rec.add(key)
put("nStationsFive", len(near), 0)
put("nLyonRecords", len(lyon_rec), 0)

# ---------------- seasonality and climatology (model inputs, WY2013-WY2025) ----------------
def sim(d):
    return pd.read_csv(OUT / d / "simulated_daily.csv", parse_dates=["Date"])

S = {"A": sim("validate_original_inputs"), "B": sim("hcdp250_gr5j"), "C": sim("hcdp_lyon_point_gr5j")}
wy0, wy1 = "2012-10-01", "2025-09-30"
nyr = None
season = []
for k, s in S.items():
    s = s[(s.Date >= wy0) & (s.Date <= wy1)].copy()
    s["wet"] = s.Date.dt.month.isin([11, 12, 1, 2, 3, 4])
    nyr = len(s) / 365.25
    row = {"run": k, "years": round(nyr, 2)}
    for v in ("P", "PET", "Qobs"):
        row[v + "_ann"] = s[v].sum() / nyr
        row[v + "_wet"] = s.loc[s.wet, v].sum() / nyr
        row[v + "_dry"] = s.loc[~s.wet, v].sum() / nyr
    season.append(row)
    mo = s.assign(m=s.Date.dt.month).groupby("m")[["P", "PET", "Qobs"]].mean()
    mo = mo.mul(s.assign(m=s.Date.dt.month).groupby("m").Date.apply(lambda x: x.dt.days_in_month.mean()), axis=0)
    mo.round(2).to_csv(STATS / f"monthly_{k}.csv")
season = pd.DataFrame(season).set_index("run")
season.round(1).to_csv(STATS / "seasonality_WY2013_2025.csv")
put("seasonYears", f"{int(wy0[:4]) + 1}--{wy1[:4]}")
for k in "ABC":
    put("annP" + k, season.loc[k, "P_ann"], 0)
    put("wetP" + k, season.loc[k, "P_wet"], 0)
    put("dryP" + k, season.loc[k, "P_dry"], 0)
put("annPETB", season.loc["B", "PET_ann"], 0)
put("wetPETB", season.loc["B", "PET_wet"], 0)
put("dryPETB", season.loc["B", "PET_dry"], 0)
put("annQobs", season.loc["B", "Qobs_ann"], 0)
put("wetQobs", season.loc["B", "Qobs_wet"], 0)
put("dryQobs", season.loc["B", "Qobs_dry"], 0)
put("wetQshare", pct(100 * season.loc["B", "Qobs_wet"] / season.loc["B", "Qobs_ann"]))
put("wetPshareB", pct(100 * season.loc["B", "P_wet"] / season.loc["B", "P_ann"]))
put("annQPB", season.loc["B", "Qobs_ann"] / season.loc["B", "P_ann"], 2)
put("annQPA", season.loc["A", "Qobs_ann"] / season.loc["A", "P_ann"], 2)
moB = pd.read_csv(STATS / "monthly_B.csv", index_col=0)
mname = lambda i: pd.Timestamp(2001, int(i), 1).strftime("%B")
put("PmaxMonB", mname(moB.P.idxmax())); put("PmaxValB", moB.P.max(), 0)
put("PminMonB", mname(moB.P.idxmin())); put("PminValB", moB.P.min(), 0)
put("QmaxMon", mname(moB.Qobs.idxmax())); put("QmaxVal", moB.Qobs.max(), 0)
put("QminMon", mname(moB.Qobs.idxmin())); put("QminVal", moB.Qobs.min(), 0)
put("PETmaxMon", mname(moB.PET.idxmax())); put("PETmaxVal", moB.PET.max(), 0)
put("PETminMon", mname(moB.PET.idxmin())); put("PETminVal", moB.PET.min(), 0)
calB = mi[(mi.Date >= cal[0]) & (mi.Date <= cal[1])]
put("TminCal", calB.Tmin.mean(), 1)
put("TmaxCal", calB.Tmax.mean(), 1)

tab = ["Lyon gauge (A) & " , "HCDP Lyon cell (C) & ", "HCDP basin mean (B) & "]
lines = []
for lab, k in zip(["Lyon gauge (run A)", "HCDP Lyon cell (run C)", "HCDP basin mean (run B)"], "ACB"):
    r = season.loc[k]
    lines.append(f"{lab} & {num(r.P_ann)} & {num(r.P_wet)} & {num(r.P_dry)} & {num(r.PET_ann)} & {num(r.Qobs_ann)} & {r.Qobs_ann / r.P_ann:.2f} \\\\")
(V2 / "tables/tab_characteristics.tex").write_text("\n".join(lines) + "\n")

# ---------------- model results ----------------
RUNS = {"A": "validate_original_inputs", "B": "hcdp250_gr5j", "C": "hcdp_lyon_point_gr5j",
        "D": "revD_gauge_P_hcdp_pet_A2", "E": "revF_gauge_shifted", "R": "revC_split_reverse_B", "S": "revE_val_end_2024"}
LAB = {"A": "A", "B": "B", "C": "C", "D": "D", "E": "E", "R": "B, reversed split", "S": "B, validation to 2024"}
eff, wb, par = {}, {}, {}
for k, d in RUNS.items():
    eff[k] = pd.read_csv(OUT / d / "efficiency.csv", index_col=0)
    wb[k] = pd.read_csv(OUT / d / "water_balance.csv", index_col=0)
    par[k] = pd.read_csv(OUT / d / "calibrated_parameters.csv", index_col=0)["value"]
Pn = {"calibration": "Cal", "validation": "Val"}
for k in RUNS:
    for per, P in Pn.items():
        e, w = eff[k].loc[per], wb[k].loc[per]
        put("kge" + k + P, e.KGE2, 3)
        put("r" + k + P, e.r, 3)
        put("gamma" + k + P, e.gamma, 2)
        put("beta" + k + P, e.beta, 2)
        put("nse" + k + P, e.NSE, 2)
        put("lognse" + k + P, e.logNSE, 2)
        put("pbias" + k + P, e.PBIAS_pct, 1)
        put("days" + k + P, e.n_days, 0)
        for v, c in [("P", "P_mm_yr"), ("PET", "PET_mm_yr"), ("Qobs", "Qobs_mm_yr"), ("Qsim", "Qsim_mm_yr"), ("AE", "AE_mm_yr"), ("Exch", "Exch_mm_yr")]:
            put("wb" + v + k + P, w[c], 0)
        put("wbExchAbs" + k + P, -w.Exch_mm_yr, 0)
        put("wbExchShare" + k + P, pct(-100 * w.Exch_mm_yr / w.P_mm_yr))
        put("deficit" + k + P, w.P_mm_yr - w.Qobs_mm_yr - w.PET_mm_yr, 0)
    for i in range(1, 6):
        put(f"X{['', 'One', 'Two', 'Three', 'Four', 'Five'][i]}{k}", par[k][f"X{i}"], {1: 0, 2: 2, 3: 1, 4: 2, 5: 2}[i])
put("PratioCB", wb["C"].loc["calibration", "P_mm_yr"] / wb["B"].loc["calibration", "P_mm_yr"], 2)
put("PratioAB", wb["A"].loc["calibration", "P_mm_yr"] / wb["B"].loc["calibration", "P_mm_yr"], 2)
put("PexcessCB", pct(100 * (wb["C"].loc["calibration", "P_mm_yr"] / wb["B"].loc["calibration", "P_mm_yr"] - 1)))
put("PexcessAB", pct(100 * (wb["A"].loc["calibration", "P_mm_yr"] / wb["B"].loc["calibration", "P_mm_yr"] - 1)))
put("exchRatioAB", wb["A"].loc["calibration", "Exch_mm_yr"] / wb["B"].loc["calibration", "Exch_mm_yr"], 1)
put("calDays", eff["B"].loc["calibration", "n_days"], 0)
put("valDays", eff["B"].loc["validation", "n_days"], 0)

ex = pd.read_csv(OUT / "v2_exchange/exchange_by_start.csv")
exr = ex.groupby("run").agg(emin=("Exch_mm_yr", "min"), emax=("Exch_mm_yr", "max"), xmin=("X2", "min"), xmax=("X2", "max"),
                            kmin=("KGE2_resim", "min"), kmax=("KGE2_resim", "max"))
exr.round(4).to_csv(STATS / "exchange_range.csv")
for k in "ABCDE":
    put("exchLo" + k, exr.loc[k, "emin"], 0)
    put("exchHi" + k, exr.loc[k, "emax"], 0)
    put("exchSpread" + k, exr.loc[k, "emax"] - exr.loc[k, "emin"], 0)
    put("exportMin" + k, -exr.loc[k, "emax"], 0)
    put("exportMax" + k, -exr.loc[k, "emin"], 0)
    put("XTwoLo" + k, exr.loc[k, "xmin"], 1)
    put("XTwoHi" + k, exr.loc[k, "xmax"], 1)
    put("kgeLo" + k, exr.loc[k, "kmin"], 3)
    put("kgeHi" + k, exr.loc[k, "kmax"], 3)
put("exchSpreadMax", (exr.emax - exr.emin).max(), 0)
put("nStarts", int(ex.groupby("run").size().iloc[0]), 0)
xr = pd.read_csv(OUT / "hcdp250_gr5j/multistart_exchange_range.csv")
put("kgeValLoB", xr.KGE2_val.min(), 2)
put("kgeValHiB", xr.KGE2_val.max(), 2)
put("XTwoStartA", 10.0, 0)

bm = pd.read_csv(OUT / "benchmarks/benchmarks.csv").set_index("model")
put("gfourCal", bm.loc["GR4J same forcing (cal)", "KGE2"], 3)
put("gfourVal", bm.loc["GR4J same forcing (val)", "KGE2"], 3)
put("gfourNseCal", bm.loc["GR4J same forcing (cal)", "NSE"], 2)
put("gfourNseVal", bm.loc["GR4J same forcing (val)", "NSE"], 2)
put("climKGE", bm.loc["climatology (calibration DOY mean)", "KGE2"], 2)
put("climNSE", bm.loc["climatology (calibration DOY mean)", "NSE"], 2)

g4 = pd.read_csv(FP / "output_hcdp/calibrated_parameters.csv").set_index("parameter")["gr4j_median_and_80pct_interval"]
put("XOneRatioB", par["B"]["X1"] / 350, 1)
put("XOneRatioA", par["A"]["X1"] / 350, 0)

# Budyko
bu = pd.read_csv(OUT / "budyko_omega_check.csv")
bu["run"] = bu.run.str[0]
for _, r in bu.iterrows():
    P = Pn[r.period]
    put("bx" + r.run + P, r.PET_P, 2)
    put("bobs" + r.run + P, r.obs_E_P, 2)
    put("bfu" + r.run + P, r.Fu_w26, 2)
bB = bu[(bu.run == "B") & (bu.period == "calibration")].iloc[0]
put("fuEmmBCal", bB.Fu_w26 * wb["B"].loc["calibration", "P_mm_yr"], 0)
put("obsEmmBCal", bB.obs_E_P * wb["B"].loc["calibration", "P_mm_yr"], 0)

# PET check: Priestley-Taylor at Lyon mesonet vs Hargreaves inputs, common days
pt = pd.read_csv(FP / "output/energy_balance_lyon_2024_2025.csv", parse_dates=["date"]).rename(columns={"date": "Date"})
hB = pd.concat([S["B"]]).drop_duplicates("Date")[["Date", "PET"]].rename(columns={"PET": "PET_B"})
hA = S["A"].drop_duplicates("Date")[["Date", "PET"]].rename(columns={"PET": "PET_A"})
pc = pt.merge(hB, on="Date").merge(hA, on="Date").dropna(subset=["ET_PT_mm_d", "PET_B", "PET_A"])
pc.to_csv(STATS / "pet_check_common_days.csv", index=False)
put("ptDays", len(pc), 0)
put("ptStart", latex_date(pc.Date.min()))
put("ptEnd", latex_date(pc.Date.max()))
put("ptMean", pc.ET_PT_mm_d.mean(), 2)
put("hgMeanB", pc.PET_B.mean(), 2)
put("hgMeanA", pc.PET_A.mean(), 2)
ratio = pc.ET_PT_mm_d.mean() / pc.PET_B.mean()
put("ptRatioB", ratio, 2)
put("ptRatioPctB", pct(100 * (ratio - 1)))
w = wb["B"].loc["calibration"]
put("deficitPTBCal", w.P_mm_yr - w.Qobs_mm_yr - ratio * w.PET_mm_yr, 0)
w = wb["B"].loc["validation"]
put("deficitPTBVal", w.P_mm_yr - w.Qobs_mm_yr - ratio * w.PET_mm_yr, 0)

# FDC: exceedance percentage beyond which simulated flow stays below observed flow
for k, d in [("A", "validate_original_inputs"), ("B", "hcdp250_gr5j"), ("C", "hcdp_lyon_point_gr5j")]:
    sd = pd.read_csv(OUT / d / "simulated_daily.csv")
    for per, P in Pn.items():
        x = sd[sd.period == per].dropna(subset=["Qobs", "Qsim"])
        o, m_ = np.sort(x.Qobs.values)[::-1], np.sort(x.Qsim.values)[::-1]
        ex = 100 * np.arange(1, len(o) + 1) / (len(o) + 1)
        below = (m_ < o).astype(int)
        best, start, cur = 0, 0, 0
        for i, v in enumerate(below):
            cur = cur + 1 if v else 0
            if cur > best:
                best, start = cur, i - cur + 1
        put("fdcCross" + k + P, pct(ex[start]))

# ---------------- tables ----------------
def fmtp(k, i):
    v = par[k][f"X{i}"]
    s = num(v, {1: 0, 2: 2, 3: 1, 4: 2, 5: 2}[i])
    return s + ("$^{\\dagger}$" if i == 4 and abs(v - 0.5) < 1e-6 else "")

rows = []
for k in ["A", "B", "C", "D", "E", "R"]:
    exs = (f"{num(exr.loc[k, 'emin'])} to {num(exr.loc[k, 'emax'])}" if k in exr.index else "--")
    rows.append(f"{LAB[k]} & " + " & ".join(fmtp(k, i) for i in range(1, 6)) + f" & {num(wb[k].loc['calibration', 'Exch_mm_yr'])} & {exs} \\\\")
gr = [g4[f"X{i}"].replace(" to ", "--").replace("-", "\\ensuremath{-}").replace("\\ensuremath{-}\\ensuremath{-}", "--") for i in range(1, 5)]
rows.append("\\midrule")
rows.append("GR4J median (80\\% int.) & " + " & ".join(gr) + " & -- & -- & -- \\\\")
(V2 / "tables/tab_parameters.tex").write_text("\n".join(rows).replace("--)", ")") + "\n")


def best_idx(vals, rule):
    a = np.array(vals, float)
    s = {"max": -a, "one": np.abs(a - 1), "zero": np.abs(a)}[rule]
    return set(np.where(np.isclose(s, s.min()))[0])

cols = [("KGE2", 3, "max"), ("r", 3, "max"), ("gamma", 2, "one"), ("beta", 2, "one"), ("NSE", 2, "max"), ("logNSE", 2, "max"), ("PBIAS_pct", 1, "zero")]
order = ["B", "C", "E", "D", "A"]
rows = []
for per, lab in [("calibration", "Calibration (WY2013--WY2019)"), ("validation", "Validation (Oct 2019--Mar 2026)")]:
    rows.append(f"\\multicolumn{{8}}{{l}}{{\\textit{{{lab}}}}} \\\\")
    cells_ = {k: [] for k in order}
    for c, nd, rule in cols:
        vals = [eff[k].loc[per, c] for k in order]
        b = best_idx([round(v, nd) for v in vals], rule)
        for j, k in enumerate(order):
            s = num(vals[j], nd)
            cells_[k].append(f"\\textbf{{{s}}}" if j in b else s)
    for k in order:
        rows.append(f"{k} & " + " & ".join(cells_[k]) + " \\\\")
    if per == "calibration":
        rows.append("\\midrule")
(V2 / "tables/tab_efficiency.tex").write_text("\n".join(rows) + "\n")

rows = [
    f"B, forward split (primary) & {num(eff['B'].loc['calibration','KGE2'],3)} & {num(eff['B'].loc['calibration','NSE'],2)} & {num(eff['B'].loc['validation','KGE2'],3)} & {num(eff['B'].loc['validation','NSE'],2)} \\\\",
    f"B, reversed split (cal.\\ 2020--2026, val.\\ 2012--2019) & {num(eff['R'].loc['calibration','KGE2'],3)} & {num(eff['R'].loc['calibration','NSE'],2)} & {num(eff['R'].loc['validation','KGE2'],3)} & {num(eff['R'].loc['validation','NSE'],2)} \\\\",
    f"B, validation ending 2 March 2024 & {num(eff['S'].loc['calibration','KGE2'],3)} & {num(eff['S'].loc['calibration','NSE'],2)} & {num(eff['S'].loc['validation','KGE2'],3)} & {num(eff['S'].loc['validation','NSE'],2)} \\\\",
    f"GR4J, run B forcing & {num(bm.loc['GR4J same forcing (cal)','KGE2'],3)} & {num(bm.loc['GR4J same forcing (cal)','NSE'],2)} & {num(bm.loc['GR4J same forcing (val)','KGE2'],3)} & {num(bm.loc['GR4J same forcing (val)','NSE'],2)} \\\\",
    f"Day-of-year climatology of $Q_\\mathrm{{obs}}$ & {num(bm.loc['climatology (calibration DOY mean)','KGE2'],2)} & {num(bm.loc['climatology (calibration DOY mean)','NSE'],2)} & -- & -- \\\\",
]
(V2 / "tables/tab_robustness.tex").write_text("\n".join(rows) + "\n")

rows = []
for k in ["A", "C", "B"]:
    for per in ("calibration", "validation"):
        w = wb[k].loc[per]
        b = bu[(bu.run == k) & (bu.period == per)].iloc[0]
        rows.append(f"{k} & {per[:3]}. & {num(w.P_mm_yr)} & {num(w.PET_mm_yr)} & {num(w.Qobs_mm_yr)} & {num(w.Qsim_mm_yr)} & {num(w.AE_mm_yr)} & {num(w.Exch_mm_yr)} & {num(w.P_mm_yr - w.Qobs_mm_yr - w.PET_mm_yr)} & {b.PET_P:.2f} & {b.obs_E_P:.2f} & {b.Fu_w26:.2f} \\\\")
(V2 / "tables/tab_waterbalance.tex").write_text("\n".join(rows) + "\n")

# ---------------- write macros ----------------
with open(V2 / "numbers.tex", "w") as f:
    f.write("% Generated by code/08_numbers.py; do not edit.\n")
    for k, v in M.items():
        f.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")
print(len(M), "macros;", "tables:", sorted(p.name for p in (V2 / "tables").iterdir()))
