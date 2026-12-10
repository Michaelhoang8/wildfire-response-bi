# Semantic model

Generated from the TMDL files by `tools/document_model.py`. Do not edit by hand.

## Tables

| Table | Purpose | Columns | Measures |
|---|---|---|---|
| Fires | One row per wildfire reported in the Forest Protection Area, cleaned in Power Query. | 45 visible, 9 hidden | 0 |
| Area Access (hidden) | Who may see which forest area. Drives the Forest Area Manager security role. | 2 visible, 0 hidden | 0 |
| Cause | General causes grouped into lightning, human and other. | 3 visible, 2 hidden | 0 |
| Data Quality | One row per problem found in the source data, and what the model did about it. | 6 visible, 1 hidden | 0 |
| Date | Calendar of every day from 2006 to 2025, marked as the model's date table. | 7 visible, 1 hidden | 0 |
| Detection | How the fire was first detected. | 2 visible, 0 hidden | 0 |
| Forest Area | The ten forest areas; the first letter of a fire number says which one. | 2 visible, 0 hidden | 0 |
| Fuel Type | Canadian Fire Behaviour Prediction System fuel types. | 3 visible, 0 hidden | 0 |
| Metrics | Home for every measure in the report. | 0 visible, 1 hidden | 39 |
| Size Class | Wildfire size classes A to E. | 4 visible, 1 hidden | 0 |
| Stage | Response stages, for the median-time-to-stage chart. Not related to other tables. | 1 visible, 1 hidden | 0 |

## Relationships

All single-direction, many-to-one.

| From (many) | To (one) |
|---|---|
| `Fires.'Report Date'` | `Date.Date` |
| `Fires.'Area Code'` | `'Forest Area'.'Area Code'` |
| `Fires.'General Cause'` | `Cause.'General Cause'` |
| `Fires.'Size Class'` | `'Size Class'.'Size Class'` |
| `Fires.'Detection Code'` | `Detection.'Detection Code'` |
| `Fires.'Fuel Code'` | `'Fuel Type'.'Fuel Code'` |
| `'Data Quality'.'Fire ID'` | `Fires.'Fire ID'` |

## Row-level security

**Forest Area Manager**: Forest area managers see only the areas listed for their sign-in in the Area Access table.

```dax
-- filter on Forest Area
'Forest Area'[Area Code] IN CALCULATETABLE ( VALUES ( 'Area Access'[Area Code] ), 'Area Access'[User Email] = USERPRINCIPALNAME () )
```

## Measures (39)

### Causes

**Human-caused Fires**: Fires with a human general cause. Format: `#,0`.

```dax
CALCULATE ( [Total Fires], Cause[Cause Category] = "Human" )
```

**Lightning Fires**: Fires started by lightning. Format: `#,0`.

```dax
CALCULATE ( [Total Fires], Cause[Cause Category] = "Lightning" )
```

**% Human-caused**: Share of fires with a human cause. Format: `0.0%`.

```dax
DIVIDE ( [Human-caused Fires], [Total Fires] )
```

**Hectares From Human-caused Fires**: Area burned by human-caused fires. Format: `#,0`.

```dax
CALCULATE ( [Hectares Burned], Cause[Cause Category] = "Human" )
```

**% Area From Lightning**: Share of burned area from lightning fires. Format: `0.0%`.

```dax
DIVIDE ( CALCULATE ( [Hectares Burned], Cause[Cause Category] = "Lightning" ), [Hectares Burned] )
```

### Data quality

**Data Quality Issues**: Problems found in the source rows. Format: `#,0`.

```dax
COUNTROWS ( 'Data Quality' )
```

**Fires With Issues**: Fires with at least one problem. Format: `#,0`.

```dax
DISTINCTCOUNT ( 'Data Quality'[Fire ID] )
```

**% Fires Without Issues**: Share of fires with no data problems. Format: `0.0%`.

```dax
1 - DIVIDE ( [Fires With Issues], [Total Fires] )
```

### Report helpers

**Selected Years**: The year or year range in context, for titles. Returns text.

```dax
VAR FirstYear = MIN ( 'Date'[Year] )
VAR LastYear = MAX ( 'Date'[Year] )
RETURN
    IF ( FirstYear = LastYear, FORMAT ( FirstYear, "0" ), FORMAT ( FirstYear, "0" ) & " to " & FORMAT ( LastYear, "0" ) )
```

