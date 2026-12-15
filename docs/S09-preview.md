# S09 priority checks · December 15, 2026

Preview only. Based on 91bae85 above S08 38cba5f. Main was 3a8bebe. The research scripts supplying records match main. Keep this preview on a separate origin with its own S09 storage.

## Manual review

- American Samoa · The [30-day route](https://legalaffairs.as.gov/usvisa30day) describes qualifying status, online application, presentation of approval, ticket, lodging and telephone evidence. Both summaries name the route. The [nonresident U.S. citizen page](https://legalaffairs.as.gov/copy-of-usn-c-departure-docs) lists alternative identity documents and employment or assignment evidence. Refer visitors to immigration for applicability.
- Croatia · [eVisitor](https://gov.hr/?id=1433&lang=en&url=print) places the 24-hour registration duty on covered accommodation providers. Preparing ID is guest advice. Separate owner and nautical cases remain in the details.
- Japan · [Medicine controls](https://www.ncd.mhlw.go.jp/en/application2.html) come first because the agency recommends applying at least 14 days ahead for applicable permissions. Check prohibited ingredients and consult the source for urgent cases and psychotropic exceptions. The [eVISA notice](https://www.mofa.go.jp/j_info/visit/visa/visaonline.html) requires live display at the airport for eVISA users.

The review date applies to five summaries. Original research dates remain visible. Conflicts, changed scope or changed evidence suppress the affected summary. After 90 days the summary asks for verification. Critical and mandatory examples are synthetic tests. No live emergency monitoring is implied.

## Reproduction and results

Follow S06-preview.md for data generation and artifact preparation using the committed stylesheet. Run node scripts/test-travel-topics.mjs and node scripts/test-priority.mjs. Run PREVIEW_ROOT=dist python scripts/test-destination-selection.py with CHROMIUM set to the browser executable.

All seven shards passed validation. The audit retained 7,505 destination records in 7,429 statements plus two global records. Headless Chromium 92 on loopback checked all 79 limited and 196 full selections at 375 px. At 375, 768 and 1280 px the suite exercised keyboard links, navigation, overflow, a simulated older saved version, refresh, saving all profiles and offline reload and switching. Delayed Croatia and failed region retry tests passed. This covers viewport emulation only. Repeat with current browsers before release. The production upgrade, rollback and cross-app release checks remain separate.
