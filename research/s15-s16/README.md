# S15 and S16 · Before travel, during the visit and departure

Staging only. This snapshot reads the three S14 queues against the cumulative findings ledger checked on December 15, 2026. No change to the production sites, the source CSVs, the passport comparison engine or the five priority summaries.

| Queue | Reviewed topic pairs | New topic entries | Existing records linked | Records also routed to VisaBrowser |
| --- | ---: | ---: | ---: | ---: |
| Before travel | 1,087 | 1,082 | 5 | 373 |
| During the visit | 1,275 | 1,274 | 1 | 0 |
| Departure | 348 | 348 | 0 | 101 |

Each pair is a destination and topic. Some have multiple records. The 2,724 new Travel-Prep records retain their evidence IDs. VisaBrowser contains a subset of 474 records in 473 pairs, selected by explicit relevance in the ledger. Candidate-only routing stays in Travel-Prep. Six secondary topics link to the existing statement in the same jurisdiction.

## Evidence limits

The review checked ID, jurisdiction key, date, status, URL structure, duplicate routing and coverage for every row. The 120 records with multiple source URLs have separate links. Link parsing does not establish availability or independently verify a rule. Review before production. An entry under a topic means there is material to check, including a question or limited evidence.

- 37 records use refreshed summaries. These include 29 instances of the same international air transport baseline, not 29 local laws. The other eight concern Andorra and American Samoa. The compiler retains the source URLs and sets the review date for these records only.
- 1,708 scoped source notes and 431 advisories retain the original research dates. These are earlier research, without a fresh review of every cited page.
- 526 records use verification questions in place of uncertain, incomplete or sensitive detail. A further 22 records in 19 disputed pairs ask travelers to verify without choosing a rule. The original ledger retains all alternatives.
- The remaining directory reconciles the staged guide with the ledger. 8,142 of 9,625 pairs have an entry or explicit cross-reference across the apps. 637 specialist candidates and 846 gaps remain. The 1,552 flagged records in review.csv include legacy qualifications and are a separate measure. None of these counts measures legal certainty.

## Reproduction

Use the S14 versions of the two cumulative CSVs. Run from Travel-Prep with the staged VisaBrowser checkout as VISA. Before regenerating, review any change in the source checksum, label mappings, coverage or routing.

    python scripts/stage-guidance.py INPUT/official_source_findings_expanded.csv VISA
    node scripts/test-travel-topics.mjs --report
    node scripts/test-destination-index.mjs --snapshot
    node scripts/test-coverage.mjs --report
    python scripts/reconcile-alerts.py INPUT VISA
    python scripts/test-reconciliation.py VISA
    node scripts/build-data-shards.mjs
    node scripts/validate-data-shards.mjs
    node scripts/prepare-pages-artifact.mjs
    PREVIEW_ROOT=dist python scripts/test-destination-selection.py

Use isolated storage for all previews. Rebuild and verify on the final release version before deploying.
