"""Build the GitHub Pages site in docs/ from paper_v2/numbers.tex, the paper's figures and the compiled PDF.
Run after the notebook and the paper build (code/08_build.sh calls it)."""
import html, re, shutil, subprocess, tempfile
from pathlib import Path
from paths import ROOT

REPO = "karensylee/GR5J-Manoa"
DOCS, A = ROOT / "docs", ROOT / "docs/assets"
V2 = ROOT / "paper_v2"
A.mkdir(parents=True, exist_ok=True)

raw = dict(re.findall(r"\\newcommand\{\\(\w+)\}\{(.*)\}", (V2 / "numbers.tex").read_text()))


def tx(s):
    return (s.replace("\\ensuremath{-}", "−").replace("\\%", "%").replace("--", "–").replace("~", " "))


N = {k: tx(v) for k, v in raw.items()}

for f in ["fig1_study_area", "fig3_data_availability", "fig4_rainfall_seasonality", "fig5_baseflow_separation",
          "fig6_exchange_budyko", "fig7_hydrographs_fdc"]:
    shutil.copy(V2 / "figures" / f"{f}.png", A / f"{f}.png")
shutil.copy(V2 / "main.pdf", A / "Lee_2026_Manoa_GR5J.pdf")

flow_tex = r"""\documentclass{article}
\usepackage[paperwidth=30cm,paperheight=40cm,margin=1cm]{geometry}
\pagestyle{empty}
\usepackage[T1]{fontenc}
\usepackage{mathptmx}
\usepackage{xcolor}
\usepackage{tikz}
\usetikzlibrary{positioning,shapes.arrows,calc,arrows.meta}
\DeclareUnicodeCharacter{02BB}{`}
\input{numbers}
\begin{document}
\input{../code/08_flowchart.tex}
\end{document}
"""
with tempfile.TemporaryDirectory() as t:
    (Path(t) / "flow.tex").write_text(flow_tex)
    env = {"TEXINPUTS": f".:{t}:", "PATH": "/usr/bin:/bin"}
    subprocess.run(["latex", "-interaction=nonstopmode", "-halt-on-error", f"-output-directory={t}", f"{t}/flow.tex"],
                   cwd=V2, env=env, check=True, capture_output=True)
    subprocess.run(["dvisvgm", "--no-fonts=1", "--exact-bbox", "--bbox=6pt", "flow.dvi", "-o", str(A / "fig2_workflow.svg")],
                   cwd=t, check=True, capture_output=True)


def fig(name, alt, caption, cls="wide"):
    return (f'<figure class="{cls}"><a href="assets/{name}"><img src="assets/{name}" alt="{html.escape(alt)}" '
            f'loading="lazy" decoding="async"></a><figcaption>{caption}</figcaption></figure>')


def eff_table():
    cols = [("kge", "KGE′"), ("r", "r"), ("gamma", "γ"), ("beta", "β"), ("nse", "NSE"), ("lognse", "log NSE"), ("pbias", "PBIAS, %")]
    forcing = {"A": "Lyon gauge", "B": "HCDP basin mean", "C": "HCDP Lyon cell", "D": "Lyon gauge, HCDP PET",
               "E": "Lyon gauge, shifted 1 day"}
    body = []
    for per, label in [("Cal", "Calibration, WY2013–2019"), ("Val", "Validation, Oct 2019–Mar 2026")]:
        body.append(f"<tr class='group'><td colspan='{len(cols) + 2}'>{label}</td></tr>")
        order = sorted("ABCDE", key=lambda k: -float(raw[f"kge{k}Cal"]))
        for k in order:
            cells = "".join(f"<td class='num'>{N[c + k + per]}</td>" for c, _ in cols)
            cls = " class='hl'" if k == "B" else ""
            body.append(f"<tr{cls}><td>{k}</td><td>{forcing[k]}</td>{cells}</tr>")
    head = "".join(f"<th>{h}</th>" for _, h in cols)
    return (f"<div class='tablewrap'><table><thead><tr><th>Run</th><th>Forcing</th>{head}</tr></thead>"
            f"<tbody>{''.join(body)}</tbody></table></div>")


def wb_table():
    rows = []
    for k, name in [("A", "Lyon gauge"), ("C", "HCDP Lyon cell"), ("B", "HCDP basin mean")]:
        cls = " class='hl'" if k == "B" else ""
        rows.append(f"<tr{cls}><td>{k}</td><td>{name}</td>" + "".join(
            f"<td class='num'>{N[f'{v}{k}Cal']}</td>" for v in ("wbP", "wbPET", "wbQobs", "wbAE", "wbExch", "deficit")) + "</tr>")
    return ("<div class='tablewrap'><table><thead><tr><th>Run</th><th>Rainfall</th><th>P</th><th>PET</th><th>Observed Q</th>"
            "<th>Simulated AE</th><th>Exchange</th><th>P − Q − PET</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>")


