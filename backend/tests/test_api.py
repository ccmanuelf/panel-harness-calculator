"""The API through a real server: solo and team modes, the four roles, saved results and every export.

One server for the module, so the tests run in order: solo first, then team mode with four accounts.
"""

import base64
import http.client
import io
import json
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "example-wire-list.csv"
LOCALES = Path(__file__).resolve().parents[2] / "frontend" / "src" / "locales"
COST_WORDS = ("rate", "cost")


def call(server, method, path, body=None, token=None):
    host, port = server
    conn = http.client.HTTPConnection(host, port, timeout=30)
    headers = {"content-type": "application/json"}
    if token:
        headers["authorization"] = f"Bearer {token}"
    try:
        conn.request(method, path, body=None if body is None else json.dumps(body), headers=headers)
        response = conn.getresponse()
        data = response.read()
        kind = response.getheader("content-type", "")
        return response.status, (json.loads(data) if kind.startswith("application/json") and data else data)
    finally:
        conn.close()


def keys(value) -> set[str]:
    if isinstance(value, dict):
        return set(value) | set().union(*(keys(v) for v in value.values()))
    if isinstance(value, list):
        return set().union(set(), *(keys(v) for v in value))
    return set()


def run_body(**extra):
    body = {"name": "Example order 1", "product_type": "standard", "demand": 4, "plan_year": 2027,
            "headcount": {"Engineering": 1, "Formboard area": 1, "Panel area": 1}, "estimated_elevations": 2,
            "labeling": "customer_file", "cutting": "manual", "length_unit": "ft",
            "wire_list": {"format": "text", "content": EXAMPLE.read_text(), "filename": "example-wire-list.csv"}}
    body.update(extra)
    return body


TOKENS: dict[str, str] = {}


def test_solo_mode_is_one_admin_with_no_sign_in(server):
    status, me = call(server, "GET", "/api/me")
    assert status == 200
    assert (me["mode"], me["role"], me["configurator"]) == ("solo", "Admin", True)
    status, s = call(server, "GET", "/api/settings")
    assert s["version"]["id"] == 1 and s["version"]["created_by"] == "seed file"
    assert s["settings"]["rates"]["value"]["Panel area"] == 12


def test_a_run_stops_until_the_method_is_set(server):
    status, body = call(server, "POST", "/api/runs", run_body())
    assert status == 422
    assert body["detail"] == "Method per product type for Standard panel is not set."


def test_a_configurator_saves_a_new_settings_version(server):
    status, body = call(server, "PUT", "/api/settings", {
        "changes": {"method_by_product": {"value": {"standard": "formboard", "back": "point_to_point",
                                                    "swing_door": "point_to_point", "side": "point_to_point",
                                                    "other": None}}},
        "note": "Methods for the example"})
    assert status == 200 and body["version"] == 2
    status, versions = call(server, "GET", "/api/settings/versions")
    assert [(v["id"], v["created_by"]) for v in versions] == [(2, "Solo user"), (1, "seed file")]
    status, s = call(server, "GET", "/api/settings")
    assert s["settings"]["method_by_product"]["source"] == "entered"
    assert [d["key"] for d in s["differs_from_default"]] == ["method_by_product"]


def test_a_setting_of_the_wrong_kind_is_refused(server):
    status, body = call(server, "PUT", "/api/settings", {"changes": {"allowance_percent": {"value": "lots"}}})
    assert status == 422 and "Allowance" in body["detail"]


def test_a_run_is_saved_with_its_settings_version(server):
    status, view = call(server, "POST", "/api/runs", run_body())
    assert status == 201
    assert view["settings_version"] == 2 and view["created_by"] == "Solo user"
    assert view["created_at"].endswith("+00:00")  # the hand-off file needs the offset
    assert view["result"]["total_minutes"] == pytest.approx(224.994441, abs=1e-6)
    assert view["result"]["total_cost"] == pytest.approx(224.994441 / 60 * 12)
    assert view["result"]["limit_area"] == "Formboard area"
    status, listed = call(server, "GET", "/api/results")
    assert [r["id"] for r in listed] == [view["id"]]
    status, last = call(server, "GET", "/api/last-inputs")
    assert last["name"] == "Example order 1" and last["estimated_elevations"] == 2


