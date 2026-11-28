from .project import (
    calculate_distance,
    calculate_flight_time,
    calculate_battery,
    export_mission,
    main,
)


def test_calculate_distance():
    # x coordinate is 3, y coordinate is 4
    assert calculate_distance(3, 4) == 5.0


def test_calculate_flight_time():
    # distance is 100m, speed is 10m/s
    assert calculate_flight_time(100, 10) == 10.0


def test_calculate_battery():
    # Flight time is 10s, battery consumption rate is 100mAh/s
    assert calculate_battery(10, 100) == 1000.0


def test_main_round_trip_and_invalid_input(monkeypatch, tmp_path, capsys):
    answers = iter(["oops", "3", "4", "0", "inf", "1", "-1", "6", "1"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    monkeypatch.chdir(tmp_path)

    main()

    report = (tmp_path / "mission_log.txt").read_text()
    assert "Flight Time: 10s" in report
    assert "Required Battery: 10 mAh" in report
    assert "Mission Feasible: False" in report
    output = capsys.readouterr().out
    assert "Enter a valid number." in output
    assert "Enter a number greater than zero." in output
    assert "Enter a finite number." in output
    assert "Enter zero or a positive number." in output


def test_export_mission_uses_requested_path(tmp_path, capsys):
    path = tmp_path / "custom.txt"
    data = dict.fromkeys(
        ("x", "y", "distance", "speed", "flight_time", "consumption_rate",
         "required_battery", "battery_capacity"),
        0,
    )
    data["feasible"] = True

    export_mission(data, path)

    assert "Mission Feasible: True" in path.read_text()
    assert f"Mission saved to {path}" in capsys.readouterr().out
