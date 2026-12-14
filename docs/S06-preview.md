# Single destination selector · S06 preview

This branch is an opt-in preview based on v1.2.26 and S05. Keep it off the production origin. To run it locally with Node 22 and Python 3, use a separate checkout and a port dedicated to this preview.

```sh
npm ci
npm run build:css
node scripts/build-data-shards.mjs
node scripts/validate-data-shards.mjs
node scripts/test-destination-index.mjs
python scripts/test-first-scan-alerts.py
node scripts/prepare-pages-artifact.mjs
python -m http.server 8606 --bind 127.0.0.1 --directory dist
```

Open [American Samoa](http://127.0.0.1:8606/#country=AS) or [Croatia](http://127.0.0.1:8606/#country=HR). The header says Preview. The preview uses its own local storage, itinerary database and caches. Production trips stay in the live app.

- A–Z lists all 275 destinations. Limited entries retain their own guidance. Search includes alternative names. Nearest and trip planning require a full profile.
- Select a destination through search, the dropdown, a mapped boundary or a saved stop. The selected entry, visible guidance and country link should agree. Global aviation is separate.
- To test offline, save all profiles while connected, disconnect and reload the preview. No migration of existing installations is attempted here.

For browser regression tests, install Python Playwright with Chromium and run `PREVIEW_ROOT=dist python scripts/test-destination-selection.py`. Optionally set CHROMIUM to the local executable.

Before production integration, restore the production database, storage keys and cache names, advance the shell revision and verify an upgrade with existing trips. Keep the new module in both the shell and the Pages artifact. The original layout remains on main at 3a8bebec1493b178efcbf8986f260255614cd9f0. S07 and S08 will organize topics and integrate the remaining guidance panels.

## Mobile preview

| American Samoa | Croatia |
| --- | --- |
| ![Limited guidance](s06-american-samoa.png) | ![Full profile](s06-croatia.png) |
