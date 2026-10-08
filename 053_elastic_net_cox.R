# Model 4 of the cumulative structure: exploratory penalized lexical/TF-IDF.
#
# Elastic-net Cox on context + style (+ theory, see use_theory below) plus
# TF-IDF, penalizing ONLY the lexical block - per the brief: penalize the
# lexical block, leave the rest free. Done in two stages:
#   1. coxph (weighted, Efron ties - same as 051/052) on the context/style
#      (/theory) block -> each row's linear predictor.
#   2. glmnet (family="cox", elastic net) on the tfidf_* columns ONLY, with
#      that linear predictor as a fixed `offset`.
# Why not one glmnet fit with penalty.factor = 0 on the context block:
# glmnet's Cox family does not fit unpenalized columns correctly on this
# cohort (tested: court_typeGerechtshof came out -11.5 vs +0.5 in coxph, at
# every lambda, with or without the case-cohort weights), and the "tiny
# penalty" workaround is multiplied by lambda, so at lambda.1se it shrinks
# the context block to nothing. The two-stage fit reproduces coxph's
# context/style coefficients exactly. Trade-off: the context block is not
# re-estimated after the TF-IDF terms enter, so a word correlated with a
# court type gets less credit (conservative for an exploratory lexical
# model), and the offset comes from a full-data fit, which slightly flatters
# cross-validation. See docs/survival_migration.md.
#
# *** use_theory is FALSE: the theory_* columns (044) are PLACEHOLDER DATA
# (random flags, see 052's header), so this model ignores 044 entirely - it
# is neither read nor required. Set use_theory <- TRUE only once 044 is
# replaced by validated annotations. ***
#
# Design choices, each made deliberately rather than left at a default:
#
# - alpha = 0.5 (elastic net, not pure LASSO/alpha=1 or pure ridge/alpha=0):
#   TF-IDF features are highly correlated (co-occurring words) - elastic
#   net's ridge component handles correlated predictors better than LASSO
#   alone, while its LASSO component still gives sparsity for
#   interpretability. This is the brief's explicit reasoning for
#   preferring elastic net; alpha itself is a judgement call, not tuned
#   here - revisit if warranted once run on real data.
# - cox.ties = "efron": glmnet's current default is "breslow", but
#   survival::coxph (models 1-3, 050/051/052) defaults to Efron. Pinned
#   explicitly for methodological consistency across all four models,
#   not just to silence glmnet's own deprecation warning about this
#   changing in a future version.
# - lambda.1se, not lambda.min, for the reported coefficients: this is an
#   exploratory model per the brief, not a confirmatory one - the more
#   conservative, sparser lambda.1se fits that framing better. On this
#   cohort lambda.1se selects NO tfidf_ term, so the bootstrap stability
#   step uses stability_lambda (below, default "lambda.min") instead: at
#   lambda.1se every selection frequency would be 0 and tell you nothing.
# - court_type (coarse court tier), not the specific court (`creator`) -
#   see 050's header for why. Same choice as models 1-3, for consistency.
# - Coefficients/HRs at lambda.1se are reported directly - NOT selected
#   via LASSO and then refit with ordinary regression to get p-values on
#   the same data (that pattern, 072/073, is exactly what the brief says
#   not to do). Penalized coefficients are the result; no p-values are
#   computed or reported for the tfidf_ block.
#
# Stability (bootstrap resampling), replacing conventional p-values for
# the exploratory lexical block per the brief:
# - B replicates (N_BOOTSTRAP below), each a STRATIFIED bootstrap resample
#   (cases and subcohort resampled separately, preserving the case-cohort
#   design's structure rather than risking a resample with a degenerate
#   case:subcohort ratio - cases are already a small fraction of rows).
# - Each replicate redoes stage 1 (coxph) on the resample, then refits the
#   stage-2 glmnet at the SAME lambda (stability_lambda) chosen from the
#   full-data cv.glmnet fit (not re-run per replicate) - re-tuning lambda
#   via nested cross-validation inside a bootstrap loop is standard for
#   some stability-selection variants but is a substantial simplification
#   made here for tractability; this reports selection-frequency stability
#   at a fixed sparsity level, not full Meinshausen-Buhlmann stability
#   selection across a lambda path.
# - selection_frequency = fraction of replicates where a tfidf_ term's
#   coefficient was nonzero. This is the number to look at for the
#   lexical block, not the single-fit coefficient's apparent size.
#
# Input:
#   processed_data/042_survival_cohort_42.csv
#   processed_data/043_stylistic_features_survival_42.csv
#   processed_data/044_theory_constructs_placeholder_42.csv   (only if use_theory <- TRUE)
#   processed_data/046_tfidf_vectorize_survival_42.csv
#
# Output:
#   processed_data/053_elastic_net_cox_hr_42.csv          (coefficients/HR at lambda.1se; 'penalized' and 'placeholder' flag columns)
#   processed_data/053_elastic_net_cox_stability_42.csv    (tfidf_ selection frequency across bootstrap replicates)