def test_a_one_run_change_is_marked_on_the_result(server):
    status, view = call(server, "POST", "/api/runs", run_body(overrides={"allowance_percent": 0}))
    assert status == 201
    assert view["one_run_changes"] == {"allowance_percent": 0}
    marked = {d["key"]: d for d in view["differs_from_default"]}
    assert marked["allowance_percent"]["one_run"] is True and marked["method_by_product"]["one_run"] is False
    assert view["result"]["total_minutes"] == pytest.approx(224.994441 / 1.15)


def test_an_xlsx_wire_list_gives_the_same_result(server):
    book = Workbook()
    for line in EXAMPLE.read_text().splitlines():
        book.active.append([_number(c) for c in line.split(",")])
    buf = io.BytesIO()
    book.save(buf)
    wire_list = {"format": "xlsx", "content": base64.b64encode(buf.getvalue()).decode(), "filename": "list.xlsx"}
    status, view = call(server, "POST", "/api/runs", run_body(wire_list=wire_list))
    assert status == 201
    assert view["result"]["total_minutes"] == pytest.approx(224.994441, abs=1e-6)


def _number(cell: str):
    try:
        return float(cell)
    except ValueError:
        return cell


def test_saved_results_cannot_be_changed_or_deleted(server):
    for method in ("PUT", "PATCH", "DELETE"):
        status, _ = call(server, method, "/api/results/1", {})
        assert status == 405


def raw(server, method, path, headers, body=b""):
    host, port = server
    conn = http.client.HTTPConnection(host, port, timeout=30)
    try:
        conn.putrequest(method, path, skip_host="host" in {h.lower() for h in headers},
                        skip_accept_encoding=True)
        for name, value in headers.items():
            conn.putheader(name, value)
        conn.endheaders(body)
        response = conn.getresponse()
        return response.status, dict((k.lower(), v) for k, v in response.getheaders()), response.read()
    finally:
        conn.close()


def test_every_response_carries_the_security_headers(server):
    for path in ("/", "/api/me"):
        status, headers, _ = raw(server, "GET", path, {})
        assert status == 200
        assert headers["x-content-type-options"] == "nosniff" and headers["x-frame-options"] == "DENY"
        assert "frame-ancestors 'none'" in headers["content-security-policy"]


def test_a_name_other_than_this_machine_is_refused(server):
    # A page that points its own name at 127.0.0.1 must not reach the no-sign-in Admin of solo mode.
    status, _, _ = raw(server, "GET", "/api/settings", {"Host": "attacker.example"})
    assert status == 400
    status, _, _ = raw(server, "GET", "/api/settings", {"Host": f"localhost:{server[1]}"})
    assert status == 200


def test_a_body_over_the_limit_is_refused(server):
    status, _, body = raw(server, "POST", "/api/runs", {"content-type": "application/json",
                                                         "content-length": "20000000"})
    assert status == 413 and b"12 MB" in body


@pytest.mark.parametrize("change", [{"demand": "Infinity"}, {"demand": "NaN"}, {"plan_year": 1900},
                                    {"headcount": {"Panel area": -1}}, {"headcount": {"Panel area": "NaN"}},
                                    {"labeling": "x" * 101}])
def test_numbers_and_names_out_of_range_are_refused(server, change):
    body = json.dumps(run_body(**{k: (float(v) if v in ("Infinity", "NaN") else v) for k, v in change.items()}))
    if "headcount" in change and change["headcount"]["Panel area"] == "NaN":
        body = body.replace('"Panel area": "NaN"', '"Panel area": NaN')
    status, _, _ = raw(server, "POST", "/api/runs", {"content-type": "application/json"}, body.encode())
    assert status == 422


