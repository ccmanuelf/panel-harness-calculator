"""Known answers on the made-up example in examples/, each worked out by hand in the comment beside it.

The example has five wires rows (6 wires) in two groups: see examples/example-wire-list.csv.
"""

import math
from pathlib import Path

import pytest

from app.engine.calc import MissingSetting, calculate, efficiency, legal_max_hours, ramp_table
from app.engine.wirelist import WireListError, parse_text
from app.settings_store import seed_settings

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "example-wire-list.csv"


def rows():
    return parse_text(EXAMPLE.read_text())


def settings(**methods):
    s = seed_settings()
    s["method_by_product"]["value"].update(methods)
    return s


@pytest.fixture(scope="module")
def formboard():
    return calculate(rows(), settings(standard="formboard"), product_type="standard", demand=4, plan_year=2027,
                     labeling="customer_file", cutting="manual", estimated_elevations=2,
                     headcount={"Engineering": 1, "Formboard area": 1, "Panel area": 1})


@pytest.fixture(scope="module")
def point_to_point():
    return calculate(rows(), settings(back="point_to_point"), product_type="back", demand=4, plan_year=2026,
                     labeling="hand_file", cutting="automatic")


def test_drivers_are_counted_by_the_corrected_rules(formboard):
    d = {k: v["value"] for k, v in formboard["drivers"].items()}
    assert d["wires"] == 6  # 2 + 1 + 1 + 1 + 1
    assert d["bundles"] == 2  # G1, G2
    assert d["sub_bundles"] == 4  # (G1, K1), (G1, K2), (G2, JUMPER), (G2, GND)
    assert d["jumpers"] == 1 and d["grounds"] == 1
    assert d["elevations"] == 2 and formboard["drivers"]["elevations"]["source"] == "estimated count"
    assert d["terminations"] == 12  # 2 ends × 6 wires
    assert d["cable_ft"] == pytest.approx(23.5)  # 2×4 + 6 + 6 + 0.5 + 3
    assert d["ties"] == 62  # ceil(6×12/3) + ceil(6×12/3) + ceil(0.5×12/3) + ceil(3×12/3) = 24 + 24 + 2 + 12
    assert d["devices"] == 3  # TB1, K1, K2


def test_formboard_minutes_by_stage(formboard):
    m = formboard["minutes_by_stage"]
    # Engineering: 77.07 standard minutes × 1.15 allowance.
    assert m["engineering"] == pytest.approx(88.6305)
    # Assembly: 65.18 × 1.15, plus inspection 5 % of 65.18 = 3.259, × 1.15 = 3.74785.
    assert m["assembly"] == pytest.approx(78.70485, abs=1e-5)
    # Mounting: weighed 1 % of 68.439 = 0.68439; four lines 43.84; inspection 5 % of (68.439 + 43.84);
    # each × 1.15: 0.787049 + 50.416 + 6.4560425.
    assert m["mounting"] == pytest.approx(57.659091)
    assert m["prep_pack"] == 0
    assert formboard["total_minutes"] == pytest.approx(224.994441, abs=1e-6)  # the spec's tolerance
    assert formboard["total_hours"] == pytest.approx(224.994441 / 60)
    assert formboard["total_cost"] == pytest.approx(224.994441 / 60 * 12)


def test_allowance_is_applied_once_on_percent_lines(formboard):
    line = next(x for x in formboard["lines"] if x["step_id"] == "visual_inspection")
    assert line["count"] == pytest.approx(65.18)  # minutes before allowance, not 74.957 after it
    assert line["minutes"] == pytest.approx(65.18 * 0.05 * 1.15)


def test_capacity_names_the_limiting_area(formboard):
    areas = {a["area"]: a for a in formboard["areas"]}
    fb = areas["Formboard area"]
    assert fb["hours_per_week"] == 46  # legal maximum for 2027
    assert fb["hours_per_unit"] == pytest.approx(78.70485 / 60 / 0.85)
    assert fb["units_per_week"] == pytest.approx(46 / (78.70485 / 60 / 0.85), abs=1e-9)  # 29.81
    assert fb["units_per_hour"] == pytest.approx(1 / (78.70485 / 60 / 0.85))
    assert fb["headcount_needed"] == 0.2  # 4 × 1.5432 / 46 = 0.134, rounded up to one decimal
    assert areas["Engineering"]["efficiency"] == 1.0  # no target efficiency on engineering
    assert formboard["limit_area"] == "Formboard area"


