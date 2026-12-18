# App Store Connect helpers

Used to fill and submit Tracet's Mac App Store listing (2026-11-26). Run with
`signing.env` exported, but with the **App Manager** key: the upload key in
`signing.env` is refused for metadata.

    set -a; source signing.env; set +a
    export APPLE_API_KEY=C98NKWGURV APPLE_API_KEY_PATH=~/.appstoreconnect/private_keys/AuthKey_C98NKWGURV.p8
    python3 scripts/asc/asc.py GET '/v1/apps?filter[bundleId]=ca.polivoxia.tracet'
    python3 scripts/asc/meta.py                 # listing text, categories, age rating, review notes
    python3 scripts/asc/meta.py --pricing       # also price and availability (see below)
    python3 scripts/asc/shots.py <dir of 2880x1800 pngs>   # replaces the screenshot set
    python3 scripts/asc/asc.py GET '/v1/apps/6839759747/reviewSubmissions?filter[platform]=MAC_OS'   # review status

`meta.py` holds the IDs of the store version record (created as 0.2.1, renamed to 0.2.2 and then 0.2.3 for the resubmissions) and its localization; a new
version gets new IDs (look them up with `asc.py`). Careful: `--pricing` re-creates the price schedule and
availability, making China mainland available again (it was removed after
the first run because it needs an ICP filing). Not in the API: App
Privacy, the review contact, and the App Compliance forms.

Listing rule since the 0.2.2 rejection (guideline 5.2.5): no Apple trademarks
(Mac, Apple Silicon, M1 and so on) in the listing, review notes, screenshots or
the app's UI text. Say "your computer" or "on device" instead.