def test_a_setting_of_the_wrong_shape_is_refused(server):
    status, body = call(server, "PUT", "/api/settings", {"changes": {"rates": {"value": {"Panel area": "x"}}}})
    assert status == 422 and "Panel area" in body["detail"]
    status, body = call(server, "POST", "/api/runs", run_body(overrides={"rates": {"Panel area": "x"}}))
    assert status == 422 and "Panel area" in body["detail"]


def test_a_configurator_edits_the_method_tables(server):
    status, s = call(server, "GET", "/api/settings")
    methods = s["settings"]["methods"]["value"]
    status, body = call(server, "PUT", "/api/settings", {"changes": {"methods": {"value": methods}},
                                                         "note": "Method tables saved as they are"})
    assert status == 200
    edited = json.loads(json.dumps(methods))
    step = next(x for x in edited["formboard"]["steps"] if x["id"] == "buzz_test")
    step["minutes"] = 2.0
    status, view = call(server, "POST", "/api/runs", run_body(overrides={"methods": edited}))
    assert status == 201
    line = next(x for x in view["result"]["lines"] if x["step_id"] == "buzz_test")
    assert line["minutes_per_occurrence"] == 2.0
    status, pdf = call(server, "GET", f"/api/results/{view['id']}/export/pdf")  # a whole table taller than a page
    text = _export_text("pdf", pdf)  # the change is listed by its path, not as the whole table twice
    assert status == 200 and "Buzz test › Minutes" in text and pdf.count(b"/Type /Page\n") < 40
    status, csv_body = call(server, "GET", f"/api/results/{view['id']}/export/csv")
    assert status == 200 and "Hold bundles to board" in csv_body.decode()
    step["minutes"] = [2.0]
    status, body = call(server, "PUT", "/api/settings", {"changes": {"methods": {"value": edited}}})
    assert status == 422 and "Method tables" in body["detail"]


def test_a_shipped_note_saved_unchanged_reads_back_unchanged(server):
    """The edit box's unchanged save, through real storage: the shipped English note goes in as the page's locale holds
    it and comes back byte for byte, so the page still knows it as shipped and shows it in Spanish."""
    page = json.loads((LOCALES / "en.json").read_text(encoding="utf-8"))["words"]["setting"]["allowance_percent"]
    status, s = call(server, "GET", "/api/settings")
    before = s["settings"]["allowance_percent"]
    assert status == 200 and before["note"] == page["note"]
    status, body = call(server, "PUT", "/api/settings?lang=es", {
        "changes": {"allowance_percent": {"value": before["value"], "note": page["note"]}}, "note": ""})
    assert status == 200 and body["version"] == s["version"]["id"] + 1
    status, s = call(server, "GET", "/api/settings")
    after = s["settings"]["allowance_percent"]
    assert s["version"]["id"] == body["version"]
    assert after["note"] == page["note"] and after["value"] == before["value"]


def test_a_setting_the_rules_cannot_use_is_refused_with_a_reason(server):
    status, body = call(server, "POST", "/api/runs", run_body(overrides={"target_efficiency_percent": 0}))
    assert status == 422 and "can't use" in body["detail"]


def test_a_wire_list_over_the_line_limit_is_refused(server):
    lines = EXAMPLE.read_text().splitlines()
    content = "\n".join([lines[0]] + [lines[1]] * 20_001)
    status, body = call(server, "POST", "/api/runs", run_body(wire_list={"format": "text", "content": content}))
    assert status == 422 and "20,000" in body["detail"]


def test_a_csv_cell_never_starts_a_formula(server):
    from app.exports import export
    status, view = call(server, "GET", "/api/results/1")
    view["result"]["warnings"].append({"row": None, "message": "=HYPERLINK(\"x\")"})
    body, _, _ = export("csv", view)
    assert "'=HYPERLINK" in body.decode() and ",=HYPERLINK" not in body.decode()


