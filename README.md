# Wildfire Response Analytics (Power BI)

![The Overview page: fire counts, hectares burned, seasonality by cause and a map of where fires start](docs/media/overview.png)

**A Power BI report on every wildfire reported in Alberta's Forest Protection Area from 2006 to 2025: how many there were, what started them, where, and how quickly crews reached and contained them.** It's built on the Government of Alberta's open historical wildfire data (27,828 fires, 50 fields each) and refreshes straight from the source.

## What the data shows

- **People start most fires, lightning burns most of the land.** 61% of fires were human-caused, but lightning fires account for 71% of the 7.3 million hectares burned.
- **A tiny share of fires does almost all the damage.** Only 1.9% of fires grew past 200 ha (class E), yet they burned **99.2%** of the total area. The median fire is 0.02 ha, smaller than a tennis court.
- **The season has two peaks.** Human-caused fires spike in May, before green-up; lightning fires take over in June to August.
- **Initial attack is fast.** The median fire has a crew on scene 14 minutes after dispatch and is being held about an hour after it was reported. 95.7% are held by 10:00 the next morning, and 93% are held at 4 ha or less.
- **Remote detection finds bigger fires.** Fires spotted by lookout towers and air patrols are larger when firefighting starts than those called in by the public or ground patrols.

## Report pages

| Page | What it answers |
|---|---|
| **Overview** | Fires and hectares per year, seasonality by cause, and a map of where fires start (each bubble is a ~30 km grid cell, drawn with a scatter chart so it needs no map service) |
| **Causes** | Fires by general cause, each year's share of area burned by cause, and a matrix that expands each cause group into recorded true causes |
| **Response** | Median time from report to each stage, held-by-10:00 and held-at-4-ha trends, fire size by detection method, and a response table by forest area |
| **Season tracker** | Fires to date in a chosen year against the 2006 to 2025 average, week by week, with year-over-year change and a 5-year rolling average |
| **Data quality** | Every problem found in the source data, the rule that caught it, the original value and what the model did about it |
| **Fire details** | A drill-through page: right-click any fire to see its timeline, hours between stages, conditions and its own data issues |

Every page has year and forest-area slicers.

| | |
|---|---|
| ![Causes page](docs/media/causes.png) | ![Response page](docs/media/response.png) |
| **Causes:** lightning versus people, by count and by area | **Response:** time to each stage, containment trends, results by forest area |
| ![Season tracker page](docs/media/season.png) | ![Data quality page](docs/media/quality.png) |
| **Season tracker:** 2025 week by week against the 20-year average | **Data quality:** every issue found, with the original value |

## How it's built

**Power Query (M)**
- One parameterised source URL. Raw rows get a stable row id, are trimmed, typed with an explicit culture, and have unparseable cells nulled instead of failing the refresh.
- The fact table is shaped record by record. Timestamps more than a year from the fire's own year (typos like 0201 or 2220) are dropped, and durations are only calculated when stages are in order.
- Fires are binned into a 0.25° × 0.5° grid for the map.
- A separate **Data Quality** table logs every fix: 1,016 issues on 1,009 fires, so 96.4% of fires are clean.

**Semantic model** ([full documentation](docs/model.md))
- Star schema: a `Fires` fact table with `Date`, `Forest Area`, `Cause`, `Size Class`, `Detection` and `Fuel Type` dimensions, all single-direction many-to-one, plus a marked date table.
- 39 DAX measures in display folders, each with a description and format string. They cover volume, causes, response medians, `SWITCH` over a disconnected stage table, time intelligence (`SAMEPERIODLASTYEAR`, `TOTALYTD`, `DATESINPERIOD` rolling averages, cumulative fires by week against a 20-year average), and dynamic titles.
- **Row-level security:** a *Forest Area Manager* role filters to the areas mapped to the signed-in user (`USERPRINCIPALNAME()`) in an access table. Try it with **Modeling → View as → Forest Area Manager → Other user**, using `north.manager@contoso.com`.

**Report as code**
- Saved as a Power BI Project (`.pbip`), so the model is readable TMDL and every page and visual is a JSON file that diffs cleanly in Git.
- A custom theme (`StaticResources/RegisteredResources/WildfireFieldReport.json`) keeps colour for meaning: violet for lightning, orange for human-caused, grey for the rest.
- **CI** (`.github/workflows/validate.yml`) checks every report file against Microsoft's published JSON schemas and checks that every field a visual uses exists in the model. It also requires every measure to have a description and folder, and fails if `docs/model.md` is out of date.

## Open it

1. Install [Power BI Desktop](https://www.microsoft.com/power-platform/products/power-bi/desktop) (Windows, free).
2. Clone the repo and open `WildfireResponse.pbip`.
3. Press **Refresh**. The data downloads straight from open.alberta.ca.

```bash
# the checks CI runs
pip install jsonschema referencing
git clone --depth 1 --filter=blob:none --sparse https://github.com/microsoft/json-schemas.git /tmp/json-schemas
git -C /tmp/json-schemas sparse-checkout set fabric/item/report/definition
python tools/validate_pbip.py . /tmp/json-schemas
python tools/document_model.py .
```

## Honest scope

- Figures are as published by the province. Fires are dated by when they were **reported**, the one timestamp every record has.
- Medians are used for times and sizes because a few fires burning for months would distort averages. Groups under 30 fires don't get a median.
- "Held by 10:00 the next day" and "held at 4 ha or less" are common wildfire response benchmarks, calculated here from the published timestamps. They aren't official provincial performance figures.
- The security role's sign-ins are sample addresses for testing in Desktop. A real deployment would map work accounts in the access table.
- Only Alberta's Forest Protection Area is covered, so most of the prairie and parkland regions aren't in this dataset.

## Data

[Historical wildfire data: 2006 to 2025](https://open.alberta.ca/opendata/wildfire-data), Government of Alberta, under the [Open Government Licence – Alberta](https://open.alberta.ca/licence). Fuel types follow the Canadian Forest Fire Behaviour Prediction (FBP) System.
