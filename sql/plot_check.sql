-- Copyright (c) 2026 Hendro Kuswantoro
-- Plot-level check: post-2020 loss inside each plot, split by screening class.
-- Input : plots(plot_id, geom) and post2020_loss(loss_class, geom), both EPSG:32748.
-- Output: plot_check, one row per plot with areas in hectares and a status.
CREATE INDEX IF NOT EXISTS plots_geom_idx ON plots USING gist (geom);
CREATE INDEX IF NOT EXISTS post2020_loss_geom_idx ON post2020_loss USING gist (geom);
ANALYZE plots;
ANALYZE post2020_loss;

DROP TABLE IF EXISTS plot_check;
CREATE TABLE plot_check AS
WITH overlap AS (
    SELECT p.plot_id,
           l.loss_class,
           sum(ST_Area(ST_Intersection(p.geom, l.geom))) / 10000 AS ha
    FROM plots p
    JOIN post2020_loss l ON ST_Intersects(p.geom, l.geom)
    WHERE ST_IsValid(p.geom)
    GROUP BY p.plot_id, l.loss_class
),
area AS (
    SELECT p.plot_id,
           ST_IsValid(p.geom) AS valid,
           ST_Area(p.geom) / 10000 AS plot_ha,
           coalesce(max(o.ha) FILTER (WHERE o.loss_class = 'candidate'), 0) AS candidate_ha,
           coalesce(max(o.ha) FILTER (WHERE o.loss_class = 'oil_palm'), 0) AS oil_palm_loss_ha,
           coalesce(max(o.ha) FILTER (WHERE o.loss_class = 'other'), 0) AS other_loss_ha
    FROM plots p
    LEFT JOIN overlap o USING (plot_id)
    GROUP BY p.plot_id, p.geom
)
SELECT plot_id,
       round(plot_ha::numeric, 2) AS plot_ha,
       round(candidate_ha::numeric, 2) AS candidate_ha,
       round(oil_palm_loss_ha::numeric, 2) AS oil_palm_loss_ha,
       round(other_loss_ha::numeric, 2) AS other_loss_ha,
       CASE
           WHEN NOT valid THEN 'fix geometry'
           WHEN candidate_ha > 0 THEN 'verify'
           WHEN oil_palm_loss_ha > 0 THEN 'likely replanting'
           WHEN other_loss_ha > 0 THEN 'loss outside baseline'
           ELSE 'no loss detected'
       END AS status
FROM area;
ALTER TABLE plot_check ADD PRIMARY KEY (plot_id);
