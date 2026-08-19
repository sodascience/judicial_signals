"""
Create dataset with only metadata: 
Y = legislation downloaded by 010 
x(=0) if court judgements directly referenced by Y (the linked judgements created by 020)
X(=1) if court judgements are not directly referenced by Y (the sample not_cited judgements created by 030-032).

Output:
    processed_data/040_combine_meta_<seed>.csv
"""

# step 0: set up libraries and directories

from pathlib import Path
import polars as pl
from src.combine_helpers import create_binary_training_dataset

DEFAULT_SEED = 42

JUDGEMENT_METADATA_CSV = Path("processed_data", "021_judgement_cited_meta.csv")
JUDGEMENT_METADATA_ALL_CSV = Path("processed_data", f"033_judgement_not_cited_meta_{DEFAULT_SEED}.csv")
OUTPUT_FULL_TRAINING_CSV = Path("processed_data", f"040_combine_meta_{DEFAULT_SEED}.csv")

# step 1: main function

def main():
    print("Creating binary training dataset (metadata only)...\n")
    
    # Read judgment data
    judge_cited = pl.read_csv(JUDGEMENT_METADATA_CSV)
    judge_not_cited = pl.read_csv(JUDGEMENT_METADATA_ALL_CSV)

    # Create binary dataset
    full_dataset = create_binary_training_dataset(judge_cited, judge_not_cited)
    full_dataset.write_csv(OUTPUT_FULL_TRAINING_CSV)

    print(f"✓ Created full training dataset: {len(full_dataset)} judgments")
    print(f"  - Cited (legislative citation): {(full_dataset['legislative_citation'] == 1).sum()}")
    print(f"  - Not cited: {(full_dataset['legislative_citation'] == 0).sum()}")
    print(f"✓ Saved to {OUTPUT_FULL_TRAINING_CSV}\n")


if __name__ == "__main__":
    main()