stats = [(f"{N['areaDEM']} km²", "watershed above USGS 16241600"),
         (f"+{N['PexcessAB']}", "more rain at the Lyon gauge than the basin mean"),
         (f"{N['kgeACal']} → {N['kgeBCal']}", "calibration KGE′, gauge → basin mean"),
         (f"{N['wbExchAbsACal']} → {N['wbExchAbsBCal']}", "groundwater export the model needs, mm yr⁻¹"),
         (f"{N['deficitBCal']}", "mm yr⁻¹ still unexplained with the basin mean")]
stat_html = "".join(f"<div class='stat'><div class='v'>{v}</div><div class='l'>{l}</div></div>" for v, l in stats)

nb_url = f"https://github.com/{REPO}/blob/main/notebooks/figures.ipynb"
nbviewer = f"https://nbviewer.org/github/{REPO}/blob/main/notebooks/figures.ipynb"

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Basin Rainfall and the Mānoa Stream Water Balance</title>
<meta name="description" content="A daily GR5J model of Mānoa Stream, Oʻahu, forced with one rain gauge and with HCDP gridded basin rainfall: the gauge overstates basin rain, and the model's groundwater export absorbs the surplus.">
<link rel="stylesheet" href="style.css">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 32 32%22%3E%3Cpath d=%22M16 3C16 3 6 15 6 21a10 10 0 0 0 20 0C26 15 16 3 16 3z%22 fill=%22%231d6fb8%22/%3E%3C/svg%3E">
</head>
<body>
<header class="hero">
  <video class="hero-media" src="assets/hero.mp4" poster="assets/hero_poster.jpg" autoplay muted loop playsinline aria-label="Orbiting 3D view of Mānoa Valley from the Koʻolau crest to the Ala Wai Canal, with the USGS gauges marked"></video>
  <div class="hero-text">
    <p class="kicker">Mānoa Stream, Oʻahu · NREM 662 Watershed Hydrology · Final paper</p>
    <h1>Basin Rainfall and the Mānoa Stream Water Balance</h1>
    <p class="lede">A daily GR5J model of Mānoa Stream, run with five rainfall and temperature inputs. The Lyon Arboretum rain gauge sits at the wet head of the valley. Replacing it with the mean of {N['hcdpCells']} Hawaiʻi Climate Data Portal cells improves the fit and cuts the groundwater loss the model needs to match the stream from {N['wbExchAbsACal']} to {N['wbExchAbsBCal']} mm yr⁻¹.</p>
    <nav class="toc"><a href="#question">Question</a><a href="#watershed">Watershed</a><a href="#rain">Rainfall</a><a href="#model">Model</a><a href="#fit">Fit</a><a href="#balance">Water balance</a><a href="#limits">Limits</a><a href="#reproduce">Reproduce</a><a href="assets/Lee_2026_Manoa_GR5J.pdf">Paper (PDF)</a></nav>
  </div>
</header>

<main>
<section class="stats">{stat_html}</section>

<section id="question">
  <h2>The question</h2>
  <p>Rainfall in Mānoa rises several-fold over a few kilometres, from the urban valley floor to the Koʻolau crest. Lumped rainfall–runoff models are still usually forced with one gauge, and in Mānoa that gauge is at Lyon Arboretum, in the wet upper valley. A model forced with too much rain can match the stream only by removing water, and GR5J removes it through a groundwater exchange term that is easy to read as a real loss.</p>
  <p>I asked whether basin-mean gridded rainfall, rather than the single gauge, changes the calibrated fit and the groundwater exchange the model needs, and whether what remains is consistent with the energy limit on evapotranspiration.</p>
</section>

