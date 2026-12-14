# S08 · Destination guidance preview

| American Samoa · Limited coverage | Croatia · Full profile |
| --- | --- |
| ![American Samoa overview](s08-american-samoa.png) | ![Croatia overview](s08-croatia.png) |

| Before you go | A topic with its source expanded |
| --- | --- |
| ![Croatia topics](s08-topics.png) | ![Power bank guidance with evidence](s08-evidence.png) |

## How to use it

Pick a destination to see available sections. The numbers are counts of topics and practical guides, not warning counts. Expand a topic, then open Sources and dates for supporting information. A topic can link to a related entry without repeating the same statement. Global aviation guidance remains separate.

On full profiles, Plan, Arrive, Transport, Daily life and Etiquette open the corresponding guide. For example, Arrive leads to plug diagrams, connectivity advice and links to applicable local rules. Overview collapses the guide. When a region cannot load, the app retains the available destination guidance and offers a reload.

## Verification and next steps

Use a separate origin for this branch. Follow the [preview build instructions](S06-preview.md) on this branch with a dedicated port such as 8608. Run `node scripts/test-travel-topics.mjs` and `PREVIEW_ROOT=dist python scripts/test-destination-selection.py` after building. The latter needs Python Playwright with Chromium. The service worker includes the destination index, topic mapping and renderer. S08 uses separate preview storage keys.

This sprint reorganizes the existing research. Guidance has not been independently reverified. S09 will evaluate priority and summary wording. Before a production release, restore production storage identifiers and verify an upgrade from the current release. Keep production on its own branch while testing.
