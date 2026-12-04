import pandas as pd
import plotly.graph_objects as go
import pytest
from apps.components import (
    OSM_ATTRIBUTION,
    line_coordinates,
    network_figure,
    prepare_network,
    show_network,
)
from apps.corridors import CORRIDOR_SHARE, ranked_corridors, ranked_scope, top_three_share
from apps.research import delay_change_label, eligible_bypass, eligible_demand, format_rate


@pytest.fixture
def roads():
    return pd.DataFrame(
        [
            {
                "u": 1,
                "v": 2,
                "key": 0,
                "name": "Early road",
                "geometry_wkt": "LINESTRING (-63.1 18.0, -63.11 18.02)",
            },
            {
                "u": 1,
                "v": 2,
                "key": 1,
                "name": "Second & parallel",
                "geometry_wkt": "LINESTRING (-63.04 18.10, -63.05 18.11, -63.06 18.12)",
            },
        ]
    )


def test_road_extent_and_exact_edge_keys_are_shared_by_renderers(roads):
    ranked = pd.DataFrame([{"u": 1, "v": 2, "key": 1, "delay": 5.5, "v_c": 1.7}])
    prepared = prepare_network(roads, ranked)
    assert prepared.extent == (-63.11, 18.0, -63.04, 18.12)
    assert prepared.bottlenecks[0].coordinates == prepared.roads[1].coordinates
    assert "Second &amp; parallel" in prepared.bottlenecks[0].label
    assert "5.5 veh-h per model hour" in prepared.bottlenecks[0].label
    local = network_figure(prepared)
    gl = network_figure(prepared, "MapLibre")
    assert all(trace.type == "scatter" for trace in local.data)
    assert all(trace.type == "scattermap" for trace in gl.data)
    assert gl.layout.map.style == "white-bg"
    assert gl.layout.map.center.lat == pytest.approx(18.06)
    assert gl.layout.map.center.lon == pytest.approx(-63.075)
    assert local.layout.xaxis.range[0] < -63.11 < -63.04 < local.layout.xaxis.range[1]
    assert local.layout.yaxis.range[0] < 18.0 < 18.12 < local.layout.yaxis.range[1]
    for svg, maplibre in zip(local.data, gl.data, strict=True):
        assert svg.x == maplibre.lon and svg.y == maplibre.lat
        assert svg.text == maplibre.text


def test_connector_labels_align_at_every_vertex_and_never_fill_with_zero(roads):
    connectors = pd.DataFrame(
        [
            {
                "scenario_id": "a",
                "name": "First <concept>",
                "length": 42,
                "geometry_wkt": "LINESTRING (-63 18, -63.1 18.1)",
            },
            {
                "scenario_id": "b",
                "name": "Second & road",
                "geometry_wkt": "LINESTRING (-62.9 18, -63 18.1, -63.2 18.2)",
            },
        ]
    )
    geometry = prepare_network(roads, connectors=connectors)
    assert geometry.extent == (-63.2, 18.0, -62.9, 18.2)
    trace = network_figure(geometry).data[-1]
    assert len(trace.x) == len(trace.y) == len(trace.text) == 7
    assert (
        trace.text[0]
        == trace.text[1]
        == "First &lt;concept&gt;<br>Schematic straight-line distance: 42 m"
    )
    assert trace.text[2] is trace.text[6] is None
    assert trace.text[3:6] == ("Second &amp; road",) * 3
    assert trace.line.dash == "dash"


@pytest.mark.parametrize(
    "invalid",
    [
        None,
        "",
        "broken",
        "POINT (-63 18)",
        "LINESTRING EMPTY",
        "LINESTRING (18 -100, 19 -101)",
        "LINESTRING Z (-63 18 1, -63.1 18 2)",
    ],
)
def test_invalid_and_missing_geometry_has_diagnostic(roads, invalid):
    malformed = roads.iloc[[0]].assign(geometry_wkt=invalid)
    geometry = prepare_network(malformed)
    assert not geometry.roads
    assert geometry.extent is None
    assert len(geometry.issues) == 1 and "Road (1, 2, 0)" in geometry.issues[0]
    assert not network_figure(geometry).data


def test_rejects_unsupported_crs_and_keeps_valid_roads_when_overlay_is_missing(roads):
    assert prepare_network(roads, crs="EPSG:3857").issues == (
        "Unsupported presentation CRS EPSG:3857",
    )
    missing = pd.DataFrame([{"u": 2, "v": 1, "key": 1, "delay": 10, "v_c": 1.5}])
    prepared = prepare_network(roads, missing)
    assert len(prepared.roads) == 2 and not prepared.bottlenecks and len(prepared.issues) == 1
    assert prepare_network(pd.DataFrame()).extent is None


def test_map_presentation_keeps_attribution_with_the_chart(roads, monkeypatch):
    from apps import components

    captions: list[str] = []
    figures: list[go.Figure] = []
    monkeypatch.setattr(components.st, "radio", lambda *args, **kwargs: "Local map")
    monkeypatch.setattr(components.st, "caption", captions.append)
    monkeypatch.setattr(components.st, "plotly_chart", lambda fig, **kwargs: figures.append(fig))
    show_network(roads, crs="EPSG:4326", context="test")
    assert figures[0].data[0].type == "scatter"
    assert captions[-1] == OSM_ATTRIBUTION
    assert "openstreetmap.org/copyright" in OSM_ATTRIBUTION


def test_exact_wkt_cache_does_not_reuse_changed_geometry(roads):
    line_coordinates.cache_clear()
    original = prepare_network(roads)
    prepare_network(roads)
    assert line_coordinates.cache_info().hits == 2
    changed = roads.copy()
    changed.loc[0, "geometry_wkt"] = "LINESTRING (-63.2 18, -63.1 18.1)"
    assert prepare_network(changed).roads[0].coordinates != original.roads[0].coordinates
    changed.loc[0, "geometry_wkt"] = "malformed"
    assert len(prepare_network(changed).issues) == 1


def test_ranked_sample_preserves_network_denominator_and_zero_is_unavailable(roads):
    ranked = pd.DataFrame(
        [
            {"u": 1, "v": 2, "key": 0, "delay": 5.0, "v_c": 1.3},
            {"u": 1, "v": 2, "key": 1, "delay": 15.0, "v_c": 1.7},
        ]
    )
    _, corridors = ranked_corridors(ranked, roads, 100)
    assert corridors[CORRIDOR_SHARE].to_list() == [15, 5]
    assert top_three_share(corridors) == 20
    assert "2 stored ranked segments" in ranked_scope(len(ranked))
    assert top_three_share(ranked_corridors(ranked, roads, 0)[1]) is None


def test_non_comparable_or_missing_values_do_not_create_benefits():
    rows = pd.DataFrame(
        {
            "comparison_status": [
                "non_comparable_unserved",
                "comparable",
                "comparable_with_demand_change",
            ],
            "avg_delay_min": [0, None, 2],
            "improve_delay_pct": [90, None, 50],
        }
    )
    assert eligible_bypass(rows).empty
    assert list(eligible_demand(rows).index) == [2]
    assert delay_change_label(None) == "Unavailable"
    assert delay_change_label(-12.3) == "12.3% higher"
    assert delay_change_label(2.5) == "2.5% lower"
    assert delay_change_label(0) == "No change at shown precision"
    assert format_rate(0.004) == "<0.01"
    assert format_rate(196.4836) == "196.48"
