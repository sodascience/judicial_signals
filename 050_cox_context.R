# Model 1 of the cumulative structure: context only (court type, legal subject).
#
# Weighted Cox proportional-hazards model on the case-cohort survival table
# (041_build_survival_cohort.py). Weighting follows Barlow (1999): case-
# cohort weights from 041 (weight=1 for citation events, 1/sampling_fraction
# for subcohort non-events) are passed as coxph observation weights with
# robust=TRUE (sandwich variance) - the standard approximation used when
# fitting a case-cohort design with ordinary weighted partial likelihood
# rather than the dedicated survival::cch() estimator. This choice matters
# beyond this script: glmnet's penalized Cox (family="cox", used for the
# later elastic-net TF-IDF model) only supports observation weights, not
# cch()'s pseudo-likelihood, so using the same weighting scheme here keeps
# the low-dimensional and penalized models methodologically consistent
# with each other. See docs/survival_migration.md.
#
# Calendar year is deliberately NOT included as a covariate: the study
# design handles follow-up time directly via time_days, so year would only
# be included to model a secular trend, which hasn't been substantively
# justified - not merely to "give more time to be cited" as in the old
# logistic pipeline. court_type/subject are factors prepared by
# src/cox_covariates.R (rare levels pooled, large reference level, no
# 0-event levels) rather than left to R's alphabetical-first reference,
# which here was a 1-row court and caused infinite coefficients.
#
# Uses court_type (coarse court tier - Rechtbank/Gerechtshof/TypeHR/etc,
# computed once in 041 via src/courts.py), not the specific court
# (`creator`, ~24 distinct courts). Requested directly rather than
# inferred - fewer levels (about 6) also means fewer parameters relative
# to the number of events, which matters given how few events this cohort
# has.
#
# Rows with event == NA (manual-sourced citations with an unknown date, see
# docs/survival_migration.md) are excluded - a Cox model cannot use them
# without a known event/censoring time, and 041 deliberately does not
# impute one.
#
# Input:
#   processed_data/041_build_survival_cohort_<seed>.csv
#
# Output:
#   processed_data/050_cox_context_hr_42.csv        (hazard ratio table)
#   processed_data/050_cox_context_phtest_42.csv     (cox.zph PH diagnostics)
#   processed_data/050_cox_context_summary_42.csv    (n, events, concordance - read by 090)

library(survival)
source("src/cox_covariates.R")

source("src/pipeline_config.py", local = TRUE)
model_name <- "050_context"
INPUT_CSV <- paste0("processed_data/041_build_survival_cohort_", DEFAULT_SEED, ".csv")
hr_output_csv <- paste0("processed_data/050_cox_context_hr_", DEFAULT_SEED, ".csv")
phtest_output_csv <- paste0("processed_data/050_cox_context_phtest_", DEFAULT_SEED, ".csv")
summary_output_csv <- paste0("processed_data/050_cox_context_summary_", DEFAULT_SEED, ".csv")

if (!file.exists(INPUT_CSV)) {
  stop(paste0(INPUT_CSV, " not found. Run 041_build_survival_cohort.py first."))
}

df <- read.csv(INPUT_CSV)
n_total <- nrow(df)
df <- df[!is.na(df$event), ]
n_excluded <- n_total - nrow(df)
cat(sprintf(
  "Loaded %d rows (%d excluded: unresolved event/time - manual-sourced, undated citations)\n",
  nrow(df), n_excluded
))

df <- prepare_context_factors(df)

fit <- coxph(
  Surv(time_days, event) ~ court_type + subject,
  data = df,
  weights = weight,
  robust = TRUE
)

cat("\n--- Model summary ---\n")
print(summary(fit))

s <- summary(fit)
hr_table <- data.frame(
  term = rownames(s$coefficients),
  coef = s$coefficients[, "coef"],
  hazard_ratio = s$coefficients[, "exp(coef)"],
  robust_se = s$coefficients[, "robust se"],
  ci_lower = s$conf.int[, "lower .95"],
  ci_upper = s$conf.int[, "upper .95"],
  p_value = s$coefficients[, "Pr(>|z|)"],
  row.names = NULL
)
write.csv(hr_table, hr_output_csv, row.names = FALSE)
cat(sprintf("\nSaved hazard ratio table to %s\n", hr_output_csv))

cat("\n--- Proportional hazards diagnostics (cox.zph) ---\n")
zph <- cox.zph(fit)
print(zph)

zph_table <- as.data.frame(zph$table)
zph_table$term <- rownames(zph_table)
write.csv(zph_table, phtest_output_csv, row.names = FALSE)
cat(sprintf("Saved PH diagnostics to %s\n", phtest_output_csv))

cat(sprintf("\nConcordance: %.4f (se = %.4f)\n", fit$concordance["concordance"], fit$concordance["std"]))

model_summary <- data.frame(
  model = model_name,
  n_total = n_total,
  n_used = nrow(df),
  n_events = sum(df$event),
  concordance = as.numeric(fit$concordance["concordance"]),
  concordance_se = as.numeric(fit$concordance["std"])
)
write.csv(model_summary, summary_output_csv, row.names = FALSE)
cat(sprintf("Saved model summary to %s\n", summary_output_csv))
