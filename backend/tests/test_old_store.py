"""A store saved before the crew and the units in a job (the Dec 20 seed): through the real server, it reads as today's
settings without a change nobody made, and its note in today's wording, which the Spanish page translates; a result the
previous version saved on it lists no change nobody made either, on the page and in every export."""

import http.client
import io
import json
from pathlib import Path

from app.api import GROWN_VALUES, RETIRED_WORDS, differs_from_default, grown_filled
from app.settings_store import seed_settings
from app.store import SavedResult, SettingsVersion, Store

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "example-wire-list.csv"

# The run defaults as the Dec 20 seed shipped them, before the crew and the units in a job.
DEC_20 = {"name": "Defaults for a run", "unit": "used when the Run screen leaves a field blank",
          "value": {"product_type": "standard", "demand": 1, "headcount": 1, "labeling": "customer_file",
                    "cutting": "manual"}, "source": "default",
          "note": "A blank field on the Run screen takes these: one unit a week, one person per area, the first product "
                  "type and the first labeling and cutting methods. The result lists every value that came from here."}


def get(server, path):
    host, port = server
    conn = http.client.HTTPConnection(host, port, timeout=30)
    try:
        conn.request("GET", path)
        response = conn.getresponse()
        return response.status, json.loads(response.read())
    finally:
        conn.close()


def test_an_older_store_reads_as_today_without_a_change_nobody_made(server, database):
    assert DEC_20["note"] in RETIRED_WORDS["run_defaults"]["note"]
    assert DEC_20["unit"] in RETIRED_WORDS["run_defaults"]["unit"]
    old = seed_settings()
    old["run_defaults"] = json.loads(json.dumps(DEC_20))
    del old["experienced_crew_percent"], old["experienced_crew_steps"]
    store = Store(database)
    with store.session() as s:
        s.add(SettingsVersion(created_by="seed file", note="Shipped defaults", settings=old))
        s.commit()
    status, answer = get(server, "/api/settings")
    assert status == 200
    today = seed_settings()["run_defaults"]
    assert answer["settings"]["run_defaults"]["note"] == today["note"]
    assert answer["settings"]["run_defaults"]["unit"] == today["unit"]
    assert answer["settings"]["run_defaults"]["value"] == today["value"]
    assert answer["differs_from_default"] == []


def test_a_store_from_before_the_calculate_tab_wording_reads_in_todays_words():
    """The Dec 23 seed named the planner "the Run screen"; its tab is "Calculate", and a store saved then reads so."""
    from app.api import with_seed
    old = seed_settings()
    old["run_defaults"]["unit"] = "used when the Run screen leaves a field blank"
    old["run_defaults"]["note"] = ("A blank field on the Run screen takes these: one unit a week, one person per area, "
                                   "the first product type, the first labeling and cutting methods, a learning crew "
                                   "and one unit in the job. The result lists every value that came from here.")
    today = seed_settings()["run_defaults"]
    read = with_seed(old)["run_defaults"]
    assert (read["unit"], read["note"]) == (today["unit"], today["note"])
    assert "Calculate screen" in today["unit"] and "Calculate screen" in today["note"]


def test_a_store_holding_the_old_shipped_crew_steps_reads_the_new_ones():
    """Until Jan 1, 2027 point-to-point's experienced steps left the wiring step out; a store that still holds that
    shipped list, untouched, reads today's list and today's note, so its runs take the new default; a list a PowerUser
    or Admin set stays as set."""
    from app.api import RETIRED_VALUES, with_seed
    shipped_before = {"formboard": ["kit_cut", "trim_excess", "fit_crimp", "lacing", "buzz_test"],
                      "point_to_point": ["trim_fit_crimp", "buzz_test"]}
    assert shipped_before in RETIRED_VALUES["experienced_crew_steps"]
    old = seed_settings()
    old["experienced_crew_steps"]["value"] = json.loads(json.dumps(shipped_before))
    old["experienced_crew_steps"]["note"] = RETIRED_WORDS["experienced_crew_steps"]["note"][0]
    today = seed_settings()["experienced_crew_steps"]
    read = with_seed(old)["experienced_crew_steps"]
    assert (read["value"], read["note"]) == (today["value"], today["note"])
    assert "wiring" in read["value"]["point_to_point"]
    assert differs_from_default(with_seed(old), {}) == []
    mine = seed_settings()
    mine["experienced_crew_steps"]["value"] = {"formboard": ["kit_cut"], "point_to_point": ["buzz_test"]}
    assert with_seed(mine)["experienced_crew_steps"]["value"] == {"formboard": ["kit_cut"], "point_to_point": ["buzz_test"]}