def test_ramp_divides_shop_hours_by_the_week_efficiency(formboard):
    week1 = formboard["ramp"][0]
    assert week1["efficiency"] == pytest.approx(0.17)  # linear: 0.85 × 1/5
    assert week1["areas"]["Formboard area"]["hours_per_unit"] == pytest.approx(78.70485 / 60 / 0.17)
    assert week1["areas"]["Engineering"]["hours_per_unit"] == pytest.approx(88.6305 / 60)


def test_material_by_gauge_and_terminal_code(formboard):
    mat = {(m["kind"], m.get("gauge") or m.get("code") or m.get("size") or m["item"]): m
           for m in formboard["material"]}
    assert mat["wire", "14"]["quantity"] == pytest.approx(9.35, abs=1e-9)  # (2×4 + 0.5) × 1.10
    assert mat["wire", "18"]["quantity"] == pytest.approx(13.2)  # (6 + 6) × 1.10
    assert mat["wire", "10"]["quantity"] == pytest.approx(3.3)
    assert mat["wire", "14"]["per_week"] == pytest.approx(37.4)  # × 4 units per week
    assert mat["terminal", "FERR-18"]["quantity"] == 6  # 5 ends + 1 spare
    assert mat["terminal", "RING-14-8"]["quantity"] == 3  # 2 ends + 1 spare; the BARE end draws none
    assert ("terminal", "BARE") not in mat
    # 62 ties × 1.10 = 68.2, split 60/35/5 and each rounded up.
    assert [mat["tie", s]["quantity"] for s in ("medium", "small", "long")] == [41, 24, 4]


def test_corrected_mode_lists_each_difference_with_its_rule(formboard):
    items = {d["item"]: d for d in formboard["legacy_differences"]}
    assert items["driver: terminations"]["legacy"] == 13  # the sheets' 2 × wires + 1
    assert items["driver: cable_ft"]["legacy"] == 162  # distinct lengths per gauge, read as inches
    assert "minutes before allowance" in items["percent lines, minutes"]["rule"]
    assert items["hours per headcount week: Formboard area"]["legacy"] == 45


def test_point_to_point_back_panel(point_to_point):
    m = point_to_point["minutes_by_stage"]
    assert m["engineering"] == pytest.approx(270 * 1.15)
    # Labeling 0.07 and automatic cutting 0.06 per wire; devices 3 × 2.44; wiring 12 × 3.48; ...: 73.26 × 1.15.
    assert m["assembly"] == pytest.approx(84.249)
    assert m["mounting"] == pytest.approx(73.26 * 0.01 * 1.15)
    assert m["prep_pack"] == pytest.approx(36.9 * 1.15)  # rack prep, mount, crate, skid, strapping
    panel = next(a for a in point_to_point["areas"] if a["area"] == "Panel area")
    assert panel["hours_per_week"] == 48 and panel["headcount_needed"] == 0.3
    assert panel["units_per_week"] is None  # no headcount given: the headcount needed still shows
    # Point-to-point has no elevation line, so no elevation warning.
    assert [w for w in point_to_point["warnings"] if not w["message"].startswith("Shipped estimates")] == []


def test_a_result_names_the_shipped_estimates_it_used(point_to_point):
    named = [w["message"] for w in point_to_point["warnings"] if w["message"].startswith("Shipped estimates")]
    assert len(named) == 1 and "Target efficiency" in named[0]


def test_legal_hours_by_plan_year():
    s = seed_settings()
    assert [legal_max_hours(s, y) for y in (2025, 2026, 2027, 2028, 2029, 2030, 2031)] == [48, 48, 46, 44, 42, 40, 40]


