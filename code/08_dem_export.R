# Export the HW10 10 m DEM to ASCII grids for plotting: basin window (10 m) and Oʻahu overview (200 m).
suppressPackageStartupMessages(library(sf))
dem <- file.path(Sys.getenv("NREM_DIR", ".."), "HW10/work/oahu_dem")
ws <- st_union(st_read(file.path(Sys.getenv("MANOA_GIS", "../../data/hydrology-manoa"), "watershed_poly.geojson"), quiet = TRUE))
out <- "output/v2_dem"
dir.create(out, showWarnings = FALSE, recursive = TRUE)
b <- st_bbox(ws) + c(-700, -700, 700, 700)
gdal_utils("translate", dem, file.path(out, "manoa_dem_10m.asc"),
           options = c("-of", "AAIGrid", "-projwin", b["xmin"], b["ymax"], b["xmax"], b["ymin"]))
gdal_utils("translate", dem, file.path(out, "oahu_dem_200m.asc"),
           options = c("-of", "AAIGrid", "-tr", "200", "200", "-r", "average"))
cat("bbox", round(b), "\n")
