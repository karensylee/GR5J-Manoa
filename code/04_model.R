# GR5J calibration and validation (airGR 1.7.9 called directly).
# Usage: Rscript 04_model.R <input.csv> <out_dir> [pet=recompute|input]
# Input columns: Date, P (mm/d), Tmin, Tmax, Qobs (mm/d); PET is recomputed (Hargreaves) unless pet=input.
suppressPackageStartupMessages(library(airGR))
args <- commandArgs(trailingOnly = TRUE)
in_csv <- args[1]; out_dir <- args[2]; pet_mode <- if (length(args) >= 3) args[3] else "recompute"
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)
source("code/hargreavesDay.r")
LAT <- 21.3293

d <- read.csv(in_csv, colClasses = c(Date = "Date"))
if (pet_mode == "recompute") d$PET <- hargreavesDay(d$Tmin, d$Tmax, as.POSIXlt(d$Date), LAT)
stopifnot(!anyNA(d$P), !anyNA(d$PET))

per <- list(warmup = as.Date(c("2011-04-28", "2012-09-30")),
            cal = as.Date(c("2012-10-01", "2019-09-30")),
            val_warmup = as.Date(c("2018-10-01", "2019-09-30")),
            val = as.Date(c("2019-10-01", Sys.getenv("VAL_END", "2026-03-02"))))
if (length(args) >= 4 && args[4] == "reverse") {
  per <- list(warmup = as.Date(c("2019-10-01", "2020-09-30")),
              cal = as.Date(c("2020-10-01", "2026-03-02")),
              val_warmup = as.Date(c("2011-04-28", "2012-09-30")),
              val = as.Date(c("2012-10-01", "2019-09-30")))
}
ix <- function(p) which(d$Date >= p[1] & d$Date <= p[2])
dt <- as.POSIXct(d$Date, tz = "UTC")
IM <- CreateInputsModel(FUN_MOD = RunModel_GR5J, DatesR = dt, Precip = d$P, PotEvap = d$PET)

ro_cal <- CreateRunOptions(FUN_MOD = RunModel_GR5J, InputsModel = IM, IndPeriod_Run = ix(per$cal),
                           IndPeriod_WarmUp = ix(per$warmup), verbose = FALSE)
ic_cal <- CreateInputsCrit(FUN_CRIT = ErrorCrit_KGE2, InputsModel = IM, RunOptions = ro_cal,
                           Obs = d$Qobs[ix(per$cal)], warnings = FALSE)

starts <- rbind(c(X1 = 350, X2 = 0, X3 = 90, X4 = 1.7, X5 = 0),
                c(X1 = 300, X2 = -2, X3 = 300, X4 = 1.1, X5 = 0.5),
                c(X1 = 1200, X2 = 1, X3 = 30, X4 = 2.5, X5 = -0.5),
                c(X1 = 6000, X2 = -6, X3 = 30, X4 = 0.5, X5 = 0.007),
                c(X1 = 800, X2 = -10, X3 = 100, X4 = 0.8, X5 = 0.2),
                c(X1 = 3000, X2 = -3, X3 = 60, X4 = 0.6, X5 = -0.2))
cal_runs <- lapply(seq_len(nrow(starts)), function(k) {
  co <- CreateCalibOptions(FUN_MOD = RunModel_GR5J, FUN_CALIB = Calibration_Michel,
                           StartParamList = starts[k, , drop = FALSE])
  cal <- Calibration_Michel(InputsModel = IM, RunOptions = ro_cal, InputsCrit = ic_cal,
                            CalibOptions = co, FUN_MOD = RunModel_GR5J, verbose = FALSE)
  list(param = cal$ParamFinalR, kge = cal$CritFinal)
})
best <- cal_runs[[which.max(sapply(cal_runs, `[[`, "kge"))]]
param <- best$param
starts_tab <- data.frame(start = paste0("start", seq_len(nrow(starts))),
                         KGE2_cal = sapply(cal_runs, `[[`, "kge"),
                         t(sapply(cal_runs, `[[`, "param")), row.names = NULL)
write.csv(data.frame(starts_tab[1:2], signif(starts_tab[-(1:2)], 5)),
          file.path(out_dir, "calibration_multistart.csv"), row.names = FALSE)