library(survival)
source("src/cox_covariates.R")
library(glmnet)

seed <- 42
model_name <- "053_elastic_net"
set.seed(seed)

use_theory <- FALSE  # keep FALSE while 044 is placeholder data
stability_lambda <- "lambda.min"  # "lambda.min" or "lambda.1se" - lambda used by the bootstrap stability step

alpha <- 0.5
n_bootstrap <- 100  # adjustable; each replicate is one fixed-lambda glmnet fit, not a full CV re-tune

cohort_csv <- paste0("processed_data/042_survival_cohort_", seed, ".csv")
style_csv <- paste0("processed_data/043_stylistic_features_survival_", seed, ".csv")
theory_csv <- paste0("processed_data/044_theory_constructs_placeholder_", seed, ".csv")
tfidf_csv <- paste0("processed_data/046_tfidf_vectorize_survival_", seed, ".csv")
hr_output_csv <- paste0("processed_data/053_elastic_net_cox_hr_", seed, ".csv")
stability_output_csv <- paste0("processed_data/053_elastic_net_cox_stability_", seed, ".csv")
summary_output_csv <- paste0("processed_data/053_elastic_net_cox_summary_", seed, ".csv")

required <- c(cohort_csv, style_csv, tfidf_csv, if (use_theory) theory_csv)
for (path in required) {
  if (!file.exists(path)) {
    stop(paste0(path, " not found. Run 042/043/046", if (use_theory) "/044", " first."))
  }
}

cohort <- read.csv(cohort_csv)
style <- read.csv(style_csv)
tfidf <- read.csv(tfidf_csv)

df <- merge(cohort, style, by = "ecli")
if (use_theory) df <- merge(df, read.csv(theory_csv), by = "ecli")
df <- merge(df, tfidf, by = "ecli")
if (nrow(df) != nrow(cohort)) {
  stop(sprintf(
    "Join dropped rows: %d cohort rows, %d after merging the feature files. Every cohort ECLI should have exactly one row from each of 043, 046 (and 044 if use_theory).",
    nrow(cohort), nrow(df)
  ))
}

# polars writes booleans as lowercase true/false strings, which read.csv
# does not parse as logical - see 051's header note.
df$has_usable_text <- df$has_usable_text == "true"
df$is_case <- df$is_case == "true"

n_total <- nrow(df)
n_unresolved_event <- sum(is.na(df$event))
n_no_text <- sum(!is.na(df$event) & !df$has_usable_text)
df <- df[!is.na(df$event) & df$has_usable_text, ]
cat(sprintf(
  "Loaded %d rows (%d excluded: unresolved event/time; %d excluded: no extractable text) -> %d used\n",
  n_total, n_unresolved_event, n_no_text, nrow(df)
))

# glmnet's Cox family rejects non-positive times outright (coxph tolerates
# them), e.g. judgements decided on the study end date -> time_days == 0.
n_nonpositive <- sum(df$time_days <= 0)
if (n_nonpositive > 0) {
  cat(sprintf("Excluding %d row(s) with time_days <= 0 (glmnet requires positive times)\n", n_nonpositive))
  df <- df[df$time_days > 0, ]
}

df <- prepare_context_factors(df)