def test_the_old_crew_steps_saved_on_purpose_stay_as_saved(server):
    """A PowerUser or Admin who saves the list from before on purpose, to keep the wiring step at the table minutes,
    reads it back as saved: the move to the new list is only for a store nobody changed."""
    old_list = {"formboard": ["kit_cut", "trim_excess", "fit_crimp", "lacing", "buzz_test"],
                                     "point_to_point": ["trim_fit_crimp", "buzz_test"]}
    status, _, _ = call(server, "PUT", "/api/settings", {"changes": {"experienced_crew_steps": {"value": old_list}},
                                                        "note": "Keep wiring at the table minutes"})
    assert status == 200
    status, answer, _ = call(server, "GET", "/api/settings")
    assert status == 200
    assert answer["settings"]["experienced_crew_steps"]["value"] == old_list
    assert [d["key"] for d in answer["differs_from_default"]] == ["experienced_crew_steps"]


def test_a_note_someone_wrote_stays_as_written():
    from app.api import with_seed
    mine = seed_settings()
    mine["run_defaults"]["note"] = "Our own note."
    assert with_seed(mine)["run_defaults"]["note"] == "Our own note."


def call(server, method, path, body=None):
    """Status, body (parsed when JSON) and the content-disposition header."""
    host, port = server
    conn = http.client.HTTPConnection(host, port, timeout=60)
    try:
        conn.request(method, path, body=None if body is None else json.dumps(body),
                     headers={"content-type": "application/json"})
        response = conn.getresponse()
        data = response.read()
        kind = response.getheader("content-type", "")
        parsed = json.loads(data) if kind.startswith("application/json") and data else data
        return response.status, parsed, response.getheader("content-disposition", "")
    finally:
        conn.close()


def text_of(kind, body) -> str:
    if kind == "xlsx":
        from openpyxl import load_workbook
        book = load_workbook(io.BytesIO(body))
        return " ".join(str(c) for ws in book for row in ws.iter_rows(values_only=True) for c in row if c is not None)
    if kind == "pdf":
        from tests.pdftext import pdf_text
        return pdf_text(body)
    return body.decode() if isinstance(body, bytes) else json.dumps(body)


def test_a_result_the_previous_version_saved_on_an_older_store_lists_no_change_nobody_made(server, database):
    """The sweep's finding: a result the previous version saved on a store from before the crew and the units in a job
    listed "Crew: Learning → -" and "Job units: 1 → -". Its saved row is built here as that version saved it (its
    settings that differ worked out on the store without those two entries, its blank name stored as "Untitled run");
    the page and every export list only the real changes, and the saved row is never changed."""
    status, _, _ = call(server, "PUT", "/api/settings", {"changes": {"method_by_product": {"value": {
        **seed_settings()["method_by_product"]["value"], "standard": "formboard"}}}, "note": ""})
    assert status == 200
    body = {"product_type": "standard", "demand": 4, "plan_year": 2027, "labeling": "customer_file",
            "cutting": "manual", "length_unit": "ft",
            "wire_list": {"format": "text", "content": EXAMPLE.read_text(), "filename": "example-wire-list.csv"}}
    status, fresh, _ = call(server, "POST", "/api/runs", body)  # today's: the blank name is stored as ""
    assert status == 201
    status, old, _ = call(server, "POST", "/api/runs", body)
    assert status == 201

    # As the previous version saved it on the Dec 20 store: no crew or job units in the run defaults' value.
    then = with_seed_without_grown()
    then["method_by_product"]["value"]["standard"] = "formboard"
    then["run_defaults"]["value"]["demand"] = 3  # one real change, so a real one still shows
    saved_then = differs_from_default(then, {})
    assert {d["key"] for d in saved_then} == {"method_by_product", "run_defaults"}
    store = Store(database)
    with store.session() as s:
        row = s.get(SavedResult, old["id"])
        row.differs_from_default, row.name = saved_then, "Untitled run"
        assert s.get(SavedResult, fresh["id"]).name == ""
        s.commit()
    stored = json.dumps(saved_then, sort_keys=True)

    for lang, untitled in (("en", "Untitled run"), ("es", "Corrida sin nombre")):
        for result_id in (old["id"], fresh["id"]):
            status, view, _ = call(server, "GET", f"/api/results/{result_id}?lang={lang}")
            assert status == 200 and view["name"] == untitled
        status, view, _ = call(server, "GET", f"/api/results/{old['id']}?lang={lang}")
        rd = {d["key"]: d for d in view["differs_from_default"]}
        assert set(rd) == {"method_by_product", "run_defaults"}
        # Only the real change is left inside the run defaults: demand 1 → 3, no crew or job units "→ -".
        assert rd["run_defaults"]["value"] == seed_settings()["run_defaults"]["value"] | {"demand": 3}
        assert rd["run_defaults"]["default"] == seed_settings()["run_defaults"]["value"]
        for kind in ("csv", "xlsx", "pdf"):
            status, export, disposition = call(server, "GET", f"/api/results/{old['id']}/export/{kind}?lang={lang}")
            assert status == 200, (lang, kind)
            text = text_of(kind, export)
            assert untitled in text, (lang, kind)
            for absent in ("› crew", "› job_units", "› Cuadrilla", "› Unidades en este trabajo"):
                assert absent not in text, (lang, kind, absent)
            assert ("› Demand" if lang == "en" else "› Demanda") in text, (lang, kind)
            word = "resultado" if lang == "es" else "result"
            assert f'filename="{word}-{old["id"]}-{untitled.replace(" ", "-")}.{kind}"' in disposition
        # The hand-off file stays English, with its name and file name as earlier versions wrote them.
        status, handoff, disposition = call(server, "GET", f"/api/results/{fresh['id']}/export/json?lang={lang}")
        assert status == 200 and handoff["order"]["name"] == "Untitled run"
        assert f'filename="result-{fresh["id"]}-Untitled-run.json"' in disposition

    with store.session() as s:  # display only: the saved rows are as they were
        assert json.dumps(s.get(SavedResult, old["id"]).differs_from_default, sort_keys=True) == stored
        assert s.get(SavedResult, old["id"]).name == "Untitled run" and s.get(SavedResult, fresh["id"]).name == ""


