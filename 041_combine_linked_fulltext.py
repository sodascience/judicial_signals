"""
Link legislation to judgements and create combined dataset (with fulltext).

Matches ECLI references in legislation to judgement fulltext,
creates: combined_dataset_with_fulltext.csv with linked pairs including full text
"""

# step 0: set up libraries and directories

from pathlib import Path
import polars as pl
from src.combine_helpers import create_legislation_judgement_pairs

LEGISLATION_CSV = Path("processed_data", "013_legislation_dataframe.csv")
JUDGEMENT_FULLTEXT_CSV = Path("processed_data", "022_judgement_linked_fulltext.csv")
OUTPUT_CSV_WITH_TEXT = Path("processed_data", "041_combine_linked_fulltext.csv")


# step 1: main function

def main():
    print("Linking legislation to judgements (with fulltext)...\n")
    
    # Read legislation data
    leg_df = pl.read_csv(LEGISLATION_CSV)
    
    # Link with fulltext (from 021 + 022)
    judge_fulltext_df = pl.read_csv(JUDGEMENT_FULLTEXT_CSV)
    pairs_fulltext = create_legislation_judgement_pairs(leg_df, judge_fulltext_df, include_fulltext=True)
    pairs_fulltext.write_csv(OUTPUT_CSV_WITH_TEXT)
    print(f"✓ Created combined dataset with fulltext: {len(pairs_fulltext)} pairs")
    print(f"✓ Saved to {OUTPUT_CSV_WITH_TEXT}\n")


if __name__ == "__main__":
    main()