theory_cols <- if (use_theory) grep("^theory_", names(df), value = TRUE) else character(0)
tfidf_cols <- grep("^tfidf_", names(df), value = TRUE)
cat(sprintf(
  "%d theory columns (use_theory = %s; PLACEHOLDER if on, see script header), %d tfidf columns\n",
  length(theory_cols), use_theory, length(tfidf_cols)
))

low_dim_formula <- as.formula(paste(
  "~", paste(c("court_type", "subject", "length", "avg_word_length", theory_cols), collapse = " + ")
))
X_low_dim <- model.matrix(low_dim_formula, data = df)[, -1, drop = FALSE]
X_tfidf <- as.matrix(df[, tfidf_cols])

y <- Surv(df$time_days, df$event)
w <- df$weight

# Stage 1 helper: weighted coxph on the unpenalized block. A dummy column
# that is all zero in a bootstrap resample gets NA from coxph; treat as 0.
fit_stage1 <- function(X, y, w) {
  fit <- suppressWarnings(coxph(y ~ X, weights = w, ties = "efron"))
  b <- coef(fit)
  names(b) <- colnames(X)
  b[is.na(b)] <- 0
  b
}

cat("\nStage 1: coxph on the unpenalized block (context + style", if (use_theory) "+ theory", ")\n", sep = "")
b_stage1 <- fit_stage1(X_low_dim, y, w)
offset_full <- as.numeric(X_low_dim %*% b_stage1)

cat("Stage 2: cv.glmnet (elastic net on tfidf_ only, stage-1 linear predictor as offset)...\n")
cvfit <- cv.glmnet(
  X_tfidf, y,
  family = "cox",
  alpha = alpha,
  weights = w,
  offset = offset_full,
  nfolds = 10,
  cox.ties = "efron"
)
lambda_reported <- cvfit$lambda.1se
lambda_chosen <- cvfit[[stability_lambda]]
cat(sprintf(
  "lambda.1se = %.6f (reported), lambda.min = %.6f; stability step uses %s = %.6f\n",
  cvfit$lambda.1se, cvfit$lambda.min, stability_lambda, lambda_chosen
))

tfidf_coefs <- as.numeric(coef(cvfit, s = "lambda.1se"))
names(tfidf_coefs) <- tfidf_cols
hr_table <- data.frame(
  term = c(names(b_stage1), tfidf_cols),
  coef = c(as.numeric(b_stage1), tfidf_coefs),
  row.names = NULL
)
hr_table$hazard_ratio <- exp(hr_table$coef)
hr_table$penalized <- hr_table$term %in% tfidf_cols
hr_table$placeholder <- hr_table$term %in% theory_cols
write.csv(hr_table, hr_output_csv, row.names = FALSE)
cat(sprintf("Saved coefficient/HR table to %s\n", hr_output_csv))

# glmnet objects have no $concordance like coxph does. Computed manually via
# survival::concordance() on the linear predictor - reverse=TRUE is REQUIRED
# here: concordance()'s formula interface uses the opposite sign convention
# from coxph's own internal concordance (verified directly - without
# reverse=TRUE this returned 0.31 on test data where the trusted coxph
# concordance on the identical linear predictor was 0.69 = 1 - 0.31; the
# omission would have silently reported a model as worse than random when
# it was not). See docs/survival_migration.md.
lp <- offset_full + as.numeric(predict(cvfit, newx = X_tfidf, s = "lambda.1se", type = "link", newoffset = rep(0, nrow(X_tfidf))))
conc <- survival::concordance(y ~ lp, weights = w, reverse = TRUE)
cat(sprintf("Concordance: %.4f (se = %.4f)\n", conc$concordance, sqrt(conc$var)))

model_summary <- data.frame(
  model = model_name,
  n_total = n_total,
  n_used = nrow(df),
  n_events = sum(df$event),
  concordance = conc$concordance,
  concordance_se = sqrt(conc$var)
)
write.csv(model_summary, summary_output_csv, row.names = FALSE)
cat(sprintf("Saved model summary to %s\n", summary_output_csv))
cat(sprintf(
  "  %d of %d tfidf_ terms nonzero at lambda.1se (single-fit result, not the stability estimate below, which uses %s)\n",
  sum(hr_table$penalized & hr_table$coef != 0), length(tfidf_cols), stability_lambda
))

