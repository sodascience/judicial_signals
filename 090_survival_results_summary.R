# Results summary for the available Cox models (050, 051 and 052).
#
# Replaces 090_confusion_matrix_summary.py (deleted - accuracy/precision/
# recall/F1 are the wrong lens for an explanatory survival design; see the
# brief and docs/survival_migration.md). Compiles what the brief asks the
# Results section to emphasize instead: hazard ratios and uncertainty
# intervals for the prespecified low-dimensional variables, concordance,
# PH diagnostics, and lexical stability for the exploratory TF-IDF block -
# not predictive accuracy metrics.
#
# Reads only the CSVs each model script (050/051/052) already saves -
# does not refit any model. If a required model's outputs are missing, run
# that model's script first.
#
# Input:
#   processed_data/050_cox_context_{hr,phtest,summary}_42.csv
#   processed_data/051_cox_context_style_{hr,phtest,summary}_42.csv
#   processed_data/052_cox_context_style_tfidf_{hr,stability,summary}_42.csv
#
# Output:
#   processed_data/090_model_comparison_42.csv        (n, events, concordance per model)
#   processed_data/090_hazard_ratios_combined_42.csv  (050/051 HR/CI/p-value tables, tagged by model)
#   processed_data/090_ph_diagnostics_combined_42.csv (cox.zph results for 050/051)
#
# The lexical model's coefficient table (052_cox_context_style_tfidf_hr_42.csv) is
# deliberately NOT merged into 090_hazard_ratios_combined - it has no CI or
# p-value columns at all (the brief's point: exploratory penalized
# coefficients, not inferential ones), so forcing it into the same schema
# as 050/051 would misleadingly imply it's the same kind of estimate.
# It's summarized separately below instead, alongside its own stability
# table (052_cox_context_style_tfidf_stability_42.csv).

source("src/pipeline_config.py", local = TRUE)

model_summary_csvs <- c(
  "050_context" = paste0("processed_data/050_cox_context_summary_", DEFAULT_SEED, ".csv"),
  "051_context_style" = paste0("processed_data/051_cox_context_style_summary_", DEFAULT_SEED, ".csv"),
  "052_context_style_tfidf" = paste0("processed_data/052_cox_context_style_tfidf_summary_", DEFAULT_SEED, ".csv")
)
hr_csvs <- c(
  "050_context" = paste0("processed_data/050_cox_context_hr_", DEFAULT_SEED, ".csv"),
  "051_context_style" = paste0("processed_data/051_cox_context_style_hr_", DEFAULT_SEED, ".csv")
)
phtest_csvs <- c(
  "050_context" = paste0("processed_data/050_cox_context_phtest_", DEFAULT_SEED, ".csv"),
  "051_context_style" = paste0("processed_data/051_cox_context_style_phtest_", DEFAULT_SEED, ".csv")
)
elastic_net_hr_csv <- paste0("processed_data/052_cox_context_style_tfidf_hr_", DEFAULT_SEED, ".csv")
stability_csv <- paste0("processed_data/052_cox_context_style_tfidf_stability_", DEFAULT_SEED, ".csv")

comparison_output_csv <- paste0("processed_data/090_model_comparison_", DEFAULT_SEED, ".csv")
hr_output_csv <- paste0("processed_data/090_hazard_ratios_combined_", DEFAULT_SEED, ".csv")
phtest_output_csv <- paste0("processed_data/090_ph_diagnostics_combined_", DEFAULT_SEED, ".csv")

read_tagged <- function(paths) {
  missing <- paths[!file.exists(paths)]
  if (length(missing) > 0) {
    stop(paste0(
      "Missing model output(s): ", paste(missing, collapse = ", "),
      ". Run the corresponding model script(s) first."
    ))
  }
  tables <- lapply(names(paths), function(model) {
    df <- read.csv(paths[[model]])
    # Older saved 050/051 outputs may still have the retired flag column.
    df$placeholder <- NULL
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

# --- Hazard ratios + CIs, 050 and 051 (both coxph fits) ---

hr_combined <- read_tagged(hr_csvs)
write.csv(hr_combined, hr_output_csv, row.names = FALSE)

cat(sprintf("=== Hazard ratios + 95%% CI, 050/051 (%d rows) ===\n", nrow(hr_combined)))
cat(sprintf("Saved to %s\n\n", hr_output_csv))

# --- 052: penalized coefficients (no CI/p-value - see header) + stability ---

cat("=== 052 (exploratory, elastic-net TF-IDF): penalized coefficients ===\n")
if (file.exists(elastic_net_hr_csv)) {
  en_hr <- read.csv(elastic_net_hr_csv)
  n_nonzero_penalized <- sum(en_hr$penalized & en_hr$coef != 0)
  n_penalized <- sum(en_hr$penalized)
  cat(sprintf(
    "%d of %d tfidf_ terms nonzero at lambda.1se (single-fit result - see stability below for the number that matters)\n",
    n_nonzero_penalized, n_penalized
  ))
  cat("Context/style terms (unpenalized) at lambda.1se:\n")
  print(en_hr[!en_hr$penalized, c("term", "coef", "hazard_ratio")], row.names = FALSE)
} else {
  cat(sprintf("Not found: %s. Run 052_cox_context_style_tfidf.R first.\n", elastic_net_hr_csv))
}
cat("\n")

# --- PH diagnostics, 050/051 (052 is not a coxph fit) ---

phtest_combined <- read_tagged(phtest_csvs)
write.csv(phtest_combined, phtest_output_csv, row.names = FALSE)

violations <- phtest_combined[phtest_combined$term != "GLOBAL" & phtest_combined$p < 0.05, ]
cat("=== Proportional hazards diagnostics (050/051; 052 has no PH test) ===\n")
if (nrow(violations) > 0) {
  cat(sprintf("%d term(s) show evidence against the PH assumption (p < 0.05):\n", nrow(violations)))
  print(violations[, c("model", "term", "chisq", "df", "p")], row.names = FALSE)
} else {
  cat("No term shows evidence against the PH assumption at p < 0.05.\n")
}
cat(sprintf("Saved to %s\n\n", phtest_output_csv))

# --- Lexical stability (052's exploratory TF-IDF block) ---

cat("=== Lexical stability (052, bootstrap selection frequency - not p-values) ===\n")
if (file.exists(stability_csv)) {
  stability <- read.csv(stability_csv)
  stability <- stability[order(-stability$selection_frequency), ]
  cat("Top 10 most stable tfidf_ terms:\n")
  print(head(stability, 10), row.names = FALSE)
} else {
  cat(sprintf("Not found: %s. Run 052_cox_context_style_tfidf.R first.\n", stability_csv))
}
