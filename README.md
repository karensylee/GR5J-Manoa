# Basin Rainfall and the Mānoa Stream Water Balance

A daily GR5J rainfall–runoff model of Mānoa Stream above USGS 16241600, Oʻahu, forced five ways: with the Lyon
Arboretum rain gauge, with the Hawaiʻi Climate Data Portal (HCDP) 250 m cell at Lyon, with the mean of the 191 HCDP
cells inside the watershed, and with two gauge variants that isolate the PET source and the reporting time. The gauge
overstates basin rainfall by 54%, and the model's groundwater exchange term absorbs the surplus: the export it needs
falls from 1,904 to 441 mm yr⁻¹ when the basin mean replaces the gauge. Final paper for NREM 662 Watershed
Hydrology, University of Hawaiʻi at Mānoa.

**Project page:** https://karensylee.github.io/GR5J-Manoa/ ·
[Paper (PDF)](docs/assets/Lee_2026_Manoa_GR5J.pdf) ·
[Figures notebook](notebooks/figures.ipynb)

## What is in it

| Path | Contents |
|---|---|
| `code/01_watershed_cells.py` | the HCDP 250 m cells whose centres fall inside the watershed |
| `code/02_pull_hcdp_cells.py` | daily rainfall, Tmin and Tmax for each cell from the HCDP API (`HCDP_KEY` in the environment) |
| `code/03_basin_forcing.py` | basin-mean forcing; the one day missing from every cell is interpolated and flagged |
| `code/05_build_model_input.py`, `05b_build_run_inputs.py` | model inputs for runs B, and C, D, E |
| `code/04_model.R` | GR5J calibration (six starts, Michel search, KGE′) and validation with airGR 1.7.9 |
| `code/04_run_all.sh` | every run in the paper: A–E, the reversed split and the shortened validation, then the benchmarks |
| `code/07_benchmarks.R` | GR4J and day-of-year climatology benchmarks |
| `code/08_*.R` | DEM grids for the maps, Lyne–Hollick baseflow, the exchange flux of every calibration start |
| `code/08_numbers.py` | every number and table in the paper (`paper_v2/numbers.tex`, `paper_v2/tables/`) |
| `notebooks/figures.ipynb` | every data figure, saved with its outputs |
| `code/08_flowchart.tex` | the workflow chart (Fig. 2), TikZ |
| `code/08_build.sh` | numbers, figures, bibliography, the PDF and the project page |
| `code/09_build_page.py` | the GitHub Pages site in `docs/` |
| `paper_v2/` | LaTeX source of the paper |

## Data

The data and model outputs are not in this repository. They come from public sources:

- Hawaiʻi Climate Data Portal, daily 250 m gridded rainfall and temperature (API key required):
  https://www.hawaii.edu/climate-data-portal/
- USGS Water Data, daily discharge at 16241600, Mānoa Stream at Woodlawn Drive.
- NOAA NCEI GHCN-Daily, Lyon Arboretum (USC00516128), gap-filled by the earlier NREM 662 project model.
- USGS 10 m DEM of Oʻahu, with the watershed delineated in NREM 662 Homework 10.

Some inputs come from earlier course work kept outside this folder: the Homework 10 DEM and delineation, the
Homework 12 discharge series and the final-presentation data. `code/paths.py` finds them through `NREM_DIR` (the
course folder, by default the parent of this repository) and `MANOA_GIS` (the watershed polygon and stream lines).

## Run it

R with airGR 1.7.9, grwat and sf; Python 3.10+ with pandas, matplotlib, shapely, pyproj and Jupyter; a TeX
distribution with latex, pdflatex, bibtex and dvisvgm.

```bash
export HCDP_KEY=...                       # only for the download step
python code/01_watershed_cells.py && python code/02_pull_hcdp_cells.py && python code/03_basin_forcing.py
python code/05_build_model_input.py && python code/05b_build_run_inputs.py
code/04_run_all.sh                        # the seven GR5J runs, in parallel, and the benchmarks
code/08_build.sh                          # numbers, figures notebook, paper PDF, project page
```

From the same inputs, `code/04_run_all.sh` reproduces every saved model output byte for byte, and the notebook
reproduces the paper's figures.

## Credits

- airGR: Coron, L., Thirel, G., Delaigue, O., Perrin, C., and Andréassian, V. (2017). The suite of lumped GR
  hydrological models in an R package. *Environmental Modelling & Software*, 94, 166–171.
- `code/hargreavesDay.r` is the Hargreaves PET script supplied with NREM 662.