<section id="watershed">
  <h2>Watershed and data</h2>
  <p>The watershed above USGS 16241600 at Woodlawn Drive covers {N['areaDEM']} km², rising from {N['elevMin']} m at the gauge to {N['elevMax']} m on the crest. It is a short, steep valley with a broad, urbanized floor.</p>
  {fig("fig1_study_area.png", "Map of the Mānoa Stream watershed on a shaded 10 m DEM, with HCDP cell centres, the Lyon Arboretum gauge and the USGS gauge", f"Fig. 1. The watershed on the 10 m DEM. Dots are the {N['hcdpCells']} HCDP 250 m cells inside it; the square is the Lyon Arboretum gauge, the triangle the stream gauge.", "half")}
  <p>Three sources drive the model: HCDP daily gridded rainfall and temperature, the NCEI Lyon Arboretum gauge (gaps filled by the earlier project model's rules) and USGS daily discharge. Discharge from {N['provFrom']} is provisional and excluded.</p>
  {fig("fig3_data_availability.png", "Daily availability of each model input from 2011 to 2026, coloured by observed, filled, provisional and missing days", "Fig. 3. Daily availability of each input, with the warm-up, calibration and validation periods.")}
  <p>Mānoa Stream is flashy. Mean daily flow is {N['hwMeanMedianRatio']} times the median, and a Lyne–Hollick filter attributes {N['bfLH']} of the flow to base flow.</p>
  {fig("fig5_baseflow_separation.png", "Daily discharge split into baseflow and quickflow for water years 2012 and 2026", "Fig. 5. Lyne–Hollick separation for water year 2012 and water year 2026 to 15 August. Storm peaks are clipped at 15 mm d⁻¹.")}
</section>

<section id="rain">
  <h2>One gauge overstates basin rain</h2>
  <p>Over water years {N['seasonYears']}, basin-mean rainfall averaged {N['annPB']} mm yr⁻¹, against {N['annPC']} at the HCDP cell over Lyon and {N['annPA']} at the Lyon gauge. The ordering holds in every year. Across the {N['hcdpCells']} cells, rainfall ranges from {N['cellPmin']} to {N['cellPmax']} mm yr⁻¹, and the Lyon cell is the wettest of them.</p>
  {fig("fig4_rainfall_seasonality.png", "Bar chart of water-year rainfall for the three sources and line chart of monthly rainfall, PET and runoff", "Fig. 4. (a) Water-year rainfall for the Lyon gauge, the HCDP Lyon cell and the HCDP basin mean. (b) Mean monthly rainfall, Hargreaves PET and observed runoff; November–April shaded.")}
</section>

<section id="model">
  <h2>Five ways to force one model</h2>
  <p>GR5J is a lumped, daily, five-parameter model. Its exchange term adds or removes water at a rate set by X<sub>2</sub>; a negative value exports water out of the catchment. Each run was calibrated on water years 2013–2019 with the Kling–Gupta efficiency (KGE′), from {N['nStarts']} independent starting points, and validated to March 2026. The runs differ only in their inputs.</p>
  <div class="tablewrap"><table class="runs"><thead><tr><th>Run</th><th>Rainfall</th><th>Temperature for PET</th><th>Purpose</th></tr></thead><tbody>
  <tr><td>A</td><td>Lyon gauge</td><td>Lyon gauge</td><td>the earlier project model</td></tr>
  <tr class="hl"><td>B</td><td>HCDP basin mean</td><td>HCDP basin mean</td><td>primary run</td></tr>
  <tr><td>C</td><td>HCDP cell at Lyon</td><td>HCDP basin mean</td><td>a point versus the basin</td></tr>
  <tr><td>D</td><td>Lyon gauge</td><td>HCDP basin mean</td><td>the PET source</td></tr>
  <tr><td>E</td><td>Lyon gauge, assigned to the previous day</td><td>HCDP basin mean</td><td>the gauge's 08:00 reporting time</td></tr>
  </tbody></table></div>
  <figure class="wide flow"><a href="assets/fig2_workflow.svg"><img src="assets/fig2_workflow.svg" alt="Workflow from data inputs through processing, forcing configurations, calibration and validation to evaluation" loading="lazy"></a><figcaption>Fig. 2. Workflow from the data inputs to the model evaluation.</figcaption></figure>
</section>

<section id="fit">
  <h2>Basin rainfall fits best</h2>
  <p>Run B reached a calibration KGE′ of {N['kgeBCal']} and an NSE of {N['nseBCal']}, against {N['kgeACal']} and {N['nseACal']} with the gauge. Taking PET from HCDP temperatures barely changed the gauge run (D: {N['kgeDCal']}). Shifting the gauge by one day raised its KGE′ to {N['kgeECal']}. Run B follows the storm peaks but drains too fast between storms.</p>
  {fig("fig7_hydrographs_fdc.png", "Observed and simulated daily discharge for run B in calibration and validation, and flow duration curves for runs A, B and C", "Fig. 7. Run B against observed discharge in (a) calibration and (b) validation, with basin-mean rainfall hanging from the top. Flow duration curves for runs A, B and C in (c) calibration and (d) validation.")}
  {eff_table()}
  <p class="note">All runs lost skill in validation, which was drier. With the split reversed, run B validated at {N['kgeRVal']}. GR4J on the same forcing calibrated at {N['gfourCal']} and validated at {N['gfourVal']}.</p>
</section>

<section id="balance">
  <h2>Where the extra rain goes</h2>
  <p>All runs must reproduce the same observed runoff, {N['wbQobsBCal']} mm yr⁻¹ in calibration, so extra rainfall reappears as groundwater export. Run B needs {N['wbExchAbsBCal']} mm yr⁻¹; the gauge run needs {N['wbExchAbsACal']}, {N['exchRatioAB']} times as much. Changing the PET source or the gauge timing changed the fit but not the export.</p>
  <p>The exchange coefficient itself is not identifiable. Across the {N['nStarts']} starts, X<sub>2</sub> for run B ranged from {N['XTwoLoB']} to {N['XTwoHiB']} mm d⁻¹ while the export stayed between {N['exportMinB']} and {N['exportMaxB']} mm yr⁻¹. The flux is fixed by the water balance, not by the parameter, so the export mostly records the rainfall surplus rather than a measured groundwater loss.</p>
  {fig("fig6_exchange_budyko.png", "Scatter of groundwater export against the exchange coefficient for every calibration start, and a Budyko diagram with Fu curves and the energy limit", "Fig. 6. (a) Groundwater export against −X₂ for every calibration start. (b) Budyko space: every run and period lies above the energy limit, so evapotranspiration alone cannot close the balance.")}
  {wb_table()}
  <p class="note">Calibration-period means, mm yr⁻¹. Exchange is the GR5J output (negative is export).</p>
  <p>Even the basin mean leaves {N['deficitBCal']} mm yr⁻¹ that neither runoff nor Hargreaves PET accounts for. Deep recharge to the basal aquifer, a low PET estimate and residual rainfall error each explain part of it. Priestley–Taylor evapotranspiration from measured radiation at the Lyon Mesonet station ran {N['ptRatioPctB']} above Hargreaves PET, which alone would cut the deficit to {N['deficitPTBCal']} mm yr⁻¹.</p>
</section>

<section id="limits">
  <h2>Limits</h2>
  <ul class="facts">
    <li>HCDP is interpolated from station records that include Lyon Arboretum, so the basin mean is not independent of the gauge.</li>
    <li>The basin mean is an unweighted average of cell centres; boundary cells count as wholly inside.</li>
    <li>Hargreaves PET is likely low in this humid, advective valley, which inflates the unexplained deficit.</li>
    <li>KGE′ on untransformed flow weights storm flow; the recessions get little weight.</li>
    <li>2026 discharge after {N['provFrom']} is provisional and was excluded.</li>
  </ul>
</section>

<section id="reproduce">
  <h2>Reproduce</h2>
  <p>The data are not redistributed here. The code is: every script that downloads, processes and models the data is in <code>code/</code>, numbered in run order. The <a href="{nb_url}">figures notebook</a> (<a href="{nbviewer}">nbviewer</a>) shows how each figure was drawn, saved with its outputs from a run on the original data. All seven model runs reproduce their saved outputs byte for byte from the driver <code>code/04_run_all.sh</code>.</p>
  <h3>Data sources</h3>
  <ul class="refs">
    <li>Hawaiʻi Climate Data Portal, daily 250 m rainfall and temperature (API key required): <a href="https://www.hawaii.edu/climate-data-portal/">hawaii.edu/climate-data-portal</a>.</li>
    <li>USGS Water Data, daily discharge at 16241600, Mānoa Stream at Woodlawn Drive.</li>
    <li>NOAA NCEI GHCN-Daily, Lyon Arboretum (USC00516128).</li>
    <li>USGS 10 m DEM of Oʻahu, delineated in NREM 662 Homework 10.</li>
  </ul>
  <h3>Software</h3>
  <p>airGR 1.7.9 (Coron et al., 2017) in R; grwat for baseflow separation; Python with pandas, matplotlib, shapely and pyproj for processing and figures.</p>
  <h3>Paper</h3>
  <p>Lee, K. (2026). <i>Basin-Mean Gridded Rainfall Reduces the Apparent Groundwater Loss of a GR5J Model for Mānoa Stream, Oʻahu.</i> Final paper, NREM 662 Watershed Hydrology, University of Hawaiʻi at Mānoa. <a href="assets/Lee_2026_Manoa_GR5J.pdf">PDF</a></p>
</section>
</main>
<footer>NREM 662 Watershed Hydrology · University of Hawaiʻi at Mānoa · <a href="https://github.com/{REPO}">Source on GitHub</a>
  <p class="credit">Banner: Mānoa Valley on 1 m lidar with the modelled 16 August 2026 flood, from <a href="https://karensylee.github.io/MRRpy-HI/">MRRpy-HI</a>. Woodlawn is USGS 16241600, the outlet of this watershed.</p>
</footer>
</body>
</html>
"""
(DOCS / "index.html").write_text(page)
print("wrote", DOCS / "index.html")
