from __future__ import annotations

import numpy as np
import statsmodels.api as sm


def standardize_features(features: np.ndarray) -> np.ndarray:
    """Return z-scored features (per column).

    Each column is transformed to:
        (value - column_mean) / column_std

    Columns with zero variance keep std=1 to avoid division by zero.
    """
    features = np.asarray(features, dtype=float)
    column_means = features.mean(axis=0)
    column_stds = features.std(axis=0)
    column_stds[column_stds == 0] = 1.0
    return (features - column_means) / column_stds


def fit_statsmodels_logistic(
    features: np.ndarray,
    labels: np.ndarray,
    *,
    alpha: float = 1e-4,
    maxiter: int = 1000,
):
    """Fit a regularized logistic model with statsmodels.

    Returns the fitted model object. Use `predict_statsmodels_probabilities`
    for probabilities and `predict_binary_labels` for 0/1 predictions.
    """
    feature_matrix = np.asarray(features, dtype=float)
    label_vector = np.asarray(labels, dtype=float)
    feature_matrix_with_intercept = sm.add_constant(feature_matrix, has_constant="add")

    model = sm.GLM(label_vector, feature_matrix_with_intercept, family=sm.families.Binomial())
    fitted_model = model.fit_regularized(alpha=alpha, L1_wt=0.0, maxiter=maxiter)
    return fitted_model


def predict_statsmodels_probabilities(fitted_model, features: np.ndarray) -> np.ndarray:
    """Predict positive-class probabilities for feature rows."""
    feature_matrix = np.asarray(features, dtype=float)
    feature_matrix_with_intercept = sm.add_constant(feature_matrix, has_constant="add")
    return np.asarray(fitted_model.predict(feature_matrix_with_intercept), dtype=float)


def predict_binary_labels(probabilities: np.ndarray, threshold: float = 0.5) -> np.ndarray:
    """Convert probabilities to 0/1 labels using a threshold."""
    probabilities = np.asarray(probabilities, dtype=float)
    return (probabilities >= threshold).astype(int)


def fit_logistic_model(
    features: np.ndarray,
    labels: np.ndarray,
    *,
    alpha: float = 1e-4,
    maxiter: int = 1000,
):
    """Compatibility alias for `fit_statsmodels_logistic`."""
    return fit_statsmodels_logistic(features, labels, alpha=alpha, maxiter=maxiter)


def predict_probabilities(fitted_model, features: np.ndarray) -> np.ndarray:
    """Compatibility alias for `predict_statsmodels_probabilities`."""
    return predict_statsmodels_probabilities(fitted_model, features)


def predict_labels(probabilities: np.ndarray, threshold: float = 0.5) -> np.ndarray:
    """Compatibility alias for `predict_binary_labels`."""
    return predict_binary_labels(probabilities, threshold=threshold)


def fit_logit(
    features: np.ndarray,
    labels: np.ndarray,
    *,
    alpha: float = 1e-4,
    maxiter: int = 1000,
):
    """Backward-compatible wrapper: returns (fitted_model, probabilities)."""
    fitted_model = fit_statsmodels_logistic(features, labels, alpha=alpha, maxiter=maxiter)
    probabilities = predict_statsmodels_probabilities(fitted_model, features)
    return fitted_model, probabilities


def probs_to_labels(probabilities: np.ndarray, threshold: float = 0.5) -> np.ndarray:
    """Backward-compatible wrapper around `predict_labels`."""
    return predict_binary_labels(probabilities, threshold=threshold)


def zscore_columns(features: np.ndarray) -> np.ndarray:
    """Backward-compatible wrapper around `standardize_features`."""
    return standardize_features(features)
