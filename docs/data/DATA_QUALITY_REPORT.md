# SupportIQ Dataset Quality Report

## Audit scope

This report describes the locally downloaded Bitext CSV and the observed results of the SupportIQ audit pipeline.

Source file:

`Bitext_Sample_Customer_Support_Training_Dataset_27K_responses-v11.csv`

## Dataset-level observations

| Measure | Observed value |
|---|---:|
| Original rows | 26,872 |
| Columns | 5 |
| Unique intents | 27 |
| Unique categories | 11 |
| Unique flag combinations | 394 |
| Missing values across all columns | 0 |

## Intent distribution

| Intent | Rows |
|---|---:|
| cancel_order | 998 |
| change_order | 997 |
| change_shipping_address | 973 |
| check_cancellation_fee | 950 |
| check_invoice | 1,000 |
| check_payment_methods | 999 |
| check_refund_policy | 997 |
| complaint | 1,000 |
| contact_customer_service | 1,000 |
| contact_human_agent | 999 |
| create_account | 997 |
| delete_account | 995 |
| delivery_options | 995 |
| delivery_period | 999 |
| edit_account | 1,000 |
| get_invoice | 999 |
| get_refund | 997 |
| newsletter_subscription | 999 |
| payment_issue | 999 |
| place_order | 998 |
| recover_password | 995 |
| registration_problems | 999 |
| review | 997 |
| set_up_shipping_address | 997 |
| switch_account | 1,000 |
| track_order | 995 |
| track_refund | 998 |

The observed class counts are close to balanced, ranging from 950 to 1,000 original records.

## Category distribution

| Category | Rows |
|---|---:|
| ACCOUNT | 5,986 |
| CANCEL | 950 |
| CONTACT | 1,999 |
| DELIVERY | 1,994 |
| FEEDBACK | 1,997 |
| INVOICE | 1,999 |
| ORDER | 3,988 |
| PAYMENT | 1,998 |
| REFUND | 2,992 |
| SHIPPING | 1,970 |
| SUBSCRIPTION | 999 |

No intent-to-category mapping conflicts were detected by the initial audit.

## Missing-value analysis

No missing values were detected in:

- `flags`
- `instruction`
- `category`
- `intent`
- `response`

No row had a missing `instruction` or `intent`.

## Instruction length

| Statistic | Characters |
|---|---:|
| Minimum | 6 |
| Maximum | 92 |
| Mean | 46.89 |
| Median | 48 |

Thirteen messages were shorter than the API's 12-character input minimum.

These 13 examples were retained in the ML dataset because the API input validation threshold is a separate product-level rule. Their split distribution was:

| Split | Short examples |
|---|---:|
| Train | 9 |
| Validation | 2 |
| Test | 2 |
| Total | 13 |

## Duplicate analysis

Duplicate detection normalization:

1. Unicode NFKC normalization.
2. Case folding.
3. Whitespace collapse.
4. Punctuation preserved.

Observed results:

| Measure | Value |
|---|---:|
| Repeated normalized instruction groups | 1,187 |
| Extra duplicate rows beyond the first | 2,598 |
| Same-intent duplicate groups | 1,187 |
| Conflicting-intent duplicate groups | 0 |

The preparation policy retains the first row from each same-intent exact normalized group and quarantines later duplicates.

No conflicting duplicate group was observed.

Semantic near-duplicate detection has not been performed.

## Entity placeholders

There were 7,042 placeholder occurrences across nine placeholder types:

| Placeholder type | Occurrences |
|---|---:|
| Account Category | 822 |
| Account Type | 1,011 |
| Currency Symbol | 372 |
| Delivery City | 234 |
| Delivery Country | 177 |
| Invoice Number | 8 |
| Order Number | 2,907 |
| Person Name | 887 |
| Refund Amount | 624 |

These are useful metadata for future extraction experiments but are not token-level BIO labels.

## Linguistic flags

The dataset contains 394 distinct flag combinations.

The complete observed distribution is exported to:

`reports/data_audit/flags_distribution.csv`

Flags are retained as metadata and are not used as features in the initial intent classifier.

## Cleaning outcome

| Measure | Rows |
|---|---:|
| Raw records | 26,872 |
| Usable records | 24,274 |
| Quarantined exact duplicates | 2,598 |
| Conflicting duplicate rows | 0 |

All 13 short messages remain in the prepared dataset.

## Important limitations

- Exact duplicate leakage was checked.
- Semantic near-duplicate leakage remains untested.
- No NER annotation quality has been established.
- No model performance has been measured in this phase.
- The dataset is synthetic/hybrid, not verified production ticket history.