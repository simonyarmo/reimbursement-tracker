import pytest
from PyQt6.QtCore import Qt
import constants
import db
from ui.tab_settings import TabSettings


def test_spinboxes_show_defaults_on_first_run(qtbot, tmp_db):
    widget = TabSettings(tmp_db)
    qtbot.addWidget(widget)
    assert widget.mileage_spin.value() == pytest.approx(constants.MILEAGE_RATE)
    assert widget.breakfast_spin.value() == pytest.approx(constants.MEAL_RATES["breakfast"])
    assert widget.lunch_spin.value() == pytest.approx(constants.MEAL_RATES["lunch"])
    assert widget.dinner_spin.value() == pytest.approx(constants.MEAL_RATES["dinner"])
    assert widget.incidentals_spin.value() == pytest.approx(constants.MEAL_RATES["incidentals"])


def test_spinboxes_populated_from_saved_settings(qtbot, tmp_db):
    db.save_settings({
        "mileage_rate": 0.75, "breakfast": 25.0,
        "lunch": 27.0, "dinner": 38.0, "incidentals": 6.0,
    }, tmp_db)
    widget = TabSettings(tmp_db)
    qtbot.addWidget(widget)
    assert widget.mileage_spin.value() == pytest.approx(0.75)
    assert widget.dinner_spin.value() == pytest.approx(38.0)


def test_save_button_persists_to_db(qtbot, tmp_db):
    widget = TabSettings(tmp_db)
    qtbot.addWidget(widget)
    widget.mileage_spin.setValue(0.85)
    widget.dinner_spin.setValue(40.0)
    qtbot.mouseClick(widget._save_btn, Qt.MouseButton.LeftButton)
    saved = db.get_settings(tmp_db)
    assert saved["mileage_rate"] == pytest.approx(0.85)
    assert saved["dinner"] == pytest.approx(40.0)


def test_save_emits_settings_changed(qtbot, tmp_db):
    widget = TabSettings(tmp_db)
    qtbot.addWidget(widget)
    widget.mileage_spin.setValue(0.72)
    widget.breakfast_spin.setValue(21.0)
    received = []
    widget.settings_changed.connect(lambda m, r: received.append((m, r)))
    qtbot.mouseClick(widget._save_btn, Qt.MouseButton.LeftButton)
    assert len(received) == 1
    mileage_rate, meal_rates = received[0]
    assert mileage_rate == pytest.approx(0.72)
    assert meal_rates["breakfast"] == pytest.approx(21.0)
    assert "mileage_rate" not in meal_rates


def test_reset_to_defaults_restores_spinbox_values(qtbot, tmp_db):
    db.save_settings({
        "mileage_rate": 0.99, "breakfast": 50.0,
        "lunch": 55.0, "dinner": 66.0, "incidentals": 9.0,
    }, tmp_db)
    widget = TabSettings(tmp_db)
    qtbot.addWidget(widget)
    qtbot.mouseClick(widget._reset_btn, Qt.MouseButton.LeftButton)
    assert widget.mileage_spin.value() == pytest.approx(constants.MILEAGE_RATE)
    assert widget.breakfast_spin.value() == pytest.approx(constants.MEAL_RATES["breakfast"])


def test_reset_does_not_write_to_db(qtbot, tmp_db):
    db.save_settings({
        "mileage_rate": 0.99, "breakfast": 50.0,
        "lunch": 55.0, "dinner": 66.0, "incidentals": 9.0,
    }, tmp_db)
    widget = TabSettings(tmp_db)
    qtbot.addWidget(widget)
    qtbot.mouseClick(widget._reset_btn, Qt.MouseButton.LeftButton)
    saved = db.get_settings(tmp_db)
    assert saved["mileage_rate"] == pytest.approx(0.99)
