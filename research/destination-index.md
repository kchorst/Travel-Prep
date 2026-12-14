# Unified destination index

S05 is data-only. The production selector, service worker and Pages artifact are unchanged.

For S06, import buildDestinationIndex from destination-index.mjs and pass the destination array from data/index.json, globalThis.firstScanTravelAlerts and globalThis.travelRestrictions after both restriction scripts load. Include the module in the Pages build and offline shell before using it in the app.

Use row.code for selection and #country links. Match row.name and row.aliases for search, returning all matches. Keep SH and X-SHT separate, even when the shared search name matches both. Retain profile.id for trips and map lookups. A null profile means limited coverage. Show only that row's guidance and never supply a parent jurisdiction by default. Empty guidance arrays mean no entries in that source. Keep scope, check dates and evidence status when displaying findings. Show globalAviation separately.

Run `node scripts/test-destination-index.mjs --snapshot` after data changes to validate and refresh the audit JSON. The JSON contains counts and references for review. Generate the live index from current data so updates cannot leave a second copy of the guidance behind.
