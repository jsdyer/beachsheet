# Beach Sheet

Look up historical bacterial indicator measurements at beaches in Toronto and Halifax. Choose a municipality, beach, sampling season, day and station, or read a saved beach history. The web tool opens on the most recent date with a reported result at Marie Curtis Park East Beach. The share link restores the selected filters.

<!-- coolcode:guide -->
Choose a beach and season to see the original sampling dates and station labels. “All dates” shows every row from that season. A beach may have multiple station results on the same day. Toronto measures E. coli. Halifax records E. coli and enterococci in separate sample rows. CFU/100 mL means colony-forming units per 100 millilitres. An empty measurement stays blank, ND retains the source’s non-detect code and reporting limit where available, and a value such as >500 remains a lower bound. Halifax stations with no recorded beach name remain searchable in their own group. Each municipality has its own coverage dates. Check the linked municipality for current swimming notices.
Metro Vancouver beach histories list dated 30-day E. coli geometric means, with a link to current Vancouver Coastal Health notices.
<!-- /coolcode:guide -->

## Sources

| Municipality | Dataset | Licence | Current public notices |
| --- | --- | --- | --- |
| City of Toronto | [Toronto Beaches Water Quality](https://open.toronto.ca/dataset/toronto-beaches-water-quality/) | [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/) | [Toronto beaches](https://www.toronto.ca/explore-enjoy/parks-recreation/places-spaces/beaches-gardens-attractions/beaches/) |
| Halifax Regional Municipality | [Beach Water Quality](https://www.arcgis.com/home/item.html?id=68567ac8da7f49eea4af051d23ce18d7) | [Halifax Open Data Licence](https://data-hrm.hub.arcgis.com/pages/open-data-licence) | [Halifax supervised beaches](https://www.halifax.ca/parks-recreation/programs-activities/swimming/supervised-beaches-outdoor-pools-splash-pads) |

The Toronto CSV supplies collection date, station name, beach name and E. coli concentration. The [Toronto monitoring report](https://www.toronto.ca/legdocs/mmis/2025/ie/bgrd/backgroundfile-255787.pdf) documents the units. Halifax FeatureServer table 1 supplies sampling date, beach and station labels, indicator, report value, units and reportable detection limit. See the [Halifax sampling protocol](https://cdn.halifax.ca/sites/default/files/documents/about-the-city/energy-environment/halifaxbeachwaterqualitymonitoringprotocol2025-forweb.pdf). This tool displays historical records and does not derive current swimming advice, personal exposure or a whole-beach average.

## Build and verify

Python 3.12 runs the dependency-free collector and builder. The deployed site is static. It loads one small municipality/season selection at a time from committed JSON. Site requests transmit the selected beach/season files. Filtering dates and stations happens locally. No address, login, location permission or API key is needed.

```sh
python3 scripts/build.py
python3 -m http.server 8000 --directory dist
```

Open http://localhost:8000. Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v`, `python3 -m pip install -r tests/browser-requirements.txt`, `python3 -m playwright install chromium`, then `python3 tests/browser_smoke.py`. Check the results directory with JavaScript disabled and the sample explorer on a phone. `CHROME_PATH` optionally selects an existing Chromium binary for local smoke tests.

## Expand or customize

1. Every named beach, station, season and published sample date in the two inventories is selectable. Newly published records appear automatically on refresh. Add a future municipality’s original source and notice URLs to `scripts/sources.py`, a full-transfer fetcher to `scripts/acquire.py` and an explicit mapping for date, station, indicator, units and value in `scripts/refresh.py`. Retain qualifiers, missing values and different measurement methods.
2. For a new pre-rendered profile, copy a beach key from `web/data/index.json` into `profiles.json`. Pick a permanent descriptive path and add its use case to `tool.json`. The builder calculates the profile, per-season coverage, results directory and child sitemap from actual rows.
3. Run `python3 scripts/refresh.py` to update the committed capture. Both sources must return complete, validated inventories before the collector swaps the old files. Unexpected coverage shrinkage stops publication for review. The archive retains available prior seasons. Quarterly or yearly gaps in an authority’s history remain visible.
4. Rebuild, rerun tests, commit the reviewed capture and push to main with the repository owner's GitHub noreply identity. Pages deploys the tested output. In the hub, sync the guide and tool manifest, link the results and field note, regenerate discovery metadata and keep the independent freshness monitor pointed at `data/status.json`.
5. The `refresh.yml` Action runs Tuesdays at 07:23 UTC and can be dispatched manually. It publishes only after a successful collection, tests and offline build. `schedule-guard.yml` covers this collector. `data/status.json` reports the successful source check time, row counts and last sampling date in each inventory. A source check can be recent while the municipal records describe earlier seasons.

### Vancouver beach histories

The weekly refresh joins each configured Metro Vancouver beach area in `metro-sites.json` to its exact `LIMS.GMEAN30.*.ECOLI` series. Each published observation is a dated, overlapping 30-day mean in MPN/100 mL. These results appear in their own history pages. To add another beach, verify its data tag and health authority in the Beach Site Area layer, add its name, tag and unique URL slug, run `python3 scripts/metro.py`, then `python3 scripts/build.py`.
