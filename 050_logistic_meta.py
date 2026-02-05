"""
Logistic regression: predict if judgement is linked to legislation.
Adds prediction score (0.0-1.0) to 042_combine_all_meta.csv
Saves to 050_logistic_meta_predictions.csv
"""

# step 0: import libraries and data 

from pathlib import Path
import pandas as pd
import polars as pl
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import LabelEncoder

df = pl.read_csv(Path("processed_data", "042_combine_all_meta.csv"))
df_pd = df.to_pandas()

# Step 1: load variables 

y = df_pd["linked_to_legislation"]
X = df_pd[["creator", "subject", "issued_date"]].copy() # or should i do year? needs to be changed earlier already 


# Step 2: changed nominal variables to numerical (but then treated as ordinal), how to fix? 

le_creator = LabelEncoder() 
le_subject = LabelEncoder()

# for year this needs to be extracted from the issued_date

X["creator"] = le_creator.fit_transform(X["creator"].fillna("unknown"))
X["subject"] = le_subject.fit_transform(X["subject"].fillna("unknown"))
X["issued_date"] = pd.to_datetime(X["issued_date"]).dt.year.fillna(0)

# step 3 is to fit logistic regression and add scores
model = LogisticRegression(max_iter=1000, random_state=42)
model.fit(X, y)

df_pd["prediction_score"] = model.predict_proba(X)[:, 1]

pl.from_pandas(df_pd).write_csv(Path("processed_data", "050_logistic_meta_predictions.csv"))
print(f"✓ Saved {len(df_pd)} predictions to 050_logistic_meta_predictions.csv")

model.predict(X)
print(model.predict(X))
