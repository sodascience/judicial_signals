"""
Helper functions for combining legislation and judgement data.
"""

import polars as pl


def create_legislation_judgement_pairs(legislation_df: pl.DataFrame, 
                                       judgement_df: pl.DataFrame,
                                       include_fulltext: bool = False) -> pl.DataFrame:
    """
    Link legislation to judgements via ECLI citations.
    
    Args:
        legislation_df: Must have columns: 'publication_id', 'ecli', 'wijzig_artikel'
                       If include_fulltext=True, also needs 'fulltext'
        judgement_df: Must have columns: 'ecli', 'creator', 'issued_date', 'procedure', 
                     'subject', 'references'
                     If include_fulltext=True, also needs 'full_text'
        include_fulltext: Whether to include full text in output
    
    Returns:
        DataFrame with one row per legislation-judgement pair found
    """
    pairs = []
    
    for leg_row in legislation_df.iter_rows(named=True):
        if not leg_row['ecli'] or leg_row['ecli'] is None:
            continue
        
        # Split multiple ECLI references
        eclis = str(leg_row['ecli']).split(';')
        
        for ecli in eclis:
            ecli = ecli.strip()
            # Find matching judgement
            judgement_matches = judgement_df.filter(pl.col('ecli') == ecli)
            
            if len(judgement_matches) > 0:
                for judge_row in judgement_matches.iter_rows(named=True):
                    pair = {
                        'legislation_id': leg_row['publication_id'],
                        'legislation_wijzig_artikel': leg_row['wijzig_artikel'],
                        'ecli': ecli,
                        'judgement_creator': judge_row['creator'],
                        'judgement_issued_date': judge_row['issued_date'],
                        'judgement_procedure': judge_row['procedure'],
                        'judgement_subject': judge_row['subject'],
                        'judgement_references': judge_row['references'],
                    }
                    if include_fulltext:
                        pair['legislation_fulltext'] = leg_row['fulltext']
                        pair['judgement_text'] = judge_row['full_text']
                    pairs.append(pair)
    
    return pl.DataFrame(pairs)


def create_binary_training_dataset(linked_df: pl.DataFrame, 
                                   all_df: pl.DataFrame) -> pl.DataFrame:
    """
    Create binary classification dataset from linked and unlinked judgments.
    
    Args:
        linked_df: Judgments linked to legislation (e.g., from 02_judgements)
        all_df: All judgments (e.g., from 03_judgements)
    
    Returns:
        DataFrame with all columns from input plus new 'linked_to_legislation' column
        where 1 = linked to legislation, 0 = not linked
    """
    
    # Mark linked judgements as 1
    linked_with_target = linked_df.with_columns(pl.lit(1).alias('linked_to_legislation'))
    
    # Get ECLIs from both sources
    eclis_linked = set(linked_df['ecli'].to_list())
    eclis_all = set(all_df['ecli'].to_list())
    
    # Notlinked = in all but not in linked
    notlinked_eclis = eclis_all - eclis_linked
    notlinked_df = all_df.filter(pl.col('ecli').is_in(list(notlinked_eclis)))
    notlinked_with_target = notlinked_df.with_columns(pl.lit(0).alias('linked_to_legislation'))
    
    # Combine linked + notlinked
    full_dataset = pl.concat([linked_with_target, notlinked_with_target])
    
    return full_dataset

# These were the old 040, 041 files for only linked csv (both meta and fulldata); i for now do not need them 

# def combine_linked_meta(legislation_csv_path, judgement_meta_csv_path):
#     """Combine legislation with linked judgement metadata."""
#     leg_df = pl.read_csv(legislation_csv_path)
#     judge_meta_df = pl.read_csv(judgement_meta_csv_path)
#     return create_legislation_judgement_pairs(leg_df, judge_meta_df, include_fulltext=False)


# def combine_linked_fulltext(legislation_csv_path, judgement_fulltext_csv_path):
#     """Combine legislation with linked judgement fulltext."""
#     leg_df = pl.read_csv(legislation_csv_path)
#     judge_fulltext_df = pl.read_csv(judgement_fulltext_csv_path)
#     return create_legislation_judgement_pairs(leg_df, judge_fulltext_df, include_fulltext=True)
