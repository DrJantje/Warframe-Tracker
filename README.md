# Warframe Acquisition Tracker

Public static tracker generated from Jantje's AlecaFrame data.

## Live account sync

The current ownership/mastery overlay comes from the private `DrJantje/Warframe-Account-Data` repository:

1. AlecaFrame updates its active `lastData.dat` cache.
2. The private account-data process publishes sanitized equipment data.
3. `scripts/build_tracker_sync.py` compares that data with this public tracker.
4. Only positive acquisition differences are emitted: newly owned items, newly mastered items, and explicit preservation overrides.
5. The private workflow copies the compact feed to `data/account-sync.json` when `TRACKER_PUBLISH_TOKEN` is configured. A local fallback publisher is also available in the private repository.
6. `app.js` merges the feed before rendering cards.

Safety rules:

- The live feed may promote ownership or mastery but never erase previously recorded mastery.
- Rank-40 completion is never inferred from ordinary Rank-30 affinity. It requires the existing explicit Rank-40 confirmation system.
- Full builds, installed mods, loadouts, currencies, resources, account identifiers, and the raw cache are not published here.

## Full acquisition refresh

The original eight-file AlecaFrame export remains useful for data that `lastData.dat` does not yet normalize completely, including exact Foundry state, blueprints/components, relic inventory, and constructible sets.

1. Export from AlecaFrame to `Desktop\AlecaFrame_Export`.
2. Double-click `Update_Tracker.bat` in the local repository clone.
3. The updater validates the eight JSON files, refreshes the normalized tracker snapshot, preserves manual Rank-40 overrides, commits the result, and pushes it to GitHub Pages.

Raw AlecaFrame exports are read locally and are not uploaded. The intended public output is limited to the normalized tracker snapshot, the compact positive account-sync feed, and game-related acquisition data.

## GitHub Pages publication boundary

`scripts/build_public_site.py` stages an explicit set of public tracker files in
`.site-package-stage/` after refresh and validation. The Pages workflow uploads
only that directory. The builder rejects missing files and linked inputs, clears
old staging contents, and verifies the exact output file list.

The public site contains the acquisition/mastery app, its two image assets, and
`data/{warframe,availability,nightwave-items,live,account-sync}.json`. Account
dashboard files, `data/account/`, `data/sessions/`, context exports, `llms.txt`,
scripts, tests, and local updater files are excluded. The public Arsenal link
opens the existing All items tracker view; Sessions and Ask are not published.

This boundary copies the approved JSON files unchanged; it does not sanitize
new fields added to them. Changes to their data producers still require review.
It also does not remove any files already committed to this public repository
or its history. Those existing account/session paths require a separate
retention and repository-cleanup decision; the restriction above states the
intended public-data policy, not proof that historical commits comply.

## Live world state

GitHub Pages refreshes `data/live.json` hourly from Digital
Extremes' raw [`worldState.php`](https://api.warframe.com/cdn/worldState.php)
feed. Invasions are parsed directly, and Cetus day/night is derived locally
from the `CetusSyndicate` expiry using WFCD's current 100-minute day / 50-minute
night logic. Temporary upstream failures retain the last valid DE snapshot and
do not block deployment of the rest of the tracker.

The page displays the provider, fetch time, payload age, and Cetus countdown,
and refreshes the published live payload once per minute while open.
