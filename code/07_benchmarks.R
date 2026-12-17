suppressPackageStartupMessages(library(airGR))
source("code/hargreavesDay.r")
d <- read.csv("data/model_input_hcdp250.csv", colClasses = c(Date = "Date"))
d$PET <- hargreavesDay(d$Tmin, d$Tmax, as.POSIXlt(d$Date), 21.3293)
cal <- d$Date >= as.Date("2012-10-01") & d$Date <= as.Date("2019-09-30")
val <- d$Date >= as.Date("2019-10-01") & d$Date <= as.Date("2026-03-02")
kge2 <- function(o, s) { ok <- !is.na(o) & !is.na(s); o <- o[ok]; s <- s[ok]
  r <- cor(o, s); g <- (sd(s)/mean(s))/(sd(o)/mean(o)); b <- mean(s)/mean(o)
  c(KGE2 = 1 - sqrt((r-1)^2 + (g-1)^2 + (b-1)^2), NSE = 1 - sum((o-s)^2)/sum((o-mean(o))^2)) }
# Benchmark 1: day-of-year climatology of calibration-period discharge
doy <- function(x) as.integer(format(x, "%j"))
clim <- tapply(d$Qobs[cal], doy(d$Date[cal]), mean, na.rm = TRUE)
clim_val <- clim[as.character(doy(d$Date[val]))]
b1 <- rbind(climatology = kge2(d$Qobs[val], as.numeric(clim_val)))
# Benchmark 2: GR4J on the same forcing, single-start Michel calibration
dt <- as.POSIXct(d$Date, tz = "UTC")
ix <- function(m) which(m)
IM <- CreateInputsModel(FUN_MOD = RunModel_GR4J, DatesR = dt, Precip = d$P, PotEvap = d$PET)
wu <- d$Date >= as.Date("2011-04-28") & d$Date <= as.Date("2012-09-30")
ro <- CreateRunOptions(FUN_MOD = RunModel_GR4J, InputsModel = IM, IndPeriod_Run = ix(cal), IndPeriod_WarmUp = ix(wu), verbose = FALSE)
ic <- CreateInputsCrit(FUN_CRIT = ErrorCrit_KGE2, InputsModel = IM, RunOptions = ro, Obs = d$Qobs[cal], warnings = FALSE)
co <- CreateCalibOptions(FUN_MOD = RunModel_GR4J, FUN_CALIB = Calibration_Michel)
p4 <- Calibration_Michel(InputsModel = IM, RunOptions = ro, InputsCrit = ic, CalibOptions = co, FUN_MOD = RunModel_GR4J, verbose = FALSE)$ParamFinalR
wuv <- d$Date >= as.Date("2018-10-01") & d$Date <= as.Date("2019-09-30")
ro_v <- CreateRunOptions(FUN_MOD = RunModel_GR4J, InputsModel = IM, IndPeriod_Run = ix(val), IndPeriod_WarmUp = ix(wuv), verbose = FALSE)
o <- RunModel_GR4J(InputsModel = IM, RunOptions = ro_v, Param = p4)
ro_c <- CreateRunOptions(FUN_MOD = RunModel_GR4J, InputsModel = IM, IndPeriod_Run = ix(cal), IndPeriod_WarmUp = ix(wu), verbose = FALSE)
oc <- RunModel_GR4J(InputsModel = IM, RunOptions = ro_c, Param = p4)
b2 <- rbind(GR4J_calibrated = c(kge2(d$Qobs[cal], oc$Qsim), NA)[1:2],
            GR4J_validation = kge2(d$Qobs[val], o$Qsim))
res <- data.frame(model = c("climatology (calibration DOY mean)", "GR4J same forcing (cal)", "GR4J same forcing (val)"),
                  KGE2 = c(b1[1, 1], b2[1, 1], b2[2, 1]), NSE = c(b1[1, 2], b2[1, 2], b2[2, 2]))
res$KGE2 <- round(res$KGE2, 3); res$NSE <- round(res$NSE, 3)
dir.create("output/benchmarks", showWarnings = FALSE)
write.csv(res, "output/benchmarks/benchmarks.csv", row.names = FALSE)
print(res)
cat("GR4J params:", round(p4, 3), "\n")
