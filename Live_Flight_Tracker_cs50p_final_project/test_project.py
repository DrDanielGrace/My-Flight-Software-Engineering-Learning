import datetime
from unittest.mock import Mock

import pytest
import requests

from . import project
from .project import format_altitude, format_speed, parse_flights


def test_format_altitude():
    assert format_altitude(None) == "Unknown"
    assert format_altitude(731) == "2398 ft"
    assert format_altitude(10668) == "FL350"

def test_format_speed():
    assert format_speed(None) == "Unknown"
    assert format_speed(35) == "68 kts"
    assert format_speed(257) == "500 kts"

def test_parse_flights():
    fake_flights = [
        [None, "DAL1074", "United States", None, None, None, None, 10000, 12000, 250, 120],
        [None, None, "United States", None, None, None, False, None, False, None, None],
    ]

    result = parse_flights(fake_flights)
    assert result[0]["callsign"] == "DAL1074"
    assert result[0]["country"] == "United States"
    assert result[0]["altitude"] == "FL328" #10000 metres to feet to altitude
    assert result[0]["speed"] == "486 kts" #250 m/s to kts
    assert result[1] == dict(
        callsign="Unknown", country="United States", altitude="Unknown", speed="Unknown"
    )


def test_main_exports_live_data_safely(monkeypatch, tmp_path, capsys):
    geocoder, flights = Mock(), Mock()
    geocoder.json.return_value = [{"boundingbox": ["51", "52", "-1", "0"]}]
    flights.json.return_value = {
        "states": [[None, None, "United States", None, None, None, None, None, False, None]]
    }
    get = Mock(side_effect=[geocoder, flights, geocoder, flights])

    class FrozenDateTime(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            assert tz is datetime.timezone.utc
            return cls(2026, 5, 7, 12, 30, tzinfo=tz)

    monkeypatch.setattr(project.requests, "get", get)
    monkeypatch.setattr(project.datetime, "datetime", FrozenDateTime)
    monkeypatch.setattr("builtins.input", lambda prompt: "London/UK")
    monkeypatch.chdir(tmp_path)

    project.main()

    assert get.call_args_list[0].kwargs["params"]["q"] == "London/UK"
    assert get.call_args_list[1].kwargs["params"] == {
        "lamin": 51, "lamax": 52, "lomin": -1, "lomax": 0
    }
    assert all(call.kwargs["timeout"] == 10 for call in get.call_args_list)
    geocoder.raise_for_status.assert_called_once()
    flights.raise_for_status.assert_called_once()
    assert "Time: 12:30:00 UTC" in capsys.readouterr().out
    assert "Time: 12:30:00 UTC" in (tmp_path / "flights_London_UK.txt").read_text()
    csv_path = tmp_path / "flights_London_UK.csv"
    assert csv_path.read_text().splitlines()[1] == "Unknown,United States,Unknown,Unknown"
    csv_path.write_text("keep me")
    with pytest.raises(SystemExit, match="already exists"):
        project.main()
    assert csv_path.read_text() == "keep me"


def test_http_errors_are_not_reported_as_no_flights(monkeypatch):
    response = requests.Response()
    response.status_code = 429
    monkeypatch.setattr(project.requests, "get", Mock(return_value=response))
    with pytest.raises(SystemExit, match="OpenSky returned HTTP 429"):
        project.get_flights(51, 52, -1, 0)


@pytest.mark.parametrize(
    "payload, message",
    [
        ({}, "invalid flight response"),
        ({"states": [[]]}, "invalid flight response"),
        ({"states": None}, "No flights were reported"),
    ],
)
def test_opensky_response_validation(monkeypatch, payload, message):
    response = Mock()
    response.json.return_value = payload
    monkeypatch.setattr(project.requests, "get", Mock(return_value=response))
    with pytest.raises(SystemExit, match=message):
        project.get_flights(51, 52, -1, 0)


def test_geocoder_timeout(monkeypatch):
    monkeypatch.setattr(project.requests, "get", Mock(side_effect=requests.exceptions.Timeout))
    with pytest.raises(SystemExit, match="Nominatim request timed out"):
        project.get_coordinates("London")
