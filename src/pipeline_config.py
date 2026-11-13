# Shared by Python and R
# Full population check (repository.overheid.nl / data.rechtspraak.nl, live
# query, 2026-09-28): the target courts x 2013-2025 window contains ~596,000
# judgements in total, versus a few hundred citation events. Full-text
# processing of the entire population is not feasible, so the design samples
# a random subcohort and adds all citation events not already in it (case-
# cohort design, Barlow weighting). See docs/survival_migration.md, Phase 2.
#
# SUBCOHORT_SIZE was chosen as the midpoint of a user-selected "medium"
# band (3,000-5,000); adjust here if that tradeoff needs revisiting.
# DEFAULT_SEED must be a non-negative integer no greater than 2147483647.

DEFAULT_SEED = 42
SUBCOHORT_SIZE = 4000
STUDY_END_DATE = "2025-12-31"