**Season Chart Title**: Dynamic title for the season tracker. Returns text.

```dax
"Fires to date in " & [Selected Years] & " (per year) against the 2006 to 2025 average"
```

### Response

**Median Minutes Dispatch to Arrival**: Typical time from dispatch until the first crew is on scene. Format: `#,0`.

```dax
MEDIAN ( Fires[Hours Dispatch to Arrival] ) * 60
```

**Median Hours Report to Arrival**: Typical time from report to first crew on scene. Format: `#,0.0`.

```dax
MEDIAN ( Fires[Hours Report to Arrival] )
```

**Median Hours Report to Held**: Typical time from report until the fire is being held. Format: `#,0.0`.

```dax
MEDIAN ( Fires[Hours Report to Held] )
```

**Median Hours Report to Under Control**: Typical time from report to under control. Format: `#,0.0`.

```dax
MEDIAN ( Fires[Hours Report to Under Control] )
```

**Median Days Report to Extinguished**: Typical time from report to extinguished, in days. Format: `#,0.0`.

```dax
MEDIAN ( Fires[Hours Report to Extinguished] ) / 24
```

**Median Size at Firefighting Start (ha)**: Typical fire size when firefighting begins; blank for groups under 30 fires, where a median is unreliable. Format: `#,0.00`.

```dax
IF ( [Total Fires] >= 30, MEDIAN ( Fires[Size at Firefighting Start (ha)] ) )
```

**% Held by 10:00 Next Day**: Of fires with an assessment and a held time, the share held by 10:00 the next morning. Format: `0.0%`.

```dax
DIVIDE (
    CALCULATE ( COUNTROWS ( Fires ), Fires[Held by 10:00 Next Day] = TRUE () ),
    CALCULATE ( COUNTROWS ( Fires ), NOT ISBLANK ( Fires[Held by 10:00 Next Day] ) )
)
```

**% Held at 4 ha or Less**: Of fires with a held size, the share held while 4 ha or smaller. Format: `0.0%`.

```dax
DIVIDE (
    CALCULATE ( COUNTROWS ( Fires ), Fires[Held at 4 ha or Less] = TRUE () ),
    CALCULATE ( COUNTROWS ( Fires ), NOT ISBLANK ( Fires[Held at 4 ha or Less] ) )
)
```

**Median Hours From Report to Stage**: Median hours from report to the stage on the axis (use with the Stage table). Format: `#,0.0`.

```dax
SWITCH (
    SELECTEDVALUE ( Stage[Stage Order] ),
    1, MEDIAN ( Fires[Hours Report to Dispatch] ),
    2, MEDIAN ( Fires[Hours Report to Arrival] ),
    3, MEDIAN ( Fires[Hours Report to Held] ),
    4, MEDIAN ( Fires[Hours Report to Under Control] ),
    5, MEDIAN ( Fires[Hours Report to Extinguished] )
)
```

**Median Time From Report to Stage**: The same median as readable text: minutes, hours or days. Returns text.

```dax
VAR h = [Median Hours From Report to Stage]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( h ), BLANK (),
        h < 1, FORMAT ( h * 60, "0" ) & " min",
        h < 48, FORMAT ( h, "0.0" ) & " h",
        FORMAT ( h / 24, "0.0" ) & " days"
    )
```

### Time intelligence

**Fires Prior Year**: Fires in the same period one year earlier. Format: `#,0`.

```dax
CALCULATE ( [Total Fires], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )
```

**Fires YoY %**: Change in fire count against the prior year; blank unless one year is selected. Format: `+0.0%;-0.0%;0.0%`.

```dax
IF ( HASONEVALUE ( 'Date'[Year] ), DIVIDE ( [Total Fires] - [Fires Prior Year], [Fires Prior Year] ) )
```

**Hectares Prior Year**: Area burned in the same period one year earlier. Format: `#,0`.

```dax
CALCULATE ( [Hectares Burned], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )
```

**Hectares YoY %**: Change in burned area against the prior year; blank unless one year is selected. Format: `+0%;-0%;0%`.