def test_only_the_wire_list_is_required(server):
    """A blank field takes "Defaults for a run", the result names each one, and the saved list names the product."""
    body = {"wire_list": run_body()["wire_list"]}
    status, view = call(server, "POST", "/api/runs", body)
    assert status == 201
    used = {d["key"]: d["value"] for d in view["result"]["defaults_used"]}
    assert used["product_type"] == "standard" and used["demand"] == 1 and used["labeling"] == "customer_file"
    assert used["headcount:Formboard area"] == 1 and isinstance(used["plan_year"], int)
    assert used["crew"] == "learning" and used["job_units"] == 1
    assert view["name"] == "Untitled run"
    status, listed = call(server, "GET", "/api/results")
    assert next(r for r in listed if r["id"] == view["id"])["product_type"] == "standard"


def test_a_run_takes_the_crew_and_the_units_in_the_job(server):
    """An experienced crew and a job of 5 units reach the engine through the API, and the result shows them."""
    status, view = call(server, "POST", "/api/runs", run_body(crew="experienced", job_units=5))
    assert status == 201, view
    r = view["result"]
    assert r["crew"] == "experienced" and r["job_units"] == 5 and r["crew_percent"] == 33
    assert r["minutes_by_stage"]["engineering"] == pytest.approx(r["engineering_job_minutes"] / 5)
    assert not {d["key"] for d in r["defaults_used"]} & {"crew", "job_units"}
    status, body = call(server, "POST", "/api/runs", run_body(crew="veteran"))
    assert status == 422
    status, body = call(server, "POST", "/api/runs", run_body(job_units=0))
    assert status == 422


def test_a_run_names_the_panel_or_product_it_is_for(server):
    """The panel or product and its description are trimmed, saved with the result and the inputs, and never change a
    number; a second line or too many characters stop the run with the field's name."""
    status, plain = call(server, "POST", "/api/runs", run_body())
    status, view = call(server, "POST", "/api/runs", run_body(product="  Cabinet CC-7 ", description="Pump skid"))
    assert status == 201
    assert view["result"]["product"] == "Cabinet CC-7" and view["result"]["description"] == "Pump skid"
    assert view["inputs"]["product"] == "  Cabinet CC-7 " and view["result"]["total_minutes"] == plain["result"]["total_minutes"]
    assert plain["result"]["product"] == "" and plain["result"]["description"] == ""
    # They come back with the inputs on the next visit.
    status, last = call(server, "GET", "/api/last-inputs")
    assert (last["product"], last["description"]) == ("  Cabinet CC-7 ", "Pump skid")
    status, body = call(server, "POST", "/api/runs", run_body(product="Line one\nline two"))
    assert status == 422 and "product" in str(body)
    status, body = call(server, "POST", "/api/runs", run_body(description="x" * 241))
    assert status == 422 and "description" in str(body)


def test_team_mode_needs_a_first_admin(server):
    status, body = call(server, "POST", "/api/mode", {"mode": "team"})
    assert status == 422
    status, body = call(server, "POST", "/api/mode", {"mode": "team", "username": "has space",
                                                      "password": "example-pass-1"})
    assert status == 422 and "username" in body["detail"]
    status, body = call(server, "POST", "/api/mode", {"mode": "team", "username": "admin1",
                                                      "password": "example-pass-1"})
    assert status == 200 and body["token"]
    TOKENS["Admin"] = body["token"]
    status, _ = call(server, "GET", "/api/settings")
    assert status == 401
    for role in ("PowerUser", "Creator", "Reader"):
        status, _ = call(server, "POST", "/api/users", {"username": role.lower() + "1", "password": "example-pass-1",
                                                        "role": role}, TOKENS["Admin"])
        assert status == 201
        status, body = call(server, "POST", "/api/sign-in", {"username": role.lower() + "1",
                                                             "password": "example-pass-1"})
        TOKENS[role] = body["token"]
    status, _ = call(server, "POST", "/api/sign-in", {"username": "reader1", "password": "wrong-password"})
    assert status == 401


