# Library Walkability in Philadelphia

![Map of 15-minute walking areas around Philadelphia's open libraries, with temporarily closed branches marked](map%20output/Philly%20Library%20Walkability%20Map.png)

## Background

Philadelphia's glowing reputation as a walkable city is due in part to its pre-war design. Specifically, its grid system and narrow streets are hard to find in other areas of the country. But what good is walkability if there are no desirable destinations to walk to?

## Research Question

This spatial analysis looks more closely at Philadelphia's walkability through access to its libraries. Libraries are a vital city resource and are meant to be accessible to everyone, so I set out to answer: **What percentage of Philadelphia's residents live within a 15-minute walk of a library?**

## Findings

**Nearly 1 in 3 Philadelphians live more than a 15-minute walk from an open Free Library of Philadelphia location.**

| Residents | Population (estimate) | Share |
| --- | --- | --- |
| Within a 15-minute walk | 1,085,000 | 68% |
| More than a 15-minute walk | 518,000 | 32% |
| Total (2020 Census) | 1,604,000 | 100% |

Some of the largest gaps are in the Far Northeast and around three branches temporarily closed for renovation as of December 2026. Reopening those branches would put about 67,000 more residents within a 15-minute walk of a library, lowering the share without access from 32% to 28%.

## Data Sources

- **Library locations:** City of Philadelphia library data from February 2013, downloaded from PASDA, checked against [freelibrary.org](https://libwww.freelibrary.org/locations/) in December 2026
- **Population:** U.S. Census Bureau, 2020 Decennial Census, table P1, by census tract
- **Boundaries:** 2020 census tracts for Philadelphia
- **Walking areas:** [openrouteservice](https://openrouteservice.org/), using map data © OpenStreetMap contributors

## Method

1. **Cleaned the library list.** The 2013 file has 57 records. I removed 7 to get the 50 locations open as of December 2026:
   - 3 operations sites (an IT annex, a warehouse and a processing facility)
   - 3 libraries closed for renovation (McPherson Square, Falls of Schuylkill and Cecil B. Moore)
   - 1 specialized service (Library of Accessible Media for Pennsylvanians)
2. **Updated and geocoded addresses.** I corrected outdated or badly formatted addresses, then used geopy (Nominatim) to get each location's latitude and longitude.
3. **Calculated walking areas.** For each location, I calculated a 15-minute isochrone: the area from which someone can walk to that library in 15 minutes or less, following the street network. I used openrouteservice's walking profile (about 5 km/h, or 3.1 mph) and then merged the 50 areas into one.
4. **Estimated population.** I overlaid the walking areas on census tracts. Where only part of a tract fell inside, I counted the same share of its population (for example, 40% of the area counts as 40% of the residents). Everyone not counted inside is more than a 15-minute walk away.
5. **Estimated the effect of reopening.** I calculated walking areas for the three closed branches, combined them with the open areas and repeated the population estimate. The 67,000 counts only residents not already within 15 minutes of an open location.

## Tools

- **Python:** data cleaning, geocoding, walking areas and population estimates
- **QGIS:** mapping

## Limitations

- **Walking speed:** The analysis assumes about 3.1 mph. Someone walking more slowly, such as a person pushing a stroller, covers less ground in 15 minutes. For slower walkers, the share without access would be higher than 32%.
- **Walk quality:** Walk time is not the only factor in a pedestrian's trip. A 10-minute walk along a highway or across a busy multilane intersection may not be a pleasant one.
- **Population estimates:** The method assumes residents are spread evenly across each tract, including any parks, water or industrial land. The true figures could be higher or lower.
- **Point in time:** Open and closed status reflects December 2026. The results will change as the three branches reopen.
- **City libraries only:** Libraries outside Philadelphia were not included, even if one is closer for some residents.

## Next Steps
 
- Improve the map with interactive features and mark places where nobody lives, such as rivers and airports
- Consider adding a population density layer
- Analyze how far people live from a rapid transit stop

## Reproducibility

**Requirements:** Python with `pandas`, `geopy`, `geopandas` and `requests`, a free openrouteservice API key, and QGIS.

**Files**

| File | Folder | Role |
| --- | --- | --- |
| `library walkability.py` | `script` | Data cleaning and analysis |
| `PhiladelphiaLibraries201302.csv` | `data` | Input |
| `tract_population.csv` | `data` | Input |
| `census_tracts_2020.geojson` | `QGIS layers` | Input |
| `philly_libraries_clean.csv` | `data` | Output |
| `walk_areas_open.geojson` | `QGIS layers` | Output |

The script expects the repository at `Documents/GIS/library_walkability` in your home folder. If yours is elsewhere, change `repo` near the top of the script.

**Steps**

1. Clean and geocode the library list.
2. Request walking areas from `https://api.heigit.org/openrouteservice/v2/isochrones/foot-walking` (900 seconds, `location_type: destination`).
3. Calculate the population estimate in EPSG:2272. The tract file's coordinates are in EPSG:2272 even though it is labeled EPSG:4326, so set the CRS before using it.
4. Add the three closed branches and recalculate to estimate the effect of reopening.
5. Map the results in QGIS.

Results may differ slightly if rerun, since OpenStreetMap and geocoding data change over time.
