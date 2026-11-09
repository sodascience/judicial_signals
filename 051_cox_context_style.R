# Model 2 of the cumulative structure: context + style.
#
# Adds stylistic features (042_stylistic_extract_survival.py: length,
# avg_word_length) on top of model 1's context covariates (050). Same
# weighted Cox / robust=TRUE approach and same rationale for it - see
# 050_cox_context.R's header and docs/survival_migration.md. Also same
# choice of court_type (coarse court tier) over the specific court
# (`creator`) - see 050's header for why.
#
# Rows are excluded (not dropped upstream) if event is unresolved (see 050)
# OR has_usable_text is FALSE - a style model needs text to have a style.
# 041/042 deliberately keep those rows in their own output so other models
# (e.g. model 1, which needs no text at all) aren't affected; the filtering
# happens here, at the point that actually needs it.
#
# NOTE: 041's has_usable_text column is written by polars as lowercase
# "true"/"false" strings, which R's read.csv does NOT parse as logical (R's
# own literals are TRUE/FALSE) - it reads as character. Converted
# explicitly below. Any future R script reading a polars-written boolean
# column will hit the same thing; caught here by actually running this
# script against test data before treating it as correct, not by
# inspection - an unconverted has_usable_text would have silently included
# every row (a character column is always "truthy" in a subset).
#
# Input:
#   processed_data/041_build_survival_cohort_<seed>.csv
#   processed_data/042_stylistic_extract_survival_<seed>.csv
#
# Output:
#   processed_data/051_cox_context_style_hr_42.csv        (hazard ratio table)
#   processed_data/051_cox_context_style_phtest_42.csv    (cox.zph PH diagnostics)
#   processed_data/051_cox_context_style_summary_42.csv   (model summary)

library(survival)
source("src/cox_covariates.R")

source("src/pipeline_config.py", local = TRUE)
model_name <- "051_context_style"
cohort_csv <- paste0("processed_data/041_build_survival_cohort_", DEFAULT_SEED, ".csv")
style_csv <- paste0("processed_data/042_stylistic_extract_survival_", DEFAULT_SEED, ".csv")
hr_output_csv <- paste0("processed_data/051_cox_context_style_hr_", DEFAULT_SEED, ".csv")
phtest_output_csv <- paste0("processed_data/051_cox_context_style_phtest_", DEFAULT_SEED, ".csv")
summary_output_csv <- paste0("processed_data/051_cox_context_style_summary_", DEFAULT_SEED, ".csv")

if (!file.exists(cohort_csv)) {
  stop(paste0(cohort_csv, " not found. Run 041_build_survival_cohort.py first."))
}
if (!file.exists(style_csv)) {
  stop(paste0(style_csv, " not found. Run 042_stylistic_extract_survival.py first."))
}

cohort <- read.csv(cohort_csv)
style <- read.csv(style_csv)
df <- merge(cohort, style, by = "ecli")
if (nrow(df) != nrow(cohort)) {
  stop(sprintf(
    "Join dropped rows: %d cohort rows, %d after merging with style features. Every cohort ECLI should have a style row from 042.",
    nrow(cohort), nrow(df)
  ))
}

df$has_usable_text <- df$has_usable_text == "true"  # see NOTE above

n_total <- nrow(df)
n_unresolved_event <- sum(is.na(df$event))
n_no_text <- sum(!is.na(df$event) & !df$has_usable_text)
df <- df[!is.na(df$event) & df$has_usable_text, ]

cat(sprintf(
  "Loaded %d rows (%d excluded: unresolved event/time; %d excluded: no extractable text) -> %d used\n",
  n_total, n_unresolved_event, n_no_text, nrow(df)
))

df <- prepare_context_factors(df)

fit <- coxph(
  Surv(time_days, event) ~ court_type + subject + length + avg_word_length,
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
