// AJK DEM, slope and hillshade (SRTM 30 m) - Google Earth Engine

// Boundary: geoBoundaries ADM2, point inside AJK
var pt = ee.Geometry.Point([73.47, 34.37]);
var roi = ee.FeatureCollection('WM/geoLab/geoBoundaries/600/ADM2')
            .filterBounds(pt);

print('Boundary features', roi.size());

var geom = roi.geometry();
Map.centerObject(geom, 8);

// DEM clipped to the boundary
var dem = ee.Image('USGS/SRTMGL1_003').select('elevation').clip(geom);
var slope = ee.Terrain.slope(dem);
var hillshade = ee.Terrain.hillshade(dem);

// Display
Map.addLayer(dem, {min: 500, max: 4000,
  palette: ['006600', 'ffff00', 'b8860b', 'ffffff']}, 'DEM');
Map.addLayer(hillshade, {}, 'Hillshade', false);
Map.addLayer(slope, {min: 0, max: 60}, 'Slope', false);
Map.addLayer(roi.style({color: 'red', fillColor: '00000000'}), {}, 'AJK boundary');

// Elevation stats
print('Elevation stats (m)', dem.reduceRegion({
  reducer: ee.Reducer.minMax().combine(ee.Reducer.mean(), '', true),
  geometry: geom, scale: 30, maxPixels: 1e10
}));

// Exports to Google Drive
Export.image.toDrive({
  image: dem, description: 'AJK_DEM', folder: 'GEE',
  region: geom, scale: 30, crs: 'EPSG:32643', maxPixels: 1e10
});
Export.image.toDrive({
  image: slope, description: 'AJK_Slope', folder: 'GEE',
  region: geom, scale: 30, crs: 'EPSG:32643', maxPixels: 1e10
});
Export.table.toDrive({
  collection: roi, description: 'AJK_boundary',
  folder: 'GEE', fileFormat: 'SHP'
});
