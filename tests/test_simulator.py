"""Tests for the what-if link-closure simulator and its local HTTP API."""
from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request

import pytest

from tfl_dex import simulator, webui


def test_stepneygreen_whitechapel_matches_thesis_metric():
    r = simulator.simulate_link_closure(348, 10)  # order should not matter
    assert r["input"]["pair"] == [10, 348]
    assert r["baseline"]["efficiency"] == pytest.approx(0.12038432295950531, abs=1e-12)
    assert r["disrupted"]["efficiency"] == pytest.approx(0.1197983326207758, abs=1e-12)
    assert r["loss_pct"] == pytest.approx(0.48676632000216985, abs=1e-9)
    assert r["delta_efficiency"] == pytest.approx(
        r["disrupted"]["efficiency"] - r["baseline"]["efficiency"], abs=1e-15
    )
    assert r["delta_efficiency"] < 0
    assert r["baseline"]["n_components"] == 1 and r["disrupted"]["n_components"] == 1
    assert r["baseline"]["reachable_pairs"] == 67896
    assert r["disrupted"]["reachable_pairs"] == 67896
    assert r["disrupted"]["n_links"] == r["baseline"]["n_links"] - 1
    assert r["input"]["by_layer"][0]["layer_id"] == 1
    assert r["input"]["aggregated_weight_removed"] == 2


def test_removing_a_larger_aggregated_link_reduces_efficiency_more():
    small = simulator.simulate_link_closure(348, 10)
    # whitechapel (10) -- aldgateeast (9) is another Tube link; both are valid direct links.
    other = simulator.simulate_link_closure(10, 9)
    assert 0 < other["loss_pct"] < 100
    assert other["baseline"]["efficiency"] == small["baseline"]["efficiency"]
    assert other["disrupted"]["efficiency"] < small["baseline"]["efficiency"]


def test_station_options_carry_coordinates_and_direct_neighbors():
    options = simulator.station_options()
    assert len(options) == 369
    by_id = {o["id"]: o for o in options}
    for o in options:
        assert isinstance(o["lat"], float) and isinstance(o["lon"], float)
        assert o["id"] not in o["neighbors"]
        for n in o["neighbors"]:
            assert o["id"] in by_id[n]["neighbors"]
    assert by_id[348]["neighbors"] == [59, 10]
    assert by_id[10]["neighbors"] == [9, 36, 251, 348]
    # The browser may only offer B candidates from this list, so every listed
    # pair must be accepted by the simulation API.
    for n in by_id[348]["neighbors"]:
        result = simulator.simulate_link_closure(348, n)
        assert result["input"]["pair"] == sorted([348, n])


@pytest.mark.parametrize("a,b", [(1, 2), (348, 348), (99999, 10), ("x", 10), (None, 10)])
def test_invalid_inputs_raise_simulation_error(a, b):
    with pytest.raises(simulator.SimulationError):
        simulator.simulate_link_closure(a, b)


def test_report_is_self_contained_and_has_key_numbers():
    r = simulator.simulate_link_closure(348, 10)
    html = simulator.report_html(r)
    assert html.startswith("<!doctype html>")
    assert "stepneygreen" in html and "whitechapel" in html
    assert "0.120384" in html and "0.119798" in html and "0.4868%" in html
    assert "http://" not in html and "https://" not in html


def test_http_api_round_trip():
    server = webui.make_server(port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with urllib.request.urlopen(base + "/", timeout=5) as res:
            page = res.read().decode("utf-8")
            assert res.status == 200
            assert "STEPNEY" not in page  # station labels come from data, lowercase in JSON
            assert "stepneygreen" in page
            assert 'id="network-map"' in page and 'id="map-tip"' in page
            assert '"neighbors"' in page and '"lat"' in page and '"lon"' in page
        req = urllib.request.Request(
            base + "/api/simulate",
            data=json.dumps({"a": 348, "b": 10}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as res:
            payload = json.loads(res.read().decode("utf-8"))
            assert payload["loss_pct"] == pytest.approx(0.48676632000216985, abs=1e-9)
            assert payload["report_html"].startswith("<!doctype html>")
        bad = urllib.request.Request(
            base + "/api/simulate",
            data=json.dumps({"a": 1, "b": 2}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as info:
            urllib.request.urlopen(bad, timeout=5)
        assert info.value.code == 400
        body = json.loads(info.value.read().decode("utf-8"))
        assert "没有直接连接" in body["error"]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
