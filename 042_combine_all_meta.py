"""
Create binary training dataset with linked vs unlinked judgments (metadata only).

Uses 02_judgements (linked=1) and 03_judgements (unlinked=0) to create
a full training dataset with binary target variable for classification.
"""

# step 0: set up libraries and directories

from pathlib import Path
import polars as pl
from src.combine_helpers import create_binary_training_dataset

JUDGEMENT_METADATA_CSV = Path("processed_data", "021_judgement_linked_meta.csv")
JUDGEMENT_METADATA_ALL_CSV = Path("processed_data", "031_judgement_unlinked_meta.csv")
OUTPUT_FULL_TRAINING_CSV = Path("processed_data", "042_combine_all_meta.csv")

# step 1: main function

def main():
    print("Creating binary training dataset (metadata only)...\n")
    
    # Read judgment data
    judge_linked = pl.read_csv(JUDGEMENT_METADATA_CSV)
    judge_unlinked = pl.read_csv(JUDGEMENT_METADATA_ALL_CSV)
    
    # Create binary dataset
    full_dataset = create_binary_training_dataset(judge_linked, judge_unlinked)
    full_dataset.write_csv(OUTPUT_FULL_TRAINING_CSV)

    print(f"✓ Created full training dataset: {len(full_dataset)} judgments")
    print(f"  - Linked to legislation (02): {(full_dataset['linked_to_legislation'] == 1).sum()}")
    print(f"  - Not linked (03): {(full_dataset['linked_to_legislation'] == 0).sum()}")
    print(f"✓ Saved to {OUTPUT_FULL_TRAINING_CSV}\n")


if __name__ == "__main__":
    main()
