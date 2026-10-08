# Model 3 of the cumulative structure: context + style + theory-driven
# textual constructs.
#
# *** theory_* covariates are PLACEHOLDER DATA (044_theory_constructs_
# placeholder.py) - independent random draws with no relationship to
# judgement text. Any coefficient, hazard ratio, or p-value this script
# prints for a theory_* term is meaningless and MUST NOT be reported or
# interpreted. It is entirely plausible (and expected) for one or more of
# them to look "significant" by chance alone - that is not a finding, it
# is what noise does with 8 extra covariates. This script exists only to
# have model 3's code built and tested (join, dynamic formula, output
# shape) before a validated annotation pipeline replaces 044. See
# docs/survival_migration.md. ***
#
# Otherwise identical in approach to 050/051: weighted Cox, robust=TRUE
# (Barlow-style case-cohort approximation - see 050's header for why),
# rows excluded if event is unresolved or has_usable_text is FALSE, and
# court_type (coarse court tier) used in place of the specific court
# (`creator`) - see 050's header for why.
#
# theory_* columns are picked up dynamically (grep on the "theory_" prefix)
# rather than hardcoded, so this script doesn't need editing if 044 is
# ever replaced with a different set of named constructs - same approach
# 072_tfidf_lasso_glmnet_legacy.R already uses for its tfidf_ columns.
#
# Input:
#   processed_data/042_survival_cohort_42.csv
#   processed_data/043_stylistic_features_survival_42.csv
#   processed_data/044_theory_constructs_placeholder_42.csv
#
# Output:
#   processed_data/052_context_style_theory_cox_hr_42.csv       (hazard ratio table)
#   processed_data/052_context_style_theory_cox_phtest_42.csv   (cox.zph PH diagnostics)

library(survival)
source("src/cox_covariates.R")

seed <- 42
model_name <- "052_context_style_theory"
cohort_csv <- paste0("processed_data/042_survival_cohort_", seed, ".csv")
style_csv <- paste0("processed_data/043_stylistic_features_survival_", seed, ".csv")
theory_csv <- paste0("processed_data/044_theory_constructs_placeholder_", seed, ".csv")
hr_output_csv <- paste0("processed_data/052_context_style_theory_cox_hr_", seed, ".csv")
phtest_output_csv <- paste0("processed_data/052_context_style_theory_cox_phtest_", seed, ".csv")
summary_output_csv <- paste0("processed_data/052_context_style_theory_cox_summary_", seed, ".csv")

for (path in c(cohort_csv, style_csv, theory_csv)) {
  if (!file.exists(path)) {
    stop(paste0(path, " not found. Run 042/043/044 first."))
  }
}

cohort <- read.csv(cohort_csv)
style <- read.csv(style_csv)
theory <- read.csv(theory_csv)

df <- merge(cohort, style, by = "ecli")
df <- merge(df, theory, by = "ecli")
if (nrow(df) != nrow(cohort)) {
  stop(sprintf(
    "Join dropped rows: %d cohort rows, %d after merging style+theory features. Every cohort ECLI should have exactly one row from each of 043 and 044.",
    nrow(cohort), nrow(df)
  ))
}

df$has_usable_text <- df$has_usable_text == "true"  # see 051's header note

n_total <- nrow(df)
n_unresolved_event <- sum(is.na(df$event))
n_no_text <- sum(!is.na(df$event) & !df$has_usable_text)
df <- df[!is.na(df$event) & df$has_usable_text, ]

cat(sprintf(
  "Loaded %d rows (%d excluded: unresolved event/time; %d excluded: no extractable text) -> %d used\n",
  n_total, n_unresolved_event, n_no_text, nrow(df)
))

df <- prepare_context_factors(df)

theory_cols <- grep("^theory_", names(df), value = TRUE)
cat(sprintf("Theory-construct columns (PLACEHOLDER - see script header): %s\n", paste(theory_cols, collapse = ", ")))

formula_str <- paste(
  "Surv(time_days, event) ~ court_type + subject + length + avg_word_length +",
  paste(theory_cols, collapse = " + ")
)
fit <- coxph(as.formula(formula_str), data = df, weights = weight, robust = TRUE)

cat("\n*** theory_* coefficients below are fit on PLACEHOLDER data - not interpretable, do not report ***\n")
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
hr_table$placeholder <- grepl("^theory_", hr_table$term)
write.csv(hr_table, hr_output_csv, row.names = FALSE)
cat(sprintf("\nSaved hazard ratio table to %s (see 'placeholder' column)\n", hr_output_csv))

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
