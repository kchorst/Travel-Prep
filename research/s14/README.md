# S14 · Notification and evidence reconciliation

Snapshot of Travel-Prep d4632dd and VisaBrowser eafa026. VisaBrowser staging 11450e6 adds a label map and counter without changing research. Each row represents one destination and one topic, independent of how many sources discuss it. Counts describe guidance records, including leads. They do not measure verified rules or personalized alerts.

| Checklist partition | Checks |
| --- | ---: |
| Both apps | 1,738 |
| Travel-Prep only | 3,513 |
| VisaBrowser only | 181 |
| Research for review | 3,347 |
| No usable finding in these inputs | 846 |
| Total | 9,625 |

The previous first-scan field totals 7,439 across destinations. Travel-Prep now counts topics in its own integrated view and has 4,374 empty cells. The two apps together have 4,193. VisaBrowser counts the distinct topics in its two alert feeds only. General visa rules and practical profile text are outside this measure. Global aviation stays separate. These are staging changes.

## Editorial handoff

Start with before.csv for S15. Use during.csv and departure.csv for S16, then specialist.csv for S17. See gaps.csv for remaining research. The topics and destinations reports give the same partition in two views.

Join finding_ids (pipe-separated) against official_source_findings_expanded.csv. Preserve destination, jurisdiction, phase, eligibility, date, open questions and source URL. Do not infer that a shared URL means two statements are identical. Review any scope mismatch. No records were promoted or rewritten.

| First review step, in precedence order | Checks |
| --- | ---: |
| Resolve conflict before summarizing | 24 |
| Check existing ID or identical text under a different topic | 7 |
| Check missing provenance | 0 |
| Verify leads or secondary reports | 585 |
| Clarify partial evidence, transition or scope | 90 |
| Check primary or confirmed source labels against originals | 2,133 |
| Assess advisories, policy and other guidance | 508 |

Route TP to Travel-Prep review. also_check_VB marks potential entry or baggage relevance. check_route needs an explicit routing decision. The 3,347 cells link to 3,375 unique candidate records. The matrix_blank flag recovers 449 missing matrix references from the findings ledger, comprising 441 leads and eight conflicts. They remain unverified. A further six no_finding rows on candidate cells were excluded. Across the entire ledger, exclude 269 no_finding rows, one superseded row and two global aviation records. The separate S10 review queue concerns already displayed records.

## Reproduce

Use the two cumulative files in a private input directory and the matching VisaBrowser staging checkout. From Travel-Prep run:

    python scripts/reconcile-alerts.py INPUT_DIRECTORY VISA_CHECKOUT --out /tmp/s14-review
    python scripts/test-reconciliation.py VISA_CHECKOUT

Compare regenerated CSVs to this snapshot before replacing any files. Source SHA-256 values:

- country_category_research_matrix.csv · 3a60dc40fe1709872fa3f727fde2d215d1330a8c7cec5b836b7cc5fcc987b7cb
- official_source_findings_expanded.csv · 139312c97a60b50fbbacd02466c97c49028987ed7b7e1b98f091dc1388b95f08
