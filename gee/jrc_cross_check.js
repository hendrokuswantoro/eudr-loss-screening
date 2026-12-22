// Copyright (c) 2026 Hendro Kuswantoro
// Cross-check: post-2020 Hansen loss inside the JRC 2020 forest map (built for EUDR context).
// Input : no upload needed; the study area is a bounding box in WGS84.
// Data  : JRC/GFC2020/V4 (10 m, Map = 1 forest) and UMD/hansen/global_forest_change_2025_v1_13 (30 m).
// CRS   : areas computed at 30 m in EPSG:32748.
var aoi = ee.Geometry.Rectangle([104.60, -4.10, 105.08, -3.63], 'EPSG:4326', false);
var forest2020 = ee.Image('JRC/GFC2020/V4').select('Map').unmask(0).eq(1);
var lossYear = ee.Image('UMD/hansen/global_forest_change_2025_v1_13').select('lossyear').unmask(0);
var loss = lossYear.gt(20);

var areas = ee.Image.pixelArea().divide(10000);
var stats = areas.updateMask(loss).rename('all_loss_ha')
  .addBands(areas.updateMask(forest2020).rename('jrc_forest_2020_ha'))
  .addBands(areas.updateMask(loss.and(forest2020)).rename('loss_in_jrc_forest_ha'))
  .reduceRegion({reducer: ee.Reducer.sum(), geometry: aoi, scale: 30, crs: 'EPSG:32748', maxPixels: 1e9});

print('Area (ha)', stats);
Map.centerObject(aoi, 11);
Map.addLayer(forest2020.selfMask(), {palette: ['#4d9221']}, 'JRC forest 2020');
Map.addLayer(loss.and(forest2020).selfMask(), {palette: ['#b3261e']}, 'Post-2020 loss in JRC forest');
