# Beach Sheet

Type a beach or city on the home page or in [Beach histories](https://coolcode.ca/beachsheet/results/). Each match shows its latest reported date and reading. Toronto and Halifax show the range across station samples, preserving bounds, non-detects and missing values individually. Ottawa shows a sampling-day geometric mean and Metro Vancouver shows a 30-day geometric mean. Select a match for its history, chart and original readings. Press Enter to open a single match.

Search runs locally over the published archive. A single match also links directly to the local authority. For current swimming conditions, check local notices and signs at the beach.

The home page starts with the last reported samples at Marie Curtis Park East Beach. Open **Change beach, date or station** for the municipality, beach, sampling season, day and station filters. The share link restores those selections. The [Montevideo explorer](https://coolcode.ca/beachsheet/montevideo/) shows separate municipal flag reports for Uruguay.

<!-- coolcode:guide -->
Compare Petrie East Bay and Petrie River in Ottawa, or try the east and west sides of White Rock. Pick a point, find the largest difference on a shared date and open the original beach histories. Ottawa combines samples from one day. Metro Vancouver combines 30 days. Toronto and Halifax show individual stations instead. Check current local notices and signs before swimming.
Change the comparison date to see how old that result is and open the local authority’s notices above the chart. The source check tells you when we checked the file. Current conditions remain unknown here.
Open After the rain and choose Sunnyside Beach. Compare one and three preceding days at the same wet threshold. Inspect an unusual dot, then open its date for the original samples. A regional weather station may miss local rain.
Open Montevideo beach flags and choose Pocitos. Compare the sea and sanitary flags at each station in the dated snapshot. The city’s live map and signs at the beach provide current guidance.
Pick a Nova Scotia beach and guess its rank. In 2023 Martinique ranked third with a count of 12,035. Slide back to see earlier summers. Repeat visitors can count more than once.
<!-- /coolcode:guide -->

Age uses the calendar date in the beach region, including the calculation date for a Metro Vancouver rolling mean. On an all-dates station chart the newest date on that page sets the age. In After the rain, the bars use the newest matched date and the scatter plot tracks the selected point. If adding a region, include its time zone in `web/status.mjs` and verify local notice links.

The shared page template uses `web/parasol.svg` for both the masthead and tab icon. Keep it aligned with the CoolCode catalogue mark. The collection cards in `scripts/guides.py` open a station in the selected city or its archive of averages. Each card shows the latest reported value date across the collection, which may differ from the selected beach.


## Sources

| Municipality | Dataset | Licence | Current public notices |
| --- | --- | --- | --- |
| City of Toronto | [Toronto Beaches Water Quality](https://open.toronto.ca/dataset/toronto-beaches-water-quality/) | [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/) | [Toronto beaches](https://www.toronto.ca/explore-enjoy/parks-recreation/places-spaces/beaches-gardens-attractions/beaches/) |
| Halifax Regional Municipality | [Beach Water Quality](https://www.arcgis.com/home/item.html?id=68567ac8da7f49eea4af051d23ce18d7) | [Halifax Open Data Licence](https://data-hrm.hub.arcgis.com/pages/open-data-licence) | [Halifax supervised beaches](https://www.halifax.ca/parks-recreation/programs-activities/swimming/supervised-beaches-outdoor-pools-splash-pads) |
| City of Ottawa | [Beach Water Sampling](https://www.arcgis.com/home/item.html?id=e5ae84eb794e4dfe85d755013c136b45) | [Open Data Licence – City of Ottawa](https://ottawa.ca/en/city-hall/get-know-your-city/open-data#open-data-licence-version-2-0) | [Ottawa Public Health](https://www.ottawapublichealth.ca/clinics-education-and-supports/water-quality-and-safety/beach-water-quality/) |
| Metro Vancouver | [Historical monitoring results](https://gis.metrovancouver.org/arcgis/rest/services/Historical_Data/FeatureServer/0) | [Metro Vancouver Open Data Licence](https://open-data-portal-metrovancouver.hub.arcgis.com/pages/Open%20Government%20Licence) | [Vancouver Coastal Health](https://www.vch.ca/en/service/public-beach-water-quality) and [Fraser Health](https://www.fraserhealth.ca/health-topics-a-to-z/recreational-water/beach-conditions) |

The Toronto CSV supplies collection date, station name, beach name and E. coli concentration. The [Toronto monitoring report](https://www.toronto.ca/legdocs/mmis/2025/ie/bgrd/backgroundfile-255787.pdf) documents the units. Halifax FeatureServer table 1 supplies sampling date, beach and station labels, indicator, report value, units and reportable detection limit. See the [Halifax sampling protocol](https://cdn.halifax.ca/sites/default/files/documents/about-the-city/energy-environment/halifaxbeachwaterqualitymonitoringprotocol2025-forweb.pdf). This tool displays historical records and does not derive current swimming advice, personal exposure or a whole-beach average.

## What the charts compare

The [Health Canada guidance](https://www.canada.ca/en/health-canada/services/publications/healthy-living/recreational-water-quality-guidelines-indicators-fecal-contamination.html) supplies culture-based single-sample action values of 235 E. coli and 70 enterococci per 100 mL. These fixed reference lines apply only to station rows in CFU/100 mL with a matching indicator. Halifax adopted updated guidance in 2024 and also evaluates groups of samples. Toronto makes its own posting decisions. The comparisons cannot reconstruct a closure. Vancouver uses the separate 200 E. coli geometric mean reference documented by [Vancouver Coastal Health](https://www.vch.ca/en/media/7206).

The [two-site comparison](https://coolcode.ca/beachsheet/results/compare-beaches/) keeps the averaging periods separate. Ottawa’s combined workbook sheet gives sampling-day geometric means (usually five samples) in E. coli per 100 mL. The city switched to weekly sampling in 2025, can take extra samples, and describes 1,000 as the reporting maximum. Metro Vancouver supplies rolling geometric means over 30 days. Nearby dates can share samples. The historical line at 200 uses each site's linked authority for context. Monitoring includes recreational waters without designated swimming beaches. Always check current conditions separately.

The chart uses actual time spacing, with a gap for an explicit missing value or more than ten days between readings. A connecting segment is a visual guide. The largest gap button compares unrounded results on shared dates and breaks ties in favour of the latest date. The new histories keep all numeric dates, including zero. Ottawa’s blank, dash, N/A and Not Open entries appear as missing. Historical status labels stay in the original workbook.

The provincial page separates the weekly local archives from selected 2026 reports. New Brunswick examples transcribe collection dates and five MPN results from the provincial pages for [Parlee](https://beaches.gnb.ca/en/SamplingLocation/Details/5882), [Murray](https://beaches.gnb.ca/en/SamplingLocation/Details/5883) and [Mactaquac Main](https://beaches.gnb.ca/en/SamplingLocation/Details/6069). Use View Past Data for those dates after the season changes. The Manitoba example summarizes the September 4, 2026 [weekly bulletin](https://www.gov.mb.ca/sd/pubs/water/lakes-beaches-rivers/beach_update.pdf), whose URL rotates. Quebec and Saskatchewan links open official programs. External links take you to the named provider. No automatic request sends your filters to another provider.

## Build and verify

Python 3.12 runs the dependency-free collector and builder. The deployed site is static. It loads one municipality/season for station samples or one regional archive for a two-site comparison. Site requests include the requested files and any selections in the URL. Filtering dates and stations happens locally. No address, login, location permission or API key is needed.

```sh
python3 scripts/build.py
python3 -m http.server 8000 --directory dist
```

Open http://localhost:8000. Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v`, `python3 -m pip install -r tests/browser-requirements.txt`, `python3 -m playwright install chromium`, then `python3 tests/browser_smoke.py`. Check the results directory with JavaScript disabled and the sample explorer on a phone. `CHROME_PATH` optionally selects an existing Chromium binary for local smoke tests.

## Expand or customize

### Montevideo beach flags

The [Pocitos example](https://coolcode.ca/beachsheet/montevideo/?beach=pocitos) starts with the local capture time, station locations across Montevideo and reports for one beach. Each station's sea and sanitary flags have independent expiry fields. Unknown codes, missing times and expired observations provide no current safety information. The collector never treats the download time as the observation time. Sanitary warnings can have many causes. They cannot be converted into bacterial counts or a laboratory test. See the [city’s guide](https://montevideo.gub.uy/tipo/area-tematica/ambiente/gestion-ambiental/playas/banderas-de-prevencion-en-playas) and [current city map](https://montevideo.gub.uy/tipo/area-tematica/ambiente/gestion-ambiental/playas/estado-de-playas-de-montevideo).

Source: Intendencia de Montevideo, [Servicio de playas](https://api.montevideo.gub.uy/apidocs/beaches), [Licencia de Datos Abiertos – Uruguay](https://api.montevideo.gub.uy/condicionesdeuso). CoolCode selects fields, translates labels, groups stations by the exact `beach` code in `/beaches/lifeguardstations`, and plots station coordinates. The separate `/beaches` endpoint currently lists station directory entries. Its name and description can disagree with the station feed. Cross-reference only when the numeric suffix and accent-normalized station name agree. Unmatched directory rows stay in the JSON. A missing match never drops a station or changes its reported beach. The December 23, 2026 check yielded 32 stations, 19 distinct beach codes, 31 directory entries and 29 confirmed cross-references. New beach codes appear automatically. Add optional display names to `web/playas-model.mjs`. The dropdown orders beaches by westernmost station. Selections are local and share links open the latest snapshot. OpenStreetMap links send the selected public station coordinates to that site only when followed.

Configure `MONTEVIDEO_BEACHES_CLIENT_ID` and `MONTEVIDEO_BEACHES_CLIENT_SECRET` for the Playas subscription in this repository's Actions secrets. Run **Montevideo beach flags** on main, or let `montevideo.yml` run daily at 16:37 UTC. Each run obtains one short-lived token and reads two municipal lists on the server. For a local refresh, provide both credentials through the environment and run `python3 scripts/montevideo.py`. Never check in credentials or raw responses. Inspect `web/montevideo/status.json` and `data.json` there. Run the tests, build and publish as below. The separate directory survives Canadian refreshes. Duplicate station IDs, empty lists, an unexpected loss of more than a quarter of a collection, rejected access or an upstream outage preserve the previous snapshot. The failed workflow publishes an error receipt through Pages and keeps the previous success time in `checked_at`. The hub monitors both secret names through `api-health.json`. The guard covers both scheduled workflows.

### Canadian archives

Edit `reports.json` to add a station example (beach key, ISO date, label) or a dated New Brunswick excerpt (park ID, indicator and five reported values per day). Keep the first example aligned with the worked guide in `scripts/guides.py`. Review evidence, units, methods and guide text together before changing any reference. Rebuild and test as below. The seasonal peak uses exact values only, with the latest date first on ties. It skips mixed indicators. The main archive dates use the last actual reported result, so later empty rows do not extend them.

1. Every named beach, station, season and published sample date in the two individual station inventories is selectable. Newly published records appear automatically on refresh. Add a future municipality’s original source and notice URLs to `scripts/sources.py`, a full-transfer fetcher to `scripts/acquire.py` and an explicit mapping for date, station, indicator, units and value in `scripts/refresh.py`. Retain qualifiers, missing values and different measurement methods.
2. For a new pre-rendered profile, copy a beach key from `web/data/index.json` into `profiles.json`. Pick a permanent descriptive path and add its use case to `tool.json`. The builder calculates the profile, per-season coverage, results directory and child sitemap from actual rows.
3. Run `python3 scripts/refresh.py` to update the committed capture. Toronto, Halifax and Ottawa require complete downloads. The shared downloader waits 10 and 30 seconds between attempts for temporary network and gateway failures. It stops immediately on an access denial, rate limit or Retry-After response. If Metro Vancouver times out, loses its connection or returns a rate limit or transient server error, the collector can keep its previously verified archive unchanged. The collector checks the saved sites, dates, readings and available checksum before reuse. Invalid responses, missing archives or unexpected coverage loss stop publication for review. Quarterly or yearly gaps in an authority’s history remain visible.
4. Rebuild, rerun tests, commit the reviewed capture and push to main with the repository owner's GitHub noreply identity. Pages deploys the tested output. In the hub, sync the guide and tool manifest, link the results and field note, regenerate discovery metadata and keep the independent freshness monitor pointed at `data/status.json`.
5. The `refresh.yml` Action runs Tuesdays at 07:23 UTC and can be dispatched manually. It publishes only after a successful collection, tests and offline build. `schedule-guard.yml` covers this collector. `data/status.json` reports the successful source check time, row counts and last sampling date in each station inventory. The two mean archives store their own check dates. A source check can be recent while the municipal records describe earlier seasons.

### Add a comparison or monitoring site

Add a pair to `pairs` in `reports.json`. Choose `metro` or `ottawa`, two site slugs without the trailing `-water-quality`, an ISO day with both results and a short label. Rebuild and test. Any pair in the same collection remains selectable without a preset.

For an additional Metro Vancouver site, verify its name, municipality, health authority and exact `LIMS.GMEAN30.*.ECOLI` tag in the [Beach Site Area layer](https://gis.metrovancouver.org/arcgis/rest/services/Beach_Site_Area/FeatureServer/0). Add these fields and a unique permanent slug to `metro-sites.json`. A new authority also needs a notice link in `scripts/metro.py` and `web/compare.mjs`. The collector verifies the full history against ArcGIS IDs and retains the configured series only. On December 6, 2026 this covered all 41 named areas in that layer.

Ottawa beach names come from the combined multi-year worksheet, including both Petrie locations. New names appear automatically. If the publisher changes the item, date format or headings, review `scripts/ottawa.py` and the comparison source link. Review any missing dates before replacing an archive. Use the refresh, verification and publishing steps above.

The Tuesday refresh stages all four archives together. In `data/status.json`, `checked_at` covers Toronto and Halifax. For Metro Vancouver, use `metro_checked_at`, `metro_sha256` and `metro_retained`. A retained archive keeps its prior date, with an Action warning, a short `metro_error` and a notice on its pages. A successful validated download clears the notice. Run the full refresh above to retry.

## [After the rain](https://coolcode.ca/beachsheet/rain/)

The existing weekly refresh matches named Toronto and Halifax beach samples to daily [ECCC climate observations](https://api.weather.gc.ca/collections/climate-daily). No key. Change climate identifiers and labels in `web/rain-stations.json`. Run `python scripts/rain.py` to rebuild just this comparison, test and publish as above. The API uses CLIMATE_IDENTIFIER, local dates and TOTAL_PRECIPITATION in millimetres. `web/data/rain.json` stores exact queries, source dates, gauge coordinates, and numerical columns. A failed weather download leaves the previous comparison available with its original dates. Contains information licensed under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). Credit Environment and Climate Change Canada and municipal providers above.

For each named beach and indicator the median of the numeric results on each sampling date is a single point. Missing, non-detect and censored values are omitted and counted. This can bias the comparisons. Totals use the 1, 2 or 3 preceding local calendar days only. Missing weather days never count as dry. Trace amounts reported as zero stay zero. Dry and wet groups report the median of their daily medians. The interactive scatterplot uses log10(count + 1). Spatial variability, seasons, sampling patterns and other conditions matter. This is an association and cannot support swimming advice. The existing sample and advisory links remain available.

## [Nova Scotia · Lifeguard counts · 2000–2023](https://coolcode.ca/beachsheet/#crowds)

The [Lifeguard Beach Counts file](https://data.novascotia.ca/d/ak4w-ymqm) contains 446 beach-year observations. Contains information licensed under the [Nova Scotia Open Government Licence](https://novascotia.ca/opendata/licence.asp). See the provincial record’s Usage Considerations for the four daily counts and retained maximum. Historical counts reflect activity at participating beaches. Coverage varies, repeat visitors can count more than once and the figures offer no information on present swimming conditions. Rank equals one plus the number of higher counts in the same year. Missing years are gaps.

Check this file annually for additional seasons and confirm coverage before adding them. This view is independent of sample and flag refreshes.

The separate 2026 note cites the [Nova Scotia Lifeguard Service season report, page 4](https://fliphtml5.com/aobyz/vlbq/4/). The report sums available daily maxima in column H of the Beach Captain Daily Update from June 24 through September 1, reviewed September 13, 2026. Summing the 24 location rows gives 166,402 across 1,151 reporting days counted separately by location. A person can appear repeatedly. Missing dates stay out of the totals. Verify the number of observations per day and the area covered before comparing these figures with the provincial series. Keep this note outside the archived JSON and rankings.

Original [publisher record](https://data.novascotia.ca/d/ak4w-ymqm) and [download](https://data.novascotia.ca/api/v3/views/ak4w-ymqm/export.csv). This is a separate, reviewed edition, with no change to the primary tool's refresh cadence. Selections stay in this tab unless you share the generated link.

### Expand or customize the crowds view

Run `python3 scripts/crowds.py` or pass a saved download as the first argument. For a new edition, review the fields, coverage, publication terms, and methodology. Pin a newly reviewed SHA-256, captured date and expected row count in `scripts/crowds.json` and adjust its defaults if desired. Rerun the importer and keep prior files. Update the dated URL in `web/crowds.mjs`, the linked HTML and guide, then check the anchors in `tests/test_crowds.py`. Use the normal test, build, browser and main-branch Pages steps before resyncing the CoolCode guide and manifest.

### Independent Metro Vancouver recovery

If the weekly collector retains an earlier Metro Vancouver archive after a network failure, the optional VPS collector can check the two public Metro Vancouver layers. It reads the full site list, all history IDs and all history pages. A missing page, duplicate ID, changed site identity or failed request stops collection. This cannot update the Toronto, Halifax or Ottawa clocks.

The watchdog sends a digest covering every configured site and row, along with each series length and its last 32 observations. This keeps the compressed evidence small. The receiver reconstructs the complete series from the prior archive and compares the digest. A previously published value cannot change or disappear. More than 32 additional observations at one site, revisions and changed coverage need a normal full refresh and review. Only a complete match advances Metro Vancouver’s date and retires the warning.

Before enabling or changing collection, run the normal offline tests and build. Pin `metro-sites.json` and the files `acquire.py`, `metro.py`, `refresh.py`, `sources.py` and `vps_recovery.py` under `scripts/` in the [source-recovery manifest](https://github.com/jsdyer/jsdyer.github.io/blob/main/services/source-recovery/README.md). Upgrade the separate VPS collector. Only a fresh watchdog App dispatch to `vps-recovery.yml` on main is accepted. The receiver runs the tests, offline build and browser checks before committing the two verified files and deploying Pages. Compare `metro_checked_at` and `metro_retained` in the published `data/status.json`.
