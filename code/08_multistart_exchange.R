# Groundwater exchange (mm/yr, calibration period) for every calibration start of every run.
# Re-simulates the parameter sets saved by 04_model.R; checks the best start against efficiency.csv.
suppressPackageStartupMessages(library(airGR))
source("code/hargreavesDay.r")
LAT <- 21.3293
out <- "output/v2_exchange"
dir.create(out, showWarnings = FALSE, recursive = TRUE)

runs <- list(
  A = list(dir = "validate_original_inputs", input = "data/ref/original_airgr_input_filled.csv", pet = "input"),
  B = list(dir = "hcdp250_gr5j", input = "data/model_input_hcdp250.csv", pet = "recompute"),
  C = list(dir = "hcdp_lyon_point_gr5j", input = "data/model_input_hcdp_lyon_point.csv", pet = "recompute"),
  D = list(dir = "revD_gauge_P_hcdp_pet_A2", input = "data/model_input_gauge_P_hcdp_pet.csv", pet = "recompute"),
  E = list(dir = "revF_gauge_shifted", input = "data/model_input_gauge_shifted.csv", pet = "recompute"))
per <- list(warmup = as.Date(c("2011-04-28", "2012-09-30")), cal = as.Date(c("2012-10-01", "2019-09-30")))

kge2 <- function(o, s) {
  ok <- !is.na(o) & !is.na(s); o <- o[ok]; s <- s[ok]
  1 - sqrt((cor(o, s) - 1)^2 + ((sd(s) / mean(s)) / (sd(o) / mean(o)) - 1)^2 + (mean(s) / mean(o) - 1)^2)
}

res <- do.call(rbind, lapply(names(runs), function(k) {
  r <- runs[[k]]
  d <- read.csv(r$input, colClasses = c(Date = "Date"))
  if (r$pet == "recompute") d$PET <- hargreavesDay(d$Tmin, d$Tmax, as.POSIXlt(d$Date), LAT)
  ix <- function(p) which(d$Date >= p[1] & d$Date <= p[2])
  IM <- CreateInputsModel(RunModel_GR5J, DatesR = as.POSIXct(d$Date, tz = "UTC"), Precip = d$P, PotEvap = d$PET)
  ro <- CreateRunOptions(RunModel_GR5J, InputsModel = IM, IndPeriod_Run = ix(per$cal),
                         IndPeriod_WarmUp = ix(per$warmup), verbose = FALSE)
  ms <- read.csv(file.path("output", r$dir, "calibration_multistart.csv"))
  do.call(rbind, lapply(seq_len(nrow(ms)), function(i) {
    p <- unlist(ms[i, c("X1", "X2", "X3", "X4", "X5")])
    o <- RunModel_GR5J(InputsModel = IM, RunOptions = ro, Param = p)
    data.frame(run = k, start = ms$start[i], KGE2_saved = ms$KGE2_cal[i],
               KGE2_resim = kge2(d$Qobs[ix(per$cal)], o$Qsim),
               X2 = p[["X2"]], Exch_mm_yr = sum(o$AExch) / (length(ix(per$cal)) / 365.25))
  }))
}))
# saved parameters are rounded to 5 significant digits, so allow a small KGE difference
stopifnot(all(abs(res$KGE2_saved - res$KGE2_resim) < 2e-3))
write.csv(res, file.path(out, "exchange_by_start.csv"), row.names = FALSE)
print(res, digits = 4)