@pytest.mark.parametrize("role", ["Creator", "Reader"])
def test_everyday_users_see_no_rate_or_cost(server, role):
    token = TOKENS[role]
    status, s = call(server, "GET", "/api/settings", token=token)
    assert s["editable"] is False and "rates" not in s["settings"]
    assert not {k for k in keys(s) if any(w in k for w in COST_WORDS)}
    status, results = call(server, "GET", "/api/results", token=token)
    assert results and not {k for k in keys(results) if any(w in k for w in COST_WORDS)}
    status, view = call(server, "GET", f"/api/results/{results[-1]['id']}", token=token)
    assert not {k for k in keys(view) if any(w in k for w in COST_WORDS)}
    for kind in ("csv", "xlsx", "pdf", "json"):
        status, body = call(server, "GET", f"/api/results/{view['id']}/export/{kind}", token=token)
        assert status == 200
        text = _export_text(kind, body).lower()
        assert "rate" not in text and "cost" not in text, kind


def _export_text(kind, body) -> str:
    if kind == "json":
        return json.dumps(body)
    if kind == "xlsx":
        book = load_workbook(io.BytesIO(body))
        return " ".join(str(c) for ws in book for row in ws.iter_rows(values_only=True) for c in row)
    if kind == "pdf":
        assert body.startswith(b"%PDF")
        from tests.pdftext import pdf_text
        return pdf_text(body)
    return body.decode()


def test_everyday_users_change_only_the_run_choices(server):
    creator, reader = TOKENS["Creator"], TOKENS["Reader"]
    status, _ = call(server, "PUT", "/api/settings", {"changes": {"allowance_percent": {"value": 0}}}, creator)
    assert status == 403
    status, _ = call(server, "POST", "/api/runs", run_body(overrides={"allowance_percent": 0}), creator)
    assert status == 403
    status, view = call(server, "POST", "/api/runs", run_body(labeling="masking_tape", cutting="automatic"),
                        creator)
    assert status == 201 and view["created_by"] == "creator1"
    status, _ = call(server, "POST", "/api/runs", run_body(), reader)
    assert status == 403
    # The wire-list grid reads a list for those who run one: a Creator, not a Reader.
    grid_list = {"format": "text", "content": EXAMPLE.read_text()}
    assert call(server, "POST", "/api/wire-list", grid_list, creator)[0] == 200
    assert call(server, "POST", "/api/wire-list", grid_list, reader)[0] == 403
    status, _ = call(server, "POST", "/api/users", {"username": "x", "password": "example-pass-1",
                                                    "role": "Admin"}, TOKENS["PowerUser"])
    assert status == 403


def test_configurators_see_costs_but_the_hand_off_file_never_does(server):
    for role in ("PowerUser", "Admin"):
        status, view = call(server, "GET", "/api/results/1", token=TOKENS[role])
        assert view["result"]["total_cost"] > 0
        status, body = call(server, "GET", "/api/results/1/export/csv", token=TOKENS[role])
        assert "Rate per hour" in body.decode() and "Price per unit" in body.decode()
        status, handoff = call(server, "GET", "/api/results/1/export/json", token=TOKENS[role])
        assert not {k for k in keys(handoff) if any(w in k for w in COST_WORDS)}
        assert (handoff["format_version"], handoff["conventions_version"]) == (2, "1.4")
        assert handoff["calculator"] == "panel-harness-calculator"
        assert sum(x["minutes"] for x in handoff["work_lines"]) == pytest.approx(224.994441)
        assert {"area", "step", "resource", "driver", "count", "minutes_per_unit", "minutes", "source"} == set(
            handoff["work_lines"][0])
        # The capacity block is the saved result's own answer, figure for figure, and the answer card's 29.81.
        r, cap = view["result"], handoff["capacity"]
        limit = next(a for a in r["areas"] if a["area"] == r["limit_area"])
        assert cap["limiting_area"] == r["limit_area"] == "Formboard area"
        assert cap["units_per_week"] == limit["units_per_week"] == pytest.approx(29.80756586, abs=1e-8)
        assert (cap["limiting_area_people"], cap["limiting_area_people_needed"]) == (limit["headcount"],
                                                                                     limit["headcount_needed"])
        assert cap["target_efficiency_percent"] == r["ramp_settings"]["target_percent"] == 85
        assert cap["areas"] == [{"area": a["area"], "people": a["headcount"], "hours_per_person_week":
                                 a["hours_per_week"], "units_per_week": a["units_per_week"],
                                 "people_needed": a["headcount_needed"]} for a in r["areas"]]
        assert (cap["engineering_minutes_per_job"], cap["units_in_job"]) == (r["engineering_job_minutes"], 1)
        assert not [f for f in handoff["flags"] if f.startswith("Engineering is done once per job")]