def test_ramp_curves_and_quick_cap():
    table = ramp_table(85, 5)
    assert table[0]["linear"] == pytest.approx(0.17) and table[0]["slow"] == pytest.approx(0.0289)
    assert table[3]["quick"] == pytest.approx(0.85, abs=1e-9)  # 0.68 × 1.32 = 0.8976, capped at 0.85
    assert efficiency("quick", 4, 0.85, 5, legacy=True) == pytest.approx(0.8976, abs=1e-9)
    assert all(row["none"] == 0.85 for row in table)


def test_unknown_codes_and_gauges_are_warned_by_row():
    text = EXAMPLE.read_text().replace("RING-10-10", "XYZ-1").replace(",14,BLK,2,", ",22,BLK,2,")
    r = calculate(parse_text(text), settings(standard="formboard"), product_type="standard", demand=1,
                  plan_year=2026, labeling="customer_file", cutting="automatic", estimated_elevations=2)
    assert any(w["row"] == 5 and "XYZ-1" in w["message"] for w in r["warnings"])
    assert any(w["row"] == 1 and "22" in w["message"] for w in r["warnings"])
    assert any(w["row"] is None and "Automatic cutting" in w["message"] for w in r["warnings"])


def test_blank_template_rows_are_ignored_and_listed():
    text = EXAMPLE.read_text().rstrip("\n").rsplit("\n", 1)[0] + "\n,,,,,,,,,,,G9,,\n" + ",,,,,,,,,,,,,\n" * 3
    text += "K2,14,FERR-18,K1,A3,FERR-18,18,BLU,,2,0,G1,,\n"
    r = calculate(parse_text(text), settings(standard="formboard"), product_type="standard", demand=1,
                  plan_year=2026, labeling="customer_file", cutting="manual", estimated_elevations=2)
    assert r["ignored_rows"] == [{"row": 6, "reason": "no gauge"}, {"row": 7, "to_row": 9, "reason": "blank row"}]
    assert r["drivers"]["wires"]["value"] == 7  # blank Qty counts as 1


def test_a_missing_setting_stops_the_run_and_names_it():
    with pytest.raises(MissingSetting, match="Method per product type for Standard panel"):
        calculate(rows(), seed_settings(), product_type="standard", demand=1, plan_year=2026,
                  labeling="customer_file", cutting="manual")
    s = settings(other="point_to_point")
    with pytest.raises(MissingSetting, match="Other"):
        calculate(rows(), s, product_type="other", demand=1, plan_year=2026, labeling="customer_file",
                  cutting="manual")


def test_a_wire_list_missing_a_column_is_refused():
    with pytest.raises(WireListError, match="Gauge"):
        parse_text("From device,To device,Qty,Route inside\nA,B,1,2\n")


def test_metric_lengths_are_read_as_meters():
    text = "From device,To device,Gauge,Qty,Route inside\nA,B,14,1,1\n"
    (row,) = parse_text(text, length_unit="m")
    assert math.isclose(row.route_inside, 1 / 0.3048)


