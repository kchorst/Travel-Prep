# S07 · Travel guidance by topic

The staged mapping covers the 35 research categories and 119 additional restriction titles in the S06 dataset. It does not change the selector, published site or underlying evidence.

| Traveler section | Topics | Statements after grouping |
| --- | ---: | ---: |
| Before you go | 13 | 3,373 |
| During your visit | 14 | 2,489 |
| Leaving the destination | 3 | 653 |
| Special activities | 5 | 914 |

Departure guidance has its own section so travelers can find onward paperwork and export restrictions together. Section order is for browsing. A requirement may need action earlier than its section suggests. Use the underlying phase, scope and any deadlines for reminders. Retain global aviation as a separate context.

## Audit

Run `node scripts/test-travel-topics.mjs --report` to regenerate [topic counts](../research/topic-counts.csv) and [exceptions](../research/topic-exceptions.csv). Run without the flag to validate only. An unknown title fails validation. Review it against the research codes before adding an explicit mapping.

The audit covers 4,725 restriction records and 2,780 alerts, including two global aviation entries. It keeps all 7,505 source objects and yields 7,429 statement groups. These are display counts, not a count of laws. The same wording in different jurisdictions stays separate.

- 75 matches span alerts and restrictions. One additional match is within Saint Helena alerts. For a shared statement, keep every original ID, authority, evidence classification, scope, URL and check date. The restriction title sets the primary topic when both feeds match. Nine have a second topic for cross-referencing.
- The exception report includes 14 source-marked conflicts, four missing dates, 220 prompts and 170 restrictions with explicit applicability checks. Flags can overlap. These checks do not resolve conflicts or independently verify legal requirements.
- Records are grouped only within one destination with matching text after outer whitespace trimming, phase, scope, URL and check date. Flagged items remain separate. Do not infer equivalence from similar wording.

## S08 handoff

Call `organizeGuidance(row)` on each S05 destination and separately on `globalAviation`. Each nonempty bucket contains a topic and ordered items. Use each item's evidence array for qualifications and source links. Its related codes can link back to the primary topic. Preserve a source's advisory or preliminary status and label conflicting guidance clearly. Never treat an empty category as confirmation that no restrictions exist.

During preview integration add travel-topics.mjs to the Pages artifact and service worker shell. Keep stable topic codes for navigation and do not migrate preview storage into production. Run the S06 browser checks again with assertions adapted for the new presentation.
