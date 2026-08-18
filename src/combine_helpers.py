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


def create_binary_training_dataset(cited_df: pl.DataFrame,
                                   all_df: pl.DataFrame) -> pl.DataFrame:
    """
    Create binary classification dataset from cited and not-cited judgments.

    Args:
        cited_df: Judgments cited by legislation (e.g., from 02_judgements)
        all_df: All judgments (e.g., from 03_judgements)

    Returns:
        DataFrame with all columns from input plus new 'legislative_citation' column
        where 1 = cited (uptake), 0 = not cited
    """

    # Mark cited judgements as 1 (legislative uptake)
    cited_with_target = cited_df.with_columns(pl.lit(1).alias('legislative_citation'))

    # Get ECLIs from both sources
    eclis_cited = set(cited_df['ecli'].to_list())
    eclis_all = set(all_df['ecli'].to_list())

    # Not-cited = in all but not in cited
    not_cited_eclis = eclis_all - eclis_cited
    not_cited_df = all_df.filter(pl.col('ecli').is_in(list(not_cited_eclis)))
    not_cited_with_target = not_cited_df.with_columns(pl.lit(0).alias('legislative_citation'))

    # Combine cited + not_cited
    full_dataset = pl.concat([cited_with_target, not_cited_with_target])

    return full_dataset