def test_an_xlsx_that_expands_too_far_is_refused():
    import io
    import zipfile

    from openpyxl import Workbook

    from app.engine.wirelist import WireListError, parse_xlsx

    book, buf = Workbook(), io.BytesIO()
    book.active.append(["From device", "To device", "Gauge", "Qty", "Route inside"])
    book.save(buf)
    with zipfile.ZipFile(buf, "a", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("xl/padding.bin", b"\0" * 60_000_000)
    with pytest.raises(WireListError, match="50 MB"):
        parse_xlsx(buf.getvalue())


def test_a_password_stored_in_the_first_format_still_signs_in():
    import hashlib

    from app.access import hash_password, password_matches

    salt = bytes(range(16))
    first = f"scrypt${salt.hex()}${hashlib.scrypt(b'example-pass-1', salt=salt, n=2**14, r=8, p=1).hex()}"
    assert password_matches("example-pass-1", first) and not password_matches("other", first)
    current = hash_password("example-pass-1")
    assert current.startswith("scrypt$17$8$1$") and password_matches("example-pass-1", current)


def test_a_new_sign_in_clears_sign_ins_that_ran_out(tmp_path):
    from datetime import timedelta

    from sqlalchemy import select

    from app.access import new_sign_in
    from app.store import SignIn, Store, User, now

    store = Store(f"sqlite:///{tmp_path / 'calculator.db'}")
    with store.session() as s:
        user = User(username="admin1", role="Admin", password_hash="unused")
        s.add(user)
        s.flush()
        s.add(SignIn(token_hash="ran-out", user_id=user.id, created_at=now() - timedelta(hours=13)))
        s.add(SignIn(token_hash="still-good", user_id=user.id, created_at=now() - timedelta(hours=1)))
        s.commit()
        new_sign_in(s, user)
        s.commit()
        kept = {x.token_hash for x in s.scalars(select(SignIn))}
    assert "ran-out" not in kept and "still-good" in kept and len(kept) == 2


def _job(crew="learning", job_units=1, **changes):
    s = settings(standard="formboard")
    for key, val in changes.items():
        s[key]["value"] = val
    return calculate(rows(), s, product_type="standard", demand=4, plan_year=2027, labeling="customer_file",
                     cutting="manual", estimated_elevations=2,
                     headcount={"Engineering": 1, "Formboard area": 1, "Panel area": 1}, crew=crew, job_units=job_units)


def test_the_learning_crew_and_one_unit_a_job_keep_the_known_answer(formboard):
    assert formboard["crew"] == "learning" and formboard["job_units"] == 1
    assert _job()["total_minutes"] == pytest.approx(224.994441, abs=1e-6)
    assert not any("crew_percent" in line for line in formboard["lines"])


def test_an_experienced_crew_works_the_cushioned_steps_at_its_pace():
    r = _job("experienced")
    paced = {line["step_id"]: line for line in r["lines"] if "crew_percent" in line}
    assert set(paced) == {"kit_cut", "trim_excess", "fit_crimp", "lacing", "buzz_test"}
    # Fit and crimp: 12 terminations × 0.99 min × 33 % = 3.9204 standard minutes.
    assert paced["fit_crimp"]["standard_minutes"] == pytest.approx(12 * 0.99 * 0.33)
    # The five steps come to 29.4 table minutes (5.28 + 2.64 + 11.88 + 1.5 + 8.1); at 33 % that is 19.698 less.
    # Assembly: (65.18 − 19.698) = 45.482, inspection 5 % = 2.2741, × 1.15 = 54.919515.
    assert r["minutes_by_stage"]["assembly"] == pytest.approx(54.919515, abs=1e-9)
    # Mounting: weighed 1 % of 47.7561; four lines 43.84; inspection 5 % of (47.7561 + 43.84); × 1.15.
    assert r["minutes_by_stage"]["mounting"] == pytest.approx((0.477561 + 43.84 + 4.579805) * 1.15, abs=1e-9)
    assert r["minutes_by_stage"]["engineering"] == pytest.approx(88.6305)  # engineering keeps its minutes
    assert r["crew_percent"] == 33


SAMPLE_CSV = Path(__file__).resolve().parents[2] / "examples" / "sample-control-cabinet.csv"


def _sample(crew: str) -> dict:
    s = settings(standard="point_to_point")
    return calculate(parse_text(SAMPLE_CSV.read_text()), s, product_type="standard", demand=1, plan_year=2027,
                     labeling="customer_file", cutting="manual", headcount={"Engineering": 1, "Panel area": 3},
                     crew=crew)


def test_an_experienced_crew_on_point_to_point_works_the_wiring_step_at_its_pace_too():
    """The owner, Jan 1, 2027 ("Sample experienced"): the point-to-point wiring step joins the steps with a learning
    cushion, since published figures now check it. Known answer, the sample cabinet (500 wires, 1,000 terminations):
    per wire, labeling 0.03 + cutting 0.41 + wiring 2 × 6.18 × 0.33 + trim, fit and crimp 2 × 0.715 × 0.33 + connect and
    torque 2 × 0.825 = 6.6407 min before allowance, within 11 % of a published estimating guide's 6 min a wire for the
    same work (measure, cut, strip, label and terminate). Tolerance: exact to 1e-9 min."""
    r = _sample("experienced")
    paced = {line["step_id"]: line for line in r["lines"] if "crew_percent" in line}
    assert set(paced) == {"wiring", "trim_fit_crimp", "buzz_test"}
    assert paced["wiring"]["standard_minutes"] == pytest.approx(1000 * 6.18 * 0.33, abs=1e-9)
    by = {line["step_id"]: line["standard_minutes"] for line in r["lines"]}
    per_wire = sum(by[k] for k in ("wire_labeling", "wire_cutting", "wiring", "trim_fit_crimp", "connect_torque")) / 500
    assert per_wire == pytest.approx(6.6407, abs=1e-9)
    assert abs(per_wire / 6 - 1) < 0.11
    # The Panel area, with the 15 % allowance and at the 85 % target: 80.91 h a unit, 1.71 units a week with 3
    # people at 2027's 46 h (the learning crew: 191.61 h, 0.72 units a week). Tolerance ±0.005 h, ±0.0005 units.
    panel = {a["area"]: a for a in r["areas"]}["Panel area"]
    assert panel["hours_per_unit"] == pytest.approx(80.9118, abs=0.005)
    assert panel["units_per_week"] == pytest.approx(1.7053, abs=0.0005)
    learning = {a["area"]: a for a in _sample("learning")["areas"]}["Panel area"]
    assert learning["hours_per_unit"] == pytest.approx(191.6103, abs=0.005)


def test_an_experienced_crew_at_100_percent_is_the_learning_crew():
    assert _job("experienced", experienced_crew_percent=100)["total_minutes"] == pytest.approx(
        _job()["total_minutes"], rel=1e-12)


def test_engineering_is_done_once_per_job_and_spread_over_its_units():
    one, four = _job(), _job(job_units=4)
    assert four["engineering_job_minutes"] == pytest.approx(88.6305)
    assert four["minutes_by_stage"]["engineering"] == pytest.approx(88.6305 / 4)
    assert all(line["one_time"] for line in four["lines"] if line["stage"] == "engineering")
    assert not any(line.get("one_time") for line in four["lines"] if line["stage"] != "engineering")
    assert four["total_minutes"] == pytest.approx(224.994441 - 88.6305 * 3 / 4, abs=1e-6)
    assert four["minutes_by_stage"]["assembly"] == one["minutes_by_stage"]["assembly"]


def test_a_crew_or_job_setting_the_rules_cannot_use_stops_the_run():
    with pytest.raises(MissingSetting, match="Experienced crew pace"):
        _job("experienced", experienced_crew_percent=0)
    with pytest.raises(MissingSetting, match="per-count line: nope"):
        _job("experienced", experienced_crew_steps={"formboard": ["nope"]})
    with pytest.raises(MissingSetting, match="Units in this job"):
        _job(job_units=0)
    with pytest.raises(MissingSetting, match="Unknown crew"):
        _job("veteran")
    with pytest.raises(MissingSetting, match="per-count line: visual_inspection"):
        _job("experienced", experienced_crew_steps={"formboard": ["visual_inspection"]})
    with pytest.raises(MissingSetting, match="whole number"):
        _job(job_units=2.5)


def test_the_pace_is_named_as_an_estimate_only_when_an_experienced_crew_uses_it():
    def shipped(r):
        return next(w["message"] for w in r["warnings"] if w["message"].startswith("Shipped estimates"))
    assert "Experienced crew pace" not in shipped(_job())
    assert "Experienced crew pace" in shipped(_job("experienced"))


def test_percent_lines_follow_their_paced_base():
    """Inspection takes 5 % of the assembly minutes, so it falls with the paced steps: once, not twice."""
    learning, experienced = (next(x for x in _job(c)["lines"] if x["step_id"] == "visual_inspection")
                             for c in ("learning", "experienced"))
    assert learning["standard_minutes"] == pytest.approx(65.18 * 0.05)
    assert experienced["standard_minutes"] == pytest.approx((65.18 - 29.4 * 0.67) * 0.05)
    assert "crew_percent" not in experienced
