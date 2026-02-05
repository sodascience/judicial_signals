"""
Link legislation to judgements and create combined dataset (metadata only).

Matches ECLI references in legislation to judgement metadata,
creates: combined_dataset.csv with only linked pairs (legislation -> judgment links)
"""

# step 0: set up libraries and directories

from pathlib import Path
import polars as pl
from src.combine_helpers import create_legislation_judgement_pairs

LEGISLATION_CSV = Path("processed_data", "013_legislation_dataframe.csv")
JUDGEMENT_METADATA_CSV = Path("processed_data", "021_judgement_linked_meta.csv")
OUTPUT_CSV = Path("processed_data", "040_combine_linked_meta.csv")

# step 1: main function

def main():
    print("Linking legislation to judgements (metadata only)...\n")
    
    # Read legislation data
    leg_df = pl.read_csv(LEGISLATION_CSV)
    
    # Link with metadata only (from 021)
    judge_metadata_df = pl.read_csv(JUDGEMENT_METADATA_CSV)
    pairs_metadata = create_legislation_judgement_pairs(leg_df, judge_metadata_df)
    pairs_metadata.write_csv(OUTPUT_CSV)
    print(f"✓ Created combined dataset with {len(pairs_metadata)} pairs")
    print(f"✓ Saved to {OUTPUT_CSV} (metadata only)\n")


if __name__ == "__main__":
    main()
