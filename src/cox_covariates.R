# Shared court_type / subject preparation for the Cox models (050-053).
#
# R's factor() defaults to the alphabetically first level as the reference,
# which on this cohort is a 1-row court type (Europees Hof...), and several
# subject levels have 0 events. Both break the fit: coefficients relative to
# a 1-row baseline are meaningless, and a level with 0 events has an infinite
# coefficient (complete separation), which also makes cox.zph() crash.
#
# prepare_context_factors():
#   1. subject levels with < min_events events are first collapsed to their
#      top-level area (text before ";", e.g. "Civiel recht; Goederenrecht" ->
#      "Civiel recht");
#   2. any court_type/subject level still below min_events is pooled into
#      "Other" - or, if the pooled group would have 0 events (which would
#      itself be infinite), into the reference level;
#      missing values are labelled "Unknown" first;
#   3. the reference level is set to the largest remaining level (court_type
#      defaults to reference_court if it survives pooling);
#   4. stops if any level still has 0 events.
# Event counts are unweighted, and computed on the rows passed in, so call
# this after the model's own row exclusions.

prepare_context_factors <- function(df, min_events = 10,
                                    reference_court = "Rechtbank",
                                    other_label = "Other") {
  events_by <- function(x) tapply(df$event, x, sum)
  for (col in c("court_type", "subject")) {
    df[[col]] <- ifelse(is.na(df[[col]]) | df[[col]] == "", "Unknown", df[[col]])
  }

  low <- events_by(df$subject) < min_events
  collapse <- names(low)[low]
  df$subject <- ifelse(df$subject %in% collapse, sub(";.*$", "", df$subject), df$subject)

  for (col in c("court_type", "subject")) {
    ev <- events_by(df[[col]])
    n <- table(df[[col]])
    rare <- names(ev)[ev < min_events]
    keep <- setdiff(names(ev), rare)
    if (length(keep) == 0) stop(sprintf("No %s level has >= %d events.", col, min_events))
    ref <- if (col == "court_type" && reference_court %in% keep) {
      reference_court
    } else {
      names(which.max(n[keep]))
    }
    if (length(rare) > 0) {
      pooled_events <- sum(ev[rare])
      target <- if (pooled_events > 0) other_label else ref
      df[[col]] <- ifelse(df[[col]] %in% rare, target, df[[col]])
      cat(sprintf("%s: pooled %d level(s) with < %d events into '%s': %s\n",
                  col, length(rare), min_events, target, paste(rare, collapse = " | ")))
    }
    df[[col]] <- relevel(factor(df[[col]]), ref = ref)
    cat(sprintf("%s: reference level '%s'\n", col, ref))
    final <- events_by(df[[col]])
    if (any(final == 0)) {
      stop(sprintf("%s level(s) with 0 events remain: %s",
                   col, paste(names(final)[final == 0], collapse = ", ")))
    }
  }
  df
}
