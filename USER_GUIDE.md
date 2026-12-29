# TravelPrep v1.3.16 User Guide

[Open TravelPrep](https://kchorst.github.io/Travel-Prep/) and choose a **Destination**. Use **Find a topic A–Z** to jump to the guidance you need.

TravelPrep is a travel-planning reference, not an official source of travel authorization or live conditions. Check official government and provider sources for current requirements and conditions before departure.

Aruba travelers should review the dated TRIP Aruba transition and distinguish registration from the air-arrival-only sustainability fee. Always check separate visa conditions.

Mongolia’s temporary 30-day tourist visa exemptions for 34 nationalities have a verified December 31, 2026 end date. Confirm any extension or other valid route for 2027 travel. South Korea’s separate 90-day exemption is reported extended through 2027, but direct official confirmation remains pending. Lesotho’s Ministry of Home Affairs reports the electronic visa application portal suspended and provides an application email; confirm the process if a visa is needed.

## Choose a Destination

The A–Z list includes 196 full profiles and 79 destinations with limited coverage. Limited destinations show their own guidance. Nearest browsing and adding a trip stop require a full profile. Switching destinations preserves your itinerary.

Use Back or Forward to revisit a selection. To share a destination, copy the address after selecting it. To update a saved copy, open the app online and reload after the update installs. Check for v1.3.16 before going offline.

Select **Find a destination** to search by name, alias, capital, region or code. Use **Browse order** to change the list.

TravelPrep remembers the last selected country in this browser and opens it next time. A first visit with no saved choice starts at Albania.

A destination link from VisaBrowser opens the matching guidance. If a code is unknown, choose a destination from the list.

- **A–Z** is the default. It lists all 275 destinations.
- **Nearest** lists full profiles by distance from the selected capital. The right arrow opens the closest capital east, and the left arrow opens the closest capital west, using longitude around the globe. This is not a border map or a recommended travel route.
- **Trip** shows only countries in your saved itinerary, in stop order. This option is available after adding at least one stop; add, remove, and reorder stops in the separate **Trip itinerary** section.

In A–Z and Trip modes, the previous and next buttons move through the active order. On a keyboard, the left and right arrow keys also browse destinations unless focus is in a control or on the map. On touch screens, swipe horizontally over the profile to move between destinations.

## Read a Profile

On a full profile, use **Plan**, **Arrive**, **Transport**, **Daily life** or **Etiquette** to open a practical guide. **Overview** collapses the sections. Follow topic links for related local requirements.

On a full profile, select **Check passport and visa requirements** to open the destination in VisaBrowser. The link shares only the destination code.

The profile label indicates whether the destination meets the project's profile-completeness criteria. It does not certify that details are current or replace checking official sources.

### Check rules and evidence

Open a topic, read who the guidance covers and expand **Sources and dates**. Source pages need internet access. A conflict notice links to the disputed topic. Check the question with the relevant authority. A preliminary lead does not establish a rule.

American Samoa, Croatia and Japan have selected **Priority travel checks**. Use **Details and evidence** to open the supporting record. Read the remaining topics even when no priority check appears. **Coverage and limitations** explains gaps. Global aviation guidance is separate.

## Use the Map

The map displays country boundaries and highlights the selected destination. Select another mapped country to open its profile. Use **Open map** beside the destination name to open a Google Maps search in a new tab. The embedded boundary map is bundled with the app and does not use an external tile service.

## Build a Trip

Expand **Trip itinerary** to access its controls. Choose a saved trip, or use **+** to create a named trip, the pencil button to rename it, and **×** to delete it after confirmation. A previous single itinerary appears as **My trip**. Use **Add country to trip** to add the selected destination. To add several destinations, open the country search, choose **Select for trip**, and tick the results. The region and trip filters can narrow the results; **Select visible** selects every result currently shown. Choose **Add selected to trip** to add the selection to the active trip. Choose **Done selecting** to return to opening profiles.

Trip stops appear in itinerary order. Select a stop to open its profile; use the up and down buttons to reorder it, or the remove button to delete it. **Clear trip** removes all stops from the active trip. Trips are saved automatically in this browser and are not synced between devices.

## Offline Use and Installation

The app shell, styles, map library and boundaries, and priority profile data are cached by the service worker after a successful online visit. A profile that has not been cached may not open offline.

To save every profile, connect to the internet and select **Save offline** beside the version number. Keep the page open until the status confirms that all profiles have been saved. Cached profiles are available offline in the same browser on the same device.

Choose a **Reminder** interval beside the version number: daily, weekly, or monthly (monthly by default). This interval controls when an offline reconnect reminder appears; it does not schedule background connections. TravelPrep checks for updates when opened online and when connectivity returns while it is open. Browsers do not reliably run scheduled checks while the app is closed. If a data update is found, the offline button shows **Update available** until the current version has been saved; select **Reload** to use a newly installed app-shell update.

For a more app-like launch, use your browser's **Install app** or **Add to Home Screen** option when available. Installation and offline caching require the hosted HTTPS site or a local development server at `localhost`; opening the HTML file directly does not support service workers.

## Updates and Troubleshooting

The app checks for a newer data version when it loads online and when connectivity returns while it is open. If it reports that travel data has changed, verify relevant details with official sources before relying on them. If you have been offline past your selected reminder interval, reconnect and open the app to check for newer data and app updates.

- **A profile will not load:** reconnect and reload; the profile may not have been cached yet.
- **The map is unavailable:** check that the app is fully loaded from the hosted site or local server, then reload while online.
- **The itinerary was not saved:** check browser storage settings or try another browser; trip data is local to this browser.
- **Offline mode is unavailable:** open the HTTPS site (or a localhost server) online first and wait for its service worker to install.