def with_seed_without_grown() -> dict:
    """Today's seed with the run defaults as the Dec 20 seed shipped them, before the crew and the units in a job."""
    settings = seed_settings()
    settings["run_defaults"] = json.loads(json.dumps(DEC_20))
    return settings


def test_an_entry_a_later_version_added_fills_from_the_seed_on_read_only():
    shipped = seed_settings()["run_defaults"]["value"]
    then = {k: v for k, v in shipped.items() if k not in GROWN_VALUES["run_defaults"]}
    rows = [{"key": "run_defaults", "name": "Defaults for a run", "default": shipped, "value": then},
            {"key": "ramp_weeks", "name": "Ramp-up weeks", "default": 6, "value": 8}]
    before = json.dumps(rows, sort_keys=True)
    assert [d["key"] for d in grown_filled(rows)] == ["ramp_weeks"]
    assert json.dumps(rows, sort_keys=True) == before  # the saved list itself is untouched
    # An entry someone set stays a change: crew "experienced" against the shipped "learning".
    mine = [rows[0] | {"value": then | {"crew": "experienced"}}]
    assert grown_filled(mine)[0]["value"] == shipped | {"crew": "experienced"}


def test_an_entry_a_later_version_added_reads_as_the_fallback_its_run_took(monkeypatch):
    """A result saved on a store without the crew ran with resolve's fallback ("learning"), so its change list fills the
    missing entry with that fallback, not with whatever today's seed ships."""
    import app.api as api
    shipped = seed_settings()
    then = {k: v for k, v in shipped["run_defaults"]["value"].items() if k not in GROWN_VALUES["run_defaults"]}
    later = seed_settings()
    later["run_defaults"]["value"]["crew"] = "experienced"  # a seed that one day ships another crew
    monkeypatch.setattr(api, "seed_settings", lambda: later)
    rows = [{"key": "run_defaults", "name": "Defaults for a run", "value": then,
             "default": then | {"crew": "learning", "job_units": 1}}]
    assert grown_filled(rows) == []
    # The fallback is the one resolve takes for a store that lacks the entries.
    body = api.RunIn(product_type="standard", demand=1, plan_year=2027, wire_list={"format": "text", "content": ""})
    settings = shipped | {"run_defaults": shipped["run_defaults"] | {"value": then}}
    run, _ = api.resolve(body, settings)
    assert {e: run[e] for e in GROWN_VALUES["run_defaults"]} == GROWN_VALUES["run_defaults"]
