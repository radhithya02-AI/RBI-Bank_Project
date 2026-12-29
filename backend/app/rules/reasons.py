"""Plain words for every outcome and reason code, used in letters and on the website."""

OUTCOME_TEXT = {
    "ELIGIBLE": "Compensation is due",
    "NOT_ELIGIBLE": "Compensation is not due",
    "ZERO_LIABILITY": "The bank returns the full amount",
    "OFFICER_REVIEW": "An officer has to decide",
    "OUT_OF_SCOPE": "These rules do not cover this case",
}

# The public checker only estimates, so its titles promise nothing.
PUBLIC_TITLE = {
    "ELIGIBLE": "You may be owed compensation",
    "NOT_ELIGIBLE": "Compensation is unlikely",
    "ZERO_LIABILITY": "Your bank may have to return the full amount",
    "OFFICER_REVIEW": "Your bank has to decide this case",
    "OUT_OF_SCOPE": "These rules do not cover this case",
}

REASON_TEXT = {
    "all_conditions_met": "All eight conditions for small-value compensation are met.",
    "bank_negligence": "The bank did not meet its own duties, so the customer has no liability.",
    "third_party_reported_in_time": "The fault was with a third party and it was reported to the bank within 5 days.",
    "waived_by_bank": "The bank has used its discretion to waive the customer's liability.",
    "gross_loss_above_limit": "The gross loss is above the Rs 50,000 limit.",
    "no_net_loss": "The full amount has already been recovered.",
    "not_an_individual": "Only individuals and sole proprietors are covered.",
    "not_bona_fide": "The loss was not established as genuine under the bank's process.",
    "late_report_to_bank": "The fraud was not reported to the bank within 5 calendar days.",
    "late_or_missing_ncrp_report": "The fraud was not reported to 1930 or cybercrime.gov.in within 5 calendar days.",
    "already_compensated": "Compensation can be paid only once in a lifetime, and it was paid before.",
    "other_joint_holder_claimed": "Another holder of this joint account has already been compensated.",
    "after_scheme_period": "The fraud happened after the one-year scheme ended.",
    "officer_found_customer_liable": "The officer found that the customer is liable for this loss.",
    "before_1_january_2027": "The rules apply only to transactions on or after 1 January 2027.",
    "bank_type_not_covered": "This type of bank is not covered here. Separate directions may apply.",
    "dates_conflict": "A report is dated before the fraud, so the dates have to be checked.",
    "coercion_not_covered_by_liability_rules": "The payment was made under threat. RBI's definition includes this, but the "
    "liability paragraphs do not say who bears the loss.",
    "category_not_established": "The evidence does not settle who was at fault, and the bank carries the burden of proof.",
    "third_party_reported_late": "A third-party breach reported after 5 days depends on the bank's own policy.",
    "loss_partly_after_report": "Some of the money was lost after the report. The bank bears that part, and an officer "
    "confirms how the rest is treated.",
    "missing_facts": "Some facts are not known yet.",
    "last_scheme_day_unclear": "RBI's text does not say clearly whether 1 January 2028 is still inside the scheme.",
    "recovery_result_negative": "The recovery calculation gave a negative amount.",
    "evidence_missing": "The bank records needed for this case could not be read.",
}

FACT_TEXT = {
    "person": "whether the customer is an individual",
    "bona_fide": "whether the loss is genuine",
    "ncrp_reported": "whether and when the fraud was reported to 1930 or cybercrime.gov.in",
    "prior_compensation": "whether the customer was compensated before",
}
