# AJK Watershed and River Network Delineation

A GIS and terrain-analysis workflow for delineating watersheds and extracting river networks within the Azad Jammu and Kashmir (AJK) study boundary.

**Tools:** Python, WhiteboxTools, Rasterio, GeoPandas, Google Earth Engine and ArcMap  
**Coordinate reference system used for processing:** WGS 84 / UTM zone 43N (EPSG:32643)

![Watershed map of AJK](maps/ajk_watershed_map.png)

## Project overview

The workflow uses a digital elevation model (DEM) and an AJK boundary to derive drainage features. The Python script prepares the DEM in a projected coordinate system, runs hydrological terrain-processing tools, converts raster outputs to vector features, clips results to the study boundary and merges small watershed polygons.

A separate Google Earth Engine script loads the SRTM elevation dataset and creates DEM, slope and hillshade layers for visualisation and export.

## Repository contents

| File or folder | Purpose |
|---|---|
| `ajk_watershed_final.py` | Python workflow for DEM preparation, hydrological processing, river extraction and watershed polygon creation |
| `gee_dem.js` | Google Earth Engine script for SRTM DEM, slope, hillshade and boundary export |
| `requirements.txt` | Python package dependencies |
| `maps/` | Map outputs included with this project |

## Methodology

1. Reproject the DEM to EPSG:32643.
2. Condition the elevation surface using WhiteboxTools depression breaching.
3. Derive D8 flow direction and flow accumulation.
4. Extract streams using an area-based accumulation threshold.
5. Calculate Strahler stream order and convert the stream network to vector format.
6. Derive subbasins and basin rasters.
7. Convert watershed regions to polygons, clip them to the AJK boundary and calculate areas.
8. Merge neighbouring watershed polygons smaller than the configured minimum area.

The thresholds are configurable near the top of the Python script:

- `RIVER_KM2 = 1.0`
- `WATERSHED_KM2 = 25.0`
- `MIN_KM2 = 10.0`

Changing these values changes the level of stream detail and the size/number of watershed polygons.

## Data sources and inputs

- **Elevation:** SRTM 1 Arc-Second Global (approximately 30 m), accessed in the Earth Engine script as `USGS/SRTMGL1_003`.
- **Boundary:** geoBoundaries ADM2 feature collection, filtered using a point within the AJK study area.

The Python script expects these local input files beside the script:

- `Muzaffarabad_DEM_clipped.tif`
- `Muzaffarabad_boundary.shp` and its companion shapefile files

Despite the historical filenames, the inputs must cover the intended full AJK study area if the full-AJK outputs are expected. The input rasters and shapefile are not included in this repository.

## Run the Python workflow

1. Install Python and the required geospatial dependencies.
2. Download or prepare the DEM and boundary inputs described above.
3. Place the input files in the same folder as `ajk_watershed_final.py`.
4. Install dependencies:

```bash
pip install -r requirements.txt
```

5. Run:

```bash
python ajk_watershed_final.py
```

Generated rasters and vector outputs are written to the `output/` directory. The final merged watershed layer is `watersheds_clean.shp`.

## Map outputs

### Main drainage basins (ArcMap)

![Main drainage basins made in ArcMap](maps/ajk_basins_arcmap.jpg)

## Limitations and interpretation

- The analysis is clipped to the supplied AJK boundary. Catchments that extend beyond that boundary are truncated.
- The results are terrain-model-derived and have not been field-validated.
- Output counts and areas depend on the exact input DEM, boundary, software versions and threshold settings. Re-run the workflow to reproduce results for your own inputs.
- The input DEM and boundary data are not bundled here, so the workflow is not immediately runnable after cloning without supplying those files.

## Notes

This repository documents a student geospatial project and its current workflow. It should be treated as a preliminary terrain-analysis result, not as a field-verified hydrographic dataset.
