"""
Train and evaluate ML models for predicting legislation amendment.
Model 1: Metadata only
Model 2: Metadata + Doc2Vec similarity
"""

from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
import polars as pl
import pandas as pd
import numpy as np
from typing import Dict, Tuple


def prepare_metadata_features(df: pl.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
    """
    Prepare metadata features for Model 1.
    Features: year, court, legislative_area, procedure_type, judgement metadata 
    (creator, issued_date, procedure, spatial, subject) - all one-hot encoded
    Target: amended (yes/no)
    """
    # Convert to pandas for one-hot encoding, then back to numpy
    df_pd = df.to_pandas()
    
    # One-hot encode categorical columns from both legislation and judgements
    categorical_cols = [
        'judgement_creator',      # From judgements metadata
        'judgement_procedure',    # From judgements metadata
        'judgement_spatial',      # From judgements metadata
        'judgement_subject',      # From judgements metadata
    ]
    
    # Only encode columns that exist in the dataframe
    cols_to_encode = [col for col in categorical_cols if col in df_pd.columns]
    
    if cols_to_encode:
        df_encoded = pd.get_dummies(df_pd, columns=cols_to_encode, drop_first=True)
    else:
        df_encoded = df_pd
    
    # Select feature columns (exclude non-numeric and text columns)
    feature_cols = [col for col in df_encoded.columns 
                   if col not in ['amended', 'legislation_id', 'ecli', 'judgement_text', 'legislation_fulltext',
                                  'judgement_ecli', 'judgement_issued_date', 'judgement_references']]
    
    # Handle missing values
    X = df_encoded[feature_cols].fillna(0)
    y = df_pd['amended'].astype(int).values
    
    return X.values, y


def prepare_combined_features(df: pl.DataFrame, doc2vec_similarities: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """
    Prepare combined features for Model 2.
    Features: metadata + doc2vec_similarity
    Target: amended (yes/no)
    """
    X_metadata, y = prepare_metadata_features(df)
    
    # Add doc2vec similarity as feature
    X_combined = np.column_stack([X_metadata, doc2vec_similarities])
    
    return X_combined, y


def train_model_1(X: np.ndarray, y: np.ndarray) -> Tuple[RandomForestClassifier, Dict]:
    """
    Train Model 1: Metadata only using Random Forest.
    Returns trained model and evaluation metrics.
    """
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    model = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)
    
    # Evaluate
    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test)
    
    # Handle case where only one class is present in test set
    if y_pred_proba.shape[1] == 1:
        y_pred_proba = y_pred_proba[:, 0]
    else:
        y_pred_proba = y_pred_proba[:, 1]
    
    metrics = {
        'accuracy': accuracy_score(y_test, y_pred),
        'precision': precision_score(y_test, y_pred, zero_division=0),
        'recall': recall_score(y_test, y_pred, zero_division=0),
        'f1': f1_score(y_test, y_pred, zero_division=0),
        'roc_auc': roc_auc_score(y_test, y_pred_proba) if len(np.unique(y_test)) > 1 else 0.0,
    }
    
    return model, metrics, (X_test, y_test, y_pred, y_pred_proba)


def train_model_2(X: np.ndarray, y: np.ndarray) -> Tuple[RandomForestClassifier, Dict]:
    """
    Train Model 2: Metadata + Doc2Vec similarity using Random Forest.
    Returns trained model and evaluation metrics.
    """
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    model = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)
    
    # Evaluate
    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test)
    
    # Handle case where only one class is present in test set
    if y_pred_proba.shape[1] == 1:
        y_pred_proba = y_pred_proba[:, 0]
    else:
        y_pred_proba = y_pred_proba[:, 1]
    
    metrics = {
        'accuracy': accuracy_score(y_test, y_pred),
        'precision': precision_score(y_test, y_pred, zero_division=0),
        'recall': recall_score(y_test, y_pred, zero_division=0),
        'f1': f1_score(y_test, y_pred, zero_division=0),
        'roc_auc': roc_auc_score(y_test, y_pred_proba) if len(np.unique(y_test)) > 1 else 0.0,
    }
    
    return model, metrics, (X_test, y_test, y_pred, y_pred_proba)