cat(sprintf("\nRunning %d stratified bootstrap replicates for lexical stability...\n", n_bootstrap))
case_rows <- which(df$is_case)
subcohort_rows <- which(!df$is_case)
n_cases <- length(case_rows)
n_subcohort <- length(subcohort_rows)

lambda_path <- exp(seq(log(max(cvfit$lambda)), log(lambda_chosen), length.out = 30))
selection_counts <- setNames(rep(0, length(tfidf_cols)), tfidf_cols)
coef_sums <- setNames(rep(0, length(tfidf_cols)), tfidf_cols)
positive_counts <- setNames(rep(0, length(tfidf_cols)), tfidf_cols)
n_failed <- 0

for (b in seq_len(n_bootstrap)) {
  boot_idx <- c(
    sample(case_rows, n_cases, replace = TRUE),
    sample(subcohort_rows, n_subcohort, replace = TRUE)
  )
  X_low_b <- X_low_dim[boot_idx, , drop = FALSE]
  X_tfidf_b <- X_tfidf[boot_idx, , drop = FALSE]
  y_b <- Surv(df$time_days[boot_idx], df$event[boot_idx])
  w_b <- df$weight[boot_idx]

  # A single-lambda glmnet fit from a cold start often fails to converge at a
  # small lambda and then silently returns an EMPTY model, which would count
  # as "selected nothing". Fit a warm-started path ending at lambda_chosen
  # instead, and treat any convergence warning as a failed replicate.
  converged <- TRUE
  fit_b <- withCallingHandlers(
    tryCatch({
      offset_b <- as.numeric(X_low_b %*% fit_stage1(X_low_b, y_b, w_b))
      glmnet(
        X_tfidf_b, y_b,
        family = "cox",
        alpha = alpha,
        weights = w_b,
        offset = offset_b,
        lambda = lambda_path,
        cox.ties = "efron"
      )
    }, error = function(e) NULL),
    warning = function(w) { converged <<- FALSE; invokeRestart("muffleWarning") }
  )
  if (!converged || (!is.null(fit_b) && length(fit_b$lambda) < length(lambda_path))) fit_b <- NULL
  if (is.null(fit_b)) {
    n_failed <- n_failed + 1
    next
  }

  coefs_b <- as.matrix(coef(fit_b, s = lambda_chosen))
  coef_b <- coefs_b[tfidf_cols, 1]
  selection_counts <- selection_counts + (coef_b != 0)
  coef_sums <- coef_sums + coef_b
  positive_counts <- positive_counts + (coef_b > 0)
}
if (n_failed > 0) {
  cat(sprintf("  %d of %d bootstrap replicates failed to converge and were skipped (not counted as 'selected nothing')\n", n_failed, n_bootstrap))
}

# Direction/size columns. TF-IDF values lie in [0, 1], so coefficients are per
# full unit of TF-IDF weight and are only comparable across words, not to the
# context terms' hazard ratios. mean_coef averages over ALL converged
# replicates (0 where not selected); the *_when_selected columns condition on
# selection and are NA for a term that was never selected.
n_ok <- n_bootstrap - n_failed
selected <- as.numeric(selection_counts)
stability_table <- data.frame(
  term = names(selection_counts),
  selection_frequency = selected / n_ok,
  mean_coef = as.numeric(coef_sums) / n_ok,
  mean_coef_when_selected = ifelse(selected > 0, as.numeric(coef_sums) / selected, NA),
  frac_positive_when_selected = ifelse(selected > 0, as.numeric(positive_counts) / selected, NA),
  row.names = NULL
)
stability_table <- stability_table[order(-stability_table$selection_frequency), ]
write.csv(stability_table, stability_output_csv, row.names = FALSE)
cat(sprintf("Saved lexical stability table to %s\n", stability_output_csv))
cat("\nTop 10 most stable tfidf_ terms (selection_frequency; frac_positive_when_selected = share of selecting replicates with a positive coefficient, i.e. raises the hazard):\n")
print(head(stability_table, 10), row.names = FALSE)