```dax
IF ( HASONEVALUE ( 'Date'[Year] ), DIVIDE ( [Hectares Burned] - [Hectares Prior Year], [Hectares Prior Year] ) )
```

**Fires Year to Date**: Fires from January 1 to the latest date in context. Format: `#,0`.

```dax
TOTALYTD ( [Total Fires], 'Date'[Date] )
```

**Fires 5-Year Rolling Avg**: Average fires per year over the five years ending in the current year (fewer at the start of the data). Format: `#,0`.

```dax
VAR LastDay = MAX ( 'Date'[Date] )
VAR Period = DATESINPERIOD ( 'Date'[Date], LastDay, -5, YEAR )
RETURN
    DIVIDE ( CALCULATE ( [Total Fires], Period ), CALCULATE ( DISTINCTCOUNT ( 'Date'[Year] ), Period ) )
```

**Hectares 5-Year Rolling Avg**: Average hectares per year over the five years ending in the current year. Format: `#,0`.

```dax
VAR LastDay = MAX ( 'Date'[Date] )
VAR Period = DATESINPERIOD ( 'Date'[Date], LastDay, -5, YEAR )
RETURN
    DIVIDE ( CALCULATE ( [Hectares Burned], Period ), CALCULATE ( DISTINCTCOUNT ( 'Date'[Year] ), Period ) )
```

**Fires to Date (Selected Years)**: Fires from January 1 through the week on the axis, averaged per year when several years are selected. Format: `#,0`.

```dax
VAR CurrentWeek = MAX ( 'Date'[Week of Year] )
VAR Years = CALCULATE ( DISTINCTCOUNT ( 'Date'[Year] ), REMOVEFILTERS ( 'Date'[Week of Year] ) )
RETURN
    DIVIDE (
        CALCULATE ( [Total Fires], 'Date'[Week of Year] <= CurrentWeek, REMOVEFILTERS ( 'Date'[Week of Year] ) ),
        Years
    )
```

**Fires to Date (2006-2025 Average)**: The 2006-2025 average of fires to date by the week on the axis; ignores the year slicer. Format: `#,0`.

```dax
VAR CurrentWeek = MAX ( 'Date'[Week of Year] )
VAR AllYears = CALCULATE ( DISTINCTCOUNT ( 'Date'[Year] ), REMOVEFILTERS ( 'Date' ) )
RETURN
    DIVIDE (
        CALCULATE ( [Total Fires], REMOVEFILTERS ( 'Date' ), 'Date'[Week of Year] <= CurrentWeek ),
        AllYears
    )
```

### Volume

**Total Fires**: Number of wildfires reported. Format: `#,0`.

```dax
COUNTROWS ( Fires )
```

**Hectares Burned**: Total final burned area. Format: `#,0`.

```dax
SUM ( Fires[Hectares] )
```

**Average Fire Size (ha)**: Mean final size; skewed by a few huge fires. Format: `#,0.0`.

```dax
DIVIDE ( [Hectares Burned], [Total Fires] )
```

**Median Fire Size (ha)**: The typical fire's final size. Format: `#,0.00`.

```dax
MEDIAN ( Fires[Hectares] )
```

**Largest Fire (ha)**: Final size of the largest fire in context. Format: `#,0`.

```dax
MAX ( Fires[Hectares] )
```

**Class E Fires**: Fires that grew past 200 ha. Format: `#,0`.

```dax
CALCULATE ( [Total Fires], 'Size Class'[Size Class] = "E" )
```

**% of Fires That Reach Class E**: Share of fires that grew past 200 ha. Format: `0.0%`.

```dax
DIVIDE ( [Class E Fires], [Total Fires] )
```

**% Area From Class E Fires**: Share of all burned area that came from fires over 200 ha. Format: `0.0%`.

```dax
DIVIDE ( CALCULATE ( [Hectares Burned], 'Size Class'[Size Class] = "E" ), [Hectares Burned] )
```

**Map Latitude**: Grid cell centre, for the scatter map. Format: `0.000`.

```dax
MIN ( Fires[Grid Latitude] )
```

**Map Longitude**: Grid cell centre, for the scatter map. Format: `0.000`.

```dax
MIN ( Fires[Grid Longitude] )
```
