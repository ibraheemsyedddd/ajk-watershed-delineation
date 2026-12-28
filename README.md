# AJK Watershed and River Network Delineation

**244 watersheds · 12,423 km² · Python, Google Earth Engine, ArcMap**

Mapping rivers and watersheds within the Azad Jammu and Kashmir boundary from elevation data.

![Watershed map of AJK](maps/ajk_watershed_map.png)

## Highlights

| River segments | Stream threshold | Rivers shown | Projection |
|---|---|---|---|
| 6,166 | 1 km² | Order 4 and above | UTM 43N |

## Method

DEM → depression breaching and filling → flow direction and accumulation → streams → watersheds → clip and merge → map layout

- **Watershed threshold:** 25 km²; polygons below 10 km² merged (3,875 reduced to 244)
- **Scripts:** [Python](ajk_watershed_final.py) · [Earth Engine](gee_dem.js)

## ArcMap version

Main drainage basins of 100 km² or more (11 basins), derived from an SRTM 30 m DEM using the Fill, Flow Direction, Flow Accumulation and Basin tools.

![Main drainage basins made in ArcMap](maps/ajk_basins_arcmap.jpg)

<details>
<summary><b>How to run</b></summary>

1. Put these in the same folder as the script: `Muzaffarabad_DEM_clipped.tif` and `Muzaffarabad_boundary.shp` with its companion files. Despite the names, they cover all of AJK.
2. `pip install -r requirements.txt`
3. `python ajk_watershed_final.py`

The results are saved in `output/`; the final watersheds are in `watersheds_clean.shp`. Input data is not included.

</details>

## Note

This is a preliminary delineation within the AJK boundary, so basins that extend beyond it are cut off. Results have not been field-validated.
