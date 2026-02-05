"""
Create binary training dataset with linked vs unlinked judgments (with fulltext).

Uses 02_judgements fulltext (linked=1) and 03_judgements fulltext (unlinked=0) to create
a full training dataset with binary target variable including full text for classification.
"""

# step 0: set up libraries and directories

from pathlib import Path
import polars as pl
from src.combine_helpers import create_binary_training_dataset

JUDGEMENT_FULLTEXT_CSV = Path("processed_data", "022_judgement_linked_fulltext.csv")
JUDGEMENT_UNLINKED_FULLTEXT_CSV = Path("processed_data", "032_judgement_unlinked_fulltext.csv")
OUTPUT_FULL_TRAINING_CSV_TEXT = Path("processed_data", "043_combine_all_fulltext.csv")


# step 1: main function

def main():
    print("Creating binary training dataset (with fulltext)...\n")
    
    # Read judgment data with fulltext
    judge_linked_fulltext = pl.read_csv(JUDGEMENT_FULLTEXT_CSV)
    judge_all_fulltext = pl.read_csv(JUDGEMENT_UNLINKED_FULLTEXT_CSV)
    
    # Create binary dataset with fulltext
    full_dataset = create_binary_training_dataset(judge_linked_fulltext, judge_all_fulltext)
    full_dataset.write_csv(OUTPUT_FULL_TRAINING_CSV_TEXT)

    print(f"✓ Created full training dataset with fulltext: {len(full_dataset)} judgments")
    print(f"  - Linked to legislation (02): {(full_dataset['linked_to_legislation'] == 1).sum()}")
    print(f"  - Not linked (03): {(full_dataset['linked_to_legislation'] == 0).sum()}")
    print(f"✓ Saved to {OUTPUT_FULL_TRAINING_CSV_TEXT}\n")


if __name__ == "__main__":
    main()
