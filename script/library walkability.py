# pip install pandas geopy geopandas requests
from pathlib import Path

import pandas as pd
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

# Folders
repo = Path.home() / "Documents/GIS/library_walkability"
data_dir = repo / "data"
layers_dir = repo / "QGIS layers"

# Load
data = pd.read_csv(data_dir / "PhiladelphiaLibraries201302.csv")

# Drop non-public operations sites
drop = [
    "Central Library IT - 19th Street Annex",
    "Central Library Warehouse - 20th Street Annex",
    "Library Processing Facility",
]
data = data[~data['ASSET_NAME'].isin(drop)].copy()

# Fix outdated or badly formatted addresses
updates = {
    "Library Branch - Holmesburg": "7810 Frankford Ave",
    "Library For Blind/Physically Handicapped": "1500 Spring Garden St",
    "Library Branch - Walnut Street West": "201 S 40th St",
    "Regional Library Northeast": "2228 Cottman Ave",
    "Library Branch - Fumo/Ritner Children's": "2437 S Broad St",
    "Library Branch - West Oak Lane": "2000 East Washington Lane",
    "Library Branch - Oak Lane": "6614 N 12th St",
    "Library Branch - Welsh Road": "9233 Roosevelt Blvd",
    "Library Branch - Widener": "2808 W Lehigh Ave",
    "Library Branch - David Cohen Ogontz": "6017 Ogontz Ave",
    "Library Branch - Greater Olney": "5501 N 5th St",
    "Library Branch - Cecil B. Moore": "2320 Cecil B Moore Ave",
}
data['ASSET_ADDR'] = data['ASSET_NAME'].map(updates).fillna(data['ASSET_ADDR'])

# Flag renovation closures
closed = [
    "Library Branch - Mcpherson Square",
    "Library Branch - Falls Of Schuylkill",
    "Library Branch - Cecil B. Moore",
]
data['is_open'] = ~data['ASSET_NAME'].isin(closed)

# Build full address
data['Address'] = data['ASSET_ADDR'] + ", Philadelphia, PA"

# Geocode (about a minute)
geolocator = Nominatim(user_agent="my_geocoder", timeout=10)
geocode = RateLimiter(
    geolocator.geocode,
    min_delay_seconds=1,
    swallow_exceptions=True
)
locations = data['Address'].apply(geocode)
data['lat'] = locations.apply(lambda loc: loc.latitude if loc else None)
data['lon'] = locations.apply(lambda loc: loc.longitude if loc else None)

# Check and save
print(len(data))  # should be 54
print(data.loc[data['lat'].isna(), ['ASSET_NAME', 'Address']])
data.to_csv(data_dir / "philly_libraries_clean.csv", index=False)

## Calculating Populations
from getpass import getpass

import geopandas as gpd
import requests


# Open libraries only, without the specialized LAMP service
libs = pd.read_csv(data_dir / "philly_libraries_clean.csv")
libs = libs[libs["is_open"] & (libs["ASSET_NAME"] != "Library For Blind/Physically Handicapped")]
assert libs[["lat", "lon"]].notna().all().all(), "Some libraries are missing coordinates"

# 15 minute walking areas, 5 libraries per request
key = getpass("OpenRouteService API key: ")
points = libs[["lon", "lat"]].values.tolist()
features = []
for i in range(0, len(points), 5):
    response = requests.post(
        "https://api.heigit.org/openrouteservice/v2/isochrones/foot-walking",
        headers={"Authorization": key},
        json={"locations": points[i:i + 5], "range": [900], "location_type": "destination"},
        timeout=60,
    )
    response.raise_for_status()
    features += response.json()["features"]

walk = gpd.GeoDataFrame.from_features(features, crs=4326).to_crs(2272)
walk = gpd.GeoDataFrame(geometry=[walk.union_all()], crs=2272)

# Tracts: coordinates are in feet, so override the 4326 label
tracts = gpd.read_file(layers_dir / "census_tracts_2020.geojson").set_crs(2272, allow_override=True)

# Population (row 2 of the Census file is a second header)
pop = pd.read_csv(data_dir / "tract_population.csv", skiprows=[1], dtype=str)
pop["geoid"] = pop["GEO_ID"].str[-11:]
pop["population"] = pop["P1_001N"].astype(int)

tracts = tracts.merge(pop[["geoid", "population"]], on="geoid", how="left")
assert tracts["population"].notna().all(), "Some tracts have no population match"

# Area-weighted population inside the walk areas
tracts["full_area"] = tracts.area
inside = gpd.overlay(tracts, walk, how="intersection")
pop_inside = (inside["population"] * inside.area / inside["full_area"]).sum()
total = tracts["population"].sum()

print(f"Total population: {total:,.0f}")
print(f"Outside a 15 minute walk: {total - pop_inside:,.0f} ({1 - pop_inside / total:.1%})")

# Save so your map matches the number
walk.to_crs(4326).to_file(layers_dir / "walk_areas_open.geojson", driver="GeoJSON")


## Calculating population within walking distance of closed branches
closed_names = [
    "Library Branch - Mcpherson Square",
    "Library Branch - Falls Of Schuylkill",
    "Library Branch - Cecil B. Moore",
]
closed = pd.read_csv(data_dir / "philly_libraries_clean.csv")
closed = closed[closed["ASSET_NAME"].isin(closed_names)]
assert len(closed) == 3 and closed[["lat", "lon"]].notna().all().all()

response = requests.post(
    "https://api.heigit.org/openrouteservice/v2/isochrones/foot-walking",
    headers={"Authorization": key},
    json={"locations": closed[["lon", "lat"]].values.tolist(),
          "range": [900], "location_type": "destination"},
    timeout=60,
)
response.raise_for_status()
closed_walk = gpd.GeoDataFrame.from_features(response.json()["features"], crs=4326).to_crs(2272)

combined = gpd.GeoDataFrame(
    geometry=[walk.union_all().union(closed_walk.union_all())], crs=2272
)
inside_all = gpd.overlay(tracts, combined, how="intersection")
pop_all = (inside_all["population"] * inside_all.area / inside_all["full_area"]).sum()

print(f"Would gain access: {pop_all - pop_inside:,.0f} ({(pop_all - pop_inside) / total:.1%} of residents)")
print(f"Within a 15 minute walk: {pop_all:,.0f} ({pop_all / total:.1%})")
print(f"Still outside: {total - pop_all:,.0f} ({1 - pop_all / total:.1%})")
