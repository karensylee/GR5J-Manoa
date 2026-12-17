# Lyne-Hollick baseflow separation (grwat, a = 0.925, 3 passes) on the HW12 discharge series,
# exactly as in HW12/Hw12_KarenLee.R. Stops unless the HW12 baseflow shares are reproduced.
.libPaths(c(.libPaths(), "~/R/x86_64-pc-linux-gnu-library/4.5"))
suppressPackageStartupMessages(library(grwat))
hw <- file.path(Sys.getenv("NREM_DIR", ".."), "HW12/output")
out <- "output/v2_baseflow"
dir.create(out, showWarnings = FALSE, recursive = TRUE)

q <- read.csv(file.path(hw, "manoa_daily_discharge.csv"), colClasses = c(Date = "Date"))
qfill <- approx(as.numeric(q$Date), q$Q, xout = as.numeric(q$Date))$y
q$Qbase <- gr_baseflow(qfill, method = "lynehollick", a = 0.925, passes = 3)
q$Qbase[is.na(q$Q)] <- NA

share <- function(d) 100 * sum(d$Qbase, na.rm = TRUE) / sum(d$Q, na.rm = TRUE)
wy <- function(y, end = as.Date(paste0(y, "-09-30"))) q[q$Date >= as.Date(paste0(y - 1, "-10-01")) & q$Date <= end, ]
res <- data.frame(scope = c("record", "WY2012", "WY2026"),
                  start = c(min(q$Date), as.Date("2011-10-01"), as.Date("2025-10-01")),
                  end = c(max(q$Date), as.Date("2012-09-30"), max(q$Date)),
                  baseflow_pct = c(share(q), share(wy(2012)), share(wy(2026, max(q$Date)))))

ref_rec <- read.csv(file.path(hw, "flow_contribution.csv"))
ref_wy <- read.csv(file.path(hw, "separation_water_years.csv"))
ref <- c(ref_rec$baseflow_pct[ref_rec$method == "lynehollick"],
         ref_wy$pct[ref_wy$water_year == 2012 & ref_wy$component == "Baseflow"],
         ref_wy$pct[ref_wy$water_year == 2026 & ref_wy$component == "Baseflow"])
stopifnot(all(abs(res$baseflow_pct - ref) < 0.05))

jk <- ref_rec$baseflow_pct[ref_rec$method == "jakeman"]
res <- rbind(res, data.frame(scope = "record_jakeman_HW12", start = min(q$Date), end = max(q$Date), baseflow_pct = jk))
write.csv(res, file.path(out, "baseflow_shares.csv"), row.names = FALSE)
write.csv(q, file.path(out, "baseflow_daily.csv"), row.names = FALSE)
print(res)
