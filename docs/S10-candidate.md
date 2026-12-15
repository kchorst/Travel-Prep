# S10 preview candidate · 15 December 2026

Base 6de7a7a. Main 3a8bebe has identical travel research inputs. Use an isolated origin. Preview cache, trip database and settings use the S10 namespace. Production storage migration and rollback belong to S11.

## Coverage and parity

All 275 destinations retain a single selector and integrated guidance. S08 already removed the standalone preliminary panel. Tests reject its return and check all IDs, original text, scope, URLs, dates, topic links and priority counts. The A–Z list links to local topics, including cross-references. Practical stages and global aviation stay separate.

The destination total is 7,503 records in 7,427 statements. Two global records bring the combined totals to 7,505 and 7,429. There are 76 shared statements with separate source entries. The two global entries were included in the S09 total.

## Editorial review

Five pilot summaries cover AS, HR and JP. There are zero reviewed critical summaries. The critical ordering test is synthetic. Absence of a summary makes no claim about safety. The remaining 272 profiles retain detailed guidance. No automatic promotion by keywords, jurisdiction or evidence type.

[Coverage](../research/s10-coverage.csv) counts each destination. The [review queue](../research/s10-review.csv) records 1,004 items across 270 destinations by source and ID. These are evidence qualifications, not 1,004 established hazards. The audit checked every queued record for exclusion from summaries. It did not independently verify every underlying rule.

- 796 leads including 220 generic prompts stay preliminary. For entry, onward travel, area permits and arrival forms, check nationality, route and timing. For health and medicine, verify transit history, ingredients and traveler circumstances.
- 170 applicability checks, 20 secondary scope reviews and one partial record retain their limits. Do not generalize UK-specific advice, local restrictions or carrier policies.
- Four records lack dates, including one secondary scope review. Keep both Singapore aircraft records, Tanzania plastics advice and Thailand battery guidance visibly undated.
- 14 conflicts in 11 destinations remain open. Separate records cannot override each other. A conflict suppresses promotion of its topic and adds a direct verification link. All 18 conflict and undated source URLs were attempted. Five original links were unavailable to the review tool (one each for IM, PH, TC, AE and VU). Keep their records and avoid treating source access as authority to settle a discrepancy.

| Destinations | Decision |
| --- | --- |
| PW, PH | Ask immigration about the applicable submission window. Avoid a fixed deadline. |
| IM, SA, TC, AE, GB, VU | Preserve distinct arrival and departure scopes, reporting forms and equality at the cash threshold. Avoid choosing an amount. |
| NZ | Refer travelers to their operating airline for onboard battery limits. |
| HK, IN | Preserve souvenir exemptions and airport-specific import uncertainty. Ask the competent authority before packing. |

## Verification

Use the committed CSS and S06 data and artifact steps. Run node scripts/test-travel-topics.mjs, node scripts/test-priority.mjs and node scripts/test-coverage.mjs. Regenerate coverage with --report only after reviewing changed inputs. Run PREVIEW_ROOT=dist python scripts/test-destination-selection.py with CHROMIUM pointing to the executable.

Local headless Chromium 92 tested all 79 limited and 196 full selections at 375 px. At 375, 768 and 1280 px it checked navigation, keyboard topic and conflict links, overflow, pilot evidence, simulated update notification, offline save, reload and switching. Delayed Croatia and region retry checks also ran. Test current browsers and cross-app links before release. No production deployment.
