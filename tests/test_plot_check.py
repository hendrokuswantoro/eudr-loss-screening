# Copyright (c) 2026 Hendro Kuswantoro
import os
import pathlib

import pytest

psycopg = pytest.importorskip("psycopg")
SQL = pathlib.Path(__file__).parents[1] / "sql" / "plot_check.sql"
SQUARE = "POLYGON(({0} 0,{1} 0,{1} 100,{0} 100,{0} 0))"

pytestmark = pytest.mark.skipif("DATABASE_URL" not in os.environ, reason="needs a PostGIS database")


def test_status_and_area_per_plot():
    with psycopg.connect(os.environ["DATABASE_URL"]) as db:
        db.execute("CREATE EXTENSION IF NOT EXISTS postgis")
        db.execute("CREATE SCHEMA plot_test")
        db.execute("SET LOCAL search_path TO plot_test, public")
        db.execute("CREATE TABLE plots (plot_id int, geom geometry)")
        db.execute("CREATE TABLE post2020_loss (loss_class text, geom geometry)")
        bow_tie = "POLYGON((900 0,1000 100,1000 0,900 100,900 0))"
        plots = [SQUARE.format(x, x + 100) for x in (0, 200, 400, 600)] + [bow_tie]
        loss = [("candidate", SQUARE.format(50, 100)), ("oil_palm", SQUARE.format(0, 25)),
                ("oil_palm", SQUARE.format(200, 300)), ("other", SQUARE.format(400, 410))]
        for i, wkt in enumerate(plots, 1):
            db.execute("INSERT INTO plots VALUES (%s, ST_GeomFromText(%s, 32748))", (i, wkt))
        for kind, wkt in loss:
            db.execute("INSERT INTO post2020_loss VALUES (%s, ST_GeomFromText(%s, 32748))", (kind, wkt))
        db.execute(SQL.read_text())
        rows = db.execute("SELECT status, candidate_ha, oil_palm_loss_ha FROM plot_check ORDER BY plot_id").fetchall()
        db.rollback()
    assert [r[0] for r in rows] == ["verify", "likely replanting", "loss outside baseline", "no loss detected",
                                    "fix geometry"]
    assert float(rows[0][1]) == 0.5 and float(rows[0][2]) == 0.25