sim <- function(p, per_run, per_wu) {
  ro <- CreateRunOptions(FUN_MOD = RunModel_GR5J, InputsModel = IM, IndPeriod_Run = ix(per_run),
                         IndPeriod_WarmUp = ix(per_wu), verbose = FALSE)
  o <- RunModel_GR5J(InputsModel = IM, RunOptions = ro, Param = p)
  data.frame(Date = d$Date[ix(per_run)], P = d$P[ix(per_run)], PET = d$PET[ix(per_run)],
             Qobs = d$Qobs[ix(per_run)], Qsim = o$Qsim, AE = o$AE, AExch = o$AExch)
}
s_cal <- sim(param, per$cal, per$warmup)
s_val <- sim(param, per$val, per$val_warmup)

metrics <- function(o, s) {
  ok <- !is.na(o) & !is.na(s)
  o <- o[ok]; s <- s[ok]
  r <- cor(o, s); g <- (sd(s) / mean(s)) / (sd(o) / mean(o)); b <- mean(s) / mean(o)
  kge <- 1 - sqrt((r - 1)^2 + (g - 1)^2 + (b - 1)^2)
  nse <- 1 - sum((o - s)^2) / sum((o - mean(o))^2)
  lo <- log(o + 0.01); ls <- log(s + 0.01)
  lognse <- 1 - sum((lo - ls)^2) / sum((lo - mean(lo))^2)
  pbias <- 100 * sum(s - o) / sum(o)
  c(KGE2 = kge, r = r, gamma = g, beta = b, NSE = nse, logNSE = lognse, PBIAS_pct = pbias, n_days = length(o))
}
eff <- rbind(calibration = metrics(s_cal$Qobs, s_cal$Qsim), validation = metrics(s_val$Qobs, s_val$Qsim))
write.csv(round(eff, 4), file.path(out_dir, "efficiency.csv"))

exch_range <- do.call(rbind, lapply(seq_along(cal_runs), function(k) {
  sk <- sim(cal_runs[[k]]$param, per$cal, per$warmup)
  data.frame(start = k, KGE2_cal = cal_runs[[k]]$kge, X1 = cal_runs[[k]]$param[1], X2 = cal_runs[[k]]$param[2],
             Exch_mm_yr = sum(sk$AExch) / (nrow(sk) / 365.25),
             KGE2_val = metrics(sim(cal_runs[[k]]$param, per$val, per$val_warmup)$Qobs,
                                sim(cal_runs[[k]]$param, per$val, per$val_warmup)$Qsim)["KGE2"])
}))
write.csv(exch_range, file.path(out_dir, "multistart_exchange_range.csv"), row.names = FALSE)
ptab <- data.frame(parameter = paste0("X", 1:5), value = signif(param, 5),
                   unit = c("mm", "mm/d", "mm", "d", "-"))
write.csv(ptab, file.path(out_dir, "calibrated_parameters.csv"), row.names = FALSE)

wb <- function(s, k) data.frame(period = k, years = round(nrow(s) / 365.25, 2),
  P_mm_yr = sum(s$P) / (nrow(s) / 365.25), PET_mm_yr = sum(s$PET) / (nrow(s) / 365.25),
  Qobs_mm_yr = sum(s$Qobs, na.rm = TRUE) / (nrow(s) / 365.25),
  Qsim_mm_yr = sum(s$Qsim) / (nrow(s) / 365.25), AE_mm_yr = sum(s$AE) / (nrow(s) / 365.25),
  Exch_mm_yr = sum(s$AExch) / (nrow(s) / 365.25))
wbt <- rbind(wb(s_cal, "calibration"), wb(s_val, "validation"))
write.csv(data.frame(wbt[1:2], round(wbt[-(1:2)], 1)), file.path(out_dir, "water_balance.csv"), row.names = FALSE)

write.csv(rbind(transform(s_cal, period = "calibration"), transform(s_val, period = "validation")),
          file.path(out_dir, "simulated_daily.csv"), row.names = FALSE)
cat("PARAM:", signif(param, 5), "\n"); print(round(eff, 3)); print(wbt, digits = 4)