def test_metric_switch_shows_wire_in_meters(server):
    status, body = call(server, "GET", "/api/results/1/export/csv?units=metric", token=TOKENS["Admin"])
    row = next(line for line in body.decode().splitlines() if line.startswith('Wire,"Wire, 14 AWG"'))
    assert ",m," in row and "2.84988," in row  # 9.35 ft × 0.3048, full precision


def test_the_last_admin_cannot_be_removed(server):
    status, users = call(server, "GET", "/api/users", token=TOKENS["Admin"])
    admin = next(u for u in users if u["role"] == "Admin")
    status, body = call(server, "PATCH", f"/api/users/{admin['id']}", {"role": "Reader"}, TOKENS["Admin"])
    assert status == 409


def test_an_admin_sets_a_new_password(server):
    status, listed = call(server, "GET", "/api/users", token=TOKENS["Admin"])
    reader = next(u for u in listed if u["role"] == "Reader")
    status, _ = call(server, "PATCH", f"/api/users/{reader['id']}", {"password": "a-new-pass-2"}, TOKENS["Admin"])
    assert status == 200
    status, _ = call(server, "GET", "/api/results", token=TOKENS["Reader"])
    assert status == 401  # the old sign-in ends
    status, body = call(server, "POST", "/api/sign-in", {"username": reader["username"], "password": "a-new-pass-2"})
    assert status == 200
    TOKENS["Reader"] = body["token"]


def test_sign_out_ends_the_sign_in(server):
    status, _ = call(server, "POST", "/api/sign-out", token=TOKENS["Reader"])
    assert status == 204
    status, _ = call(server, "GET", "/api/results", token=TOKENS["Reader"])
    assert status == 401


def test_change_notes_reach_configurators_only(server):
    status, s = call(server, "GET", "/api/settings", token=TOKENS["Creator"])
    assert s["version"]["note"] == ""
    status, versions = call(server, "GET", "/api/settings/versions", token=TOKENS["Creator"])
    assert {v["note"] for v in versions} == {""}
    status, versions = call(server, "GET", "/api/settings/versions", token=TOKENS["PowerUser"])
    assert "Methods for the example" in {v["note"] for v in versions}

    status, s = call(server, "GET", "/api/settings", token=TOKENS["PowerUser"])
    shipped = s["settings"]["allowance_percent"]["note"]
    status, _ = call(server, "PUT", "/api/settings", {"changes": {"allowance_percent": {
        "value": s["settings"]["allowance_percent"]["value"], "note": "Free text a configurator wrote"}}},
        TOKENS["PowerUser"])
    assert status == 200
    status, s = call(server, "GET", "/api/settings", token=TOKENS["PowerUser"])
    assert s["settings"]["allowance_percent"]["note"] == "Free text a configurator wrote"
    status, s = call(server, "GET", "/api/settings", token=TOKENS["Creator"])
    assert s["settings"]["allowance_percent"]["note"] == shipped


def test_repeated_failed_sign_ins_make_that_username_wait(server):
    for _ in range(5):
        status, _ = call(server, "POST", "/api/sign-in", {"username": "nobody1", "password": "wrong-password"})
        assert status == 401
    status, body = call(server, "POST", "/api/sign-in", {"username": "nobody1", "password": "wrong-password"})
    assert status == 429 and "minutes" in body["detail"]
    status, _ = call(server, "POST", "/api/sign-in", {"username": "admin1", "password": "example-pass-1"})
    assert status == 200


