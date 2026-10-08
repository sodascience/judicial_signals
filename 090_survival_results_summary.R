# Results summary for the cumulative Cox model structure (models 1-4).
#
# Replaces 090_confusion_matrix_summary.py (deleted - accuracy/precision/
# recall/F1 are the wrong lens for an explanatory survival design; see the
# brief and docs/survival_migration.md). Compiles what the brief asks the
# Results section to emphasize instead: hazard ratios and uncertainty
# intervals for the prespecified low-dimensional variables, concordance,
# PH diagnostics, and lexical stability for the exploratory TF-IDF block -
# not predictive accuracy metrics.
#
# Reads only the CSVs each model script (050/051/052/053) already saves -
# does not refit any model. If a required model's outputs are missing, run
# that model's script first. Model 3 (052) is OPTIONAL: it is the placeholder
# theory model (044 is set aside), so if its outputs are absent it is skipped
# with a note instead of stopping the summary.
#
# *** Any theory_* row (flagged in the 'placeholder' column below) is
# fit on placeholder data (044) and is not interpretable - see 052/053's
# headers and docs/survival_migration.md. ***
#
# Input:
#   processed_data/050_context_cox_{hr,phtest,summary}_42.csv
#   processed_data/051_context_style_cox_{hr,phtest,summary}_42.csv
#   processed_data/052_context_style_theory_cox_{hr,phtest,summary}_42.csv
#   processed_data/053_elastic_net_cox_{hr,stability,summary}_42.csv
#
# Output:
#   processed_data/090_model_comparison_42.csv        (n, events, concordance per model, all 4)
#   processed_data/090_hazard_ratios_combined_42.csv  (models 1-3's HR/CI/p-value tables, tagged by model)
#   processed_data/090_ph_diagnostics_combined_42.csv (cox.zph results for models 1-3)
#
# Model 4's coefficient table (053_elastic_net_cox_hr_42.csv) is
# deliberately NOT merged into 090_hazard_ratios_combined - it has no CI or
# p-value columns at all (the brief's point: exploratory penalized
# coefficients, not inferential ones), so forcing it into the same schema
# as models 1-3 would misleadingly imply it's the same kind of estimate.
# It's summarized separately below instead, alongside its own stability
# table (053_elastic_net_cox_stability_42.csv).

seed <- 42

model_summary_csvs <- c(
  "050_context" = paste0("processed_data/050_context_cox_summary_", seed, ".csv"),
  "051_context_style" = paste0("processed_data/051_context_style_cox_summary_", seed, ".csv"),
  "052_context_style_theory" = paste0("processed_data/052_context_style_theory_cox_summary_", seed, ".csv"),
  "053_elastic_net" = paste0("processed_data/053_elastic_net_cox_summary_", seed, ".csv")
)
hr_csvs <- c(
  "050_context" = paste0("processed_data/050_context_cox_hr_", seed, ".csv"),
  "051_context_style" = paste0("processed_data/051_context_style_cox_hr_", seed, ".csv"),
  "052_context_style_theory" = paste0("processed_data/052_context_style_theory_cox_hr_", seed, ".csv")
)
phtest_csvs <- c(
  "050_context" = paste0("processed_data/050_context_cox_phtest_", seed, ".csv"),
  "051_context_style" = paste0("processed_data/051_context_style_cox_phtest_", seed, ".csv"),
  "052_context_style_theory" = paste0("processed_data/052_context_style_theory_cox_phtest_", seed, ".csv")
)
elastic_net_hr_csv <- paste0("processed_data/053_elastic_net_cox_hr_", seed, ".csv")
stability_csv <- paste0("processed_data/053_elastic_net_cox_stability_", seed, ".csv")

comparison_output_csv <- paste0("processed_data/090_model_comparison_", seed, ".csv")
hr_output_csv <- paste0("processed_data/090_hazard_ratios_combined_", seed, ".csv")
phtest_output_csv <- paste0("processed_data/090_ph_diagnostics_combined_", seed, ".csv")

optional_models <- "052_context_style_theory"

