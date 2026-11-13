# *** LEGACY SCRIPT - superseded by the survival/Cox pipeline (elastic-net
# *** TF-IDF now via 052_cox_context_style_tfidf.R, which treats lexical results as
# *** exploratory with bootstrap stability instead of this script's
# *** LASSO-select-then-refit pattern - see that script's header for why).
# *** Part of the original balanced-classification design, kept for
# *** reference/comparison only - not part of the active pipeline.
# *** See docs/survival_migration.md for the full migration history.
#
# This script performs LASSO logistic analysis with glmnet.
# Input:
#   processed_data/071_tfidf_vectorize_<seed>.csv
# Output:
#   processed_data/072_tfidf_lasso_glmnet_<seed>.csv

# step 0 import libraries and set-up directories

library(glmnet)
library(readr)

seed <- 42
input_csv <- paste0("processed_data/071_tfidf_vectorize_", seed, ".csv")
output_csv <- paste0("processed_data/072_tfidf_lasso_glmnet_", seed, ".csv")

set.seed(seed)

# 1) Read data
df <- read_csv(input_csv, show_col_types = FALSE )

# 2) Build features and label
tfidf_cols <- grep("^tfidf_", names(df), value = TRUE)
if (length(tfidf_cols) == 0) stop("No tfidf_ columns found.")
if (!("legislative_citation" %in% names(df))) stop("Column legislative_citation not found.")

x <- as.matrix(df[, tfidf_cols])
y <- as.integer(df$legislative_citation)

# 3) Fit LASSO logistic with CV
cvfit <- cv.glmnet(
  x = x,
  y = y,
  family = "binomial",
  alpha = 1,
  nfolds = 10
)

# 4) Predict and save
prob <- as.numeric(predict(cvfit, newx = x, s = "lambda.1se", type = "response"))
pred <- ifelse(prob >= 0.5, 1L, 0L)

df$prob_linked <- prob
df$prediction <- pred

write_csv(df, output_csv)
cat("Saved:", output_csv, "\n")

# 5) Show how many features LASSO kept
coef_1se <- coef(cvfit, s = "lambda.1se")
coef_vec <- as.vector(coef_1se)
coef_names <- rownames(coef_1se)

# non-zero coefficients excluding intercept
keep_idx <- which(coef_vec != 0 & coef_names != "(Intercept)")
cat("Features kept by LASSO (lambda.1se):", length(keep_idx), "\n")

# 5 Run the script by using: Rscript 072_tfidf_lasso_glmnet_legacy.R
