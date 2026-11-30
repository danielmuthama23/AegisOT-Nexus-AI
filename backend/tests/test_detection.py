from app.detection import detect, risk


def base_state(**changes):
    state = {
        "level_percent": 48,
        "pump_running": True,
        "float_state": "NORMAL",
        "dosing_seconds": 2,
        "chemical_concentration": 0.35,
    }
    state.update(changes)
    return state


def test_normal_state_has_no_detection():
    assert detect(base_state()) == []
    assert risk(base_state()) == 8


def test_sensor_mismatch_detection():
    state = base_state(level_percent=98, float_state="NORMAL")
    titles = [item[1] for item in detect(state)]
    assert "Water tower overfill risk" in titles
    assert "Water-level sensor inconsistency" in titles
    assert risk(state) >= 75


def test_dosing_anomaly_detection():
    state = base_state(dosing_seconds=200, chemical_concentration=1.25)
    titles = [item[1] for item in detect(state)]
    assert "Abnormal chemical dosing duration" in titles
    assert "Chemical concentration above demo threshold" in titles
    assert risk(state) >= 65


def test_reset_baseline_is_safe():
    state = base_state(level_percent=48, pump_running=True, float_state="NORMAL")
    assert detect(state) == []
