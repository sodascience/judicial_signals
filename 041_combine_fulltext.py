"""
Create full text dataset with: 
Y = legislation downloaded by 010 
x(=0) if court judgements directly referenced by Y (the linked judgements created by 020)
X(=1) if court judgements are not directly referenced by Y (the not linked judgements created by 030-32).

Output:
    processed_data/041_combine_fulltext_{default_seed}.csv
"""

# step 0: set up libraries and directories

from pathlib import Path
import polars as pl
from src.combine_helpers import create_binary_training_dataset

DEFAULT_SEED = 42

JUDGEMENT_FULLTEXT_CSV = Path("processed_data", "022_judgement_linked_fulltext.csv")
JUDGEMENT_NOTLINKED_FULLTEXT_CSV = Path("processed_data", f"034_judgement_notlinked_fulltext_{DEFAULT_SEED}.csv")
OUTPUT_FULL_TRAINING_CSV_TEXT = Path("processed_data", f"041_combine_fulltext_{DEFAULT_SEED}.csv")


# step 1: main function

def main():
    print("Creating binary training dataset (with fulltext)...\n")
    
    # Read judgment data with fulltext
    judge_linked_fulltext = pl.read_csv(JUDGEMENT_FULLTEXT_CSV)
    judge_all_fulltext = pl.read_csv(JUDGEMENT_NOTLINKED_FULLTEXT_CSV)
    
    # Create binary dataset with fulltext
    full_dataset = create_binary_training_dataset(judge_linked_fulltext, judge_all_fulltext)
    full_dataset.write_csv(OUTPUT_FULL_TRAINING_CSV_TEXT)

    print(f"✓ Created full training dataset with fulltext: {len(full_dataset)} judgments")
    print(f"  - Linked to legislation (02): {(full_dataset['linked_to_legislation'] == 1).sum()}")
    print(f"  - Not linked (03): {(full_dataset['linked_to_legislation'] == 0).sum()}")
    print(f"✓ Saved to {OUTPUT_FULL_TRAINING_CSV_TEXT}\n")


if __name__ == "__main__":
    main()