read_tagged <- function(paths) {
  skipped <- names(paths)[!file.exists(paths) & names(paths) %in% optional_models]
  if (length(skipped) > 0) {
    cat(sprintf("NOTE: skipping optional model(s) with no saved outputs: %s\n", paste(skipped, collapse = ", ")))
    paths <- paths[!names(paths) %in% skipped]
  }
  missing <- paths[!file.exists(paths)]
  if (length(missing) > 0) {
    stop(paste0(
      "Missing model output(s): ", paste(missing, collapse = ", "),
      ". Run the corresponding model script(s) first."
    ))
  }
  tables <- lapply(names(paths), function(model) {
    df <- read.csv(paths[[model]])
    df$model <- model
    df
  })
  do.call(rbind, tables)
}

# --- Model comparison: n, events, concordance (not accuracy/F1) ---

comparison <- read_tagged(model_summary_csvs)
comparison <- comparison[, c("model", "n_total", "n_used", "n_events", "concordance", "concordance_se")]
write.csv(comparison, comparison_output_csv, row.names = FALSE)

cat("=== Model comparison (concordance, not accuracy/F1 - see docs/survival_migration.md) ===\n")
print(comparison, row.names = FALSE)
cat(sprintf("Saved to %s\n\n", comparison_output_csv))

# --- Hazard ratios + CIs, models 1-3 (all coxph fits, same schema) ---

hr_combined <- read_tagged(hr_csvs)
write.csv(hr_combined, hr_output_csv, row.names = FALSE)

n_placeholder <- sum(hr_combined$placeholder)
cat(sprintf(
  "=== Hazard ratios + 95%% CI, models 1-3 (%d rows, %d flagged placeholder - not interpretable) ===\n",
  nrow(hr_combined), n_placeholder
))
cat(sprintf("Saved to %s\n\n", hr_output_csv))

# --- Model 4: penalized coefficients (no CI/p-value - see header) + stability ---

cat("=== Model 4 (exploratory, elastic-net TF-IDF): penalized coefficients ===\n")
if (file.exists(elastic_net_hr_csv)) {
  en_hr <- read.csv(elastic_net_hr_csv)
  n_nonzero_penalized <- sum(en_hr$penalized & en_hr$coef != 0)
  n_penalized <- sum(en_hr$penalized)
  cat(sprintf(
    "%d of %d tfidf_ terms nonzero at lambda.1se (single-fit result - see stability below for the number that matters)\n",
    n_nonzero_penalized, n_penalized
  ))
  cat("Context/style/theory terms (unpenalized) at lambda.1se:\n")
  print(en_hr[!en_hr$penalized, c("term", "coef", "hazard_ratio", "placeholder")], row.names = FALSE)
} else {
  cat(sprintf("Not found: %s. Run 053_elastic_net_cox.R first.\n", elastic_net_hr_csv))
}
cat("\n")

# --- PH diagnostics, models 1-3 (model 4 is not a coxph fit) ---

phtest_combined <- read_tagged(phtest_csvs)
# same convention as the HR tables' placeholder flag (grepl on the theory_
# prefix), computed directly from the term name rather than joined from
# the HR tables - simpler, and avoids a join that could itself mismatch.
phtest_combined$placeholder <- grepl("^theory_", phtest_combined$term)
write.csv(phtest_combined, phtest_output_csv, row.names = FALSE)

violations <- phtest_combined[phtest_combined$term != "GLOBAL" & phtest_combined$p < 0.05, ]
cat("=== Proportional hazards diagnostics (models 1-3; model 4 has no PH test) ===\n")
if (nrow(violations) > 0) {
  cat(sprintf("%d term(s) show evidence against the PH assumption (p < 0.05):\n", nrow(violations)))
  print(violations[, c("model", "term", "chisq", "df", "p", "placeholder")], row.names = FALSE)
  if (any(violations$placeholder)) {
    cat("NOTE: at least one flagged term is placeholder data (theory_*) - not a real PH violation, not interpretable.\n")
  }
} else {
  cat("No term shows evidence against the PH assumption at p < 0.05.\n")
}
cat(sprintf("Saved to %s\n\n", phtest_output_csv))

# --- Lexical stability (model 4's exploratory TF-IDF block) ---

cat("=== Lexical stability (model 4, bootstrap selection frequency - not p-values) ===\n")
if (file.exists(stability_csv)) {
  stability <- read.csv(stability_csv)
  stability <- stability[order(-stability$selection_frequency), ]
  cat("Top 10 most stable tfidf_ terms:\n")
  print(head(stability, 10), row.names = FALSE)
} else {
  cat(sprintf("Not found: %s. Run 053_elastic_net_cox.R first.\n", stability_csv))
}
