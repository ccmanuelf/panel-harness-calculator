"""The public demo (CALCULATOR_DEMO=1), through a real server: each browser is its own visitor by an anonymous cookie,
nobody can lock the app or change the shared settings, the host names in CALCULATOR_ALLOWED_HOSTS answer, and a
one-run change gives the same figures as with the demo off. With the demo off every other test file runs unchanged.
"""

import hashlib
import http.client
import json
import socket
import threading
import time
from contextlib import contextmanager
from pathlib import Path

import pytest
import uvicorn

from app.main import create_app
from app.store import Meta, Store

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "example-wire-list.csv"
DEMO_HOST = "harness-demo.example.test"
METHODS = {"standard": "formboard", "back": "point_to_point", "swing_door": "point_to_point",
           "side": "point_to_point", "other": None}


@contextmanager
def serving(app):
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    running = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
    thread = threading.Thread(target=running.run, kwargs={"sockets": [listener]}, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not running.started:
        if not thread.is_alive() or time.monotonic() > deadline:
            raise RuntimeError("The demo server did not start")
        time.sleep(0.01)
    try:
        yield "127.0.0.1", listener.getsockname()[1]
    finally:
        running.should_exit = True
        thread.join(timeout=10)
        listener.close()


@pytest.fixture(scope="module")
def demo(site: Path, tmp_path_factory: pytest.TempPathFactory):
    url = f"sqlite:///{tmp_path_factory.mktemp('demo') / 'demo.db'}"
    with serving(create_app(site, url, demo=True, allowed_hosts=[DEMO_HOST])) as address:
        yield address


class Browser:
    """One visitor: keeps the cookie the server sets, as a browser does."""

    def __init__(self, server, host: str = DEMO_HOST) -> None:
        self.server, self.host, self.cookie = server, host, None

    def call(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection(*self.server, timeout=60)
        sent = {"host": self.host, "content-type": "application/json", **(headers or {})}
        if self.cookie:
            sent["cookie"] = self.cookie
        try:
            conn.request(method, path, body=None if body is None else json.dumps(body), headers=sent)
            response = conn.getresponse()
            data = response.read()
            set_cookie = response.getheader("set-cookie")
            if set_cookie:
                self.cookie = set_cookie.split(";")[0]
                self.last_set_cookie = set_cookie
            kind = response.getheader("content-type", "")
            return response.status, (json.loads(data) if kind.startswith("application/json") and data else data)
        finally:
            conn.close()


def run_body(**extra):
    body = {"name": "Demo order", "product_type": "standard", "demand": 4, "plan_year": 2027,
            "headcount": {"Engineering": 1, "Formboard area": 1, "Panel area": 1}, "estimated_elevations": 2,
            "labeling": "customer_file", "cutting": "manual", "length_unit": "ft",
            "wire_list": {"format": "text", "content": EXAMPLE.read_text(), "filename": "example-wire-list.csv"},
            "overrides": {"method_by_product": METHODS}}
    body.update(extra)
    return body


def test_a_visitor_is_a_poweruser_on_the_solo_demo_with_an_httponly_cookie(demo):
    a = Browser(demo)
    status, me = a.call("GET", "/api/me")
    assert status == 200
    assert (me["demo"], me["mode"], me["role"], me["configurator"], me["can_manage"]) == (True, "solo", "PowerUser",
                                                                                        True, False)
    assert a.last_set_cookie.startswith("calculator_visitor=")
    assert "HttpOnly" in a.last_set_cookie and "SameSite=Lax" in a.last_set_cookie
    assert "Secure" not in a.last_set_cookie  # plain http here
    status, _ = a.call("GET", "/api/me")
    assert status == 200 and a.cookie == a.last_set_cookie.split(";")[0]  # the same visitor: no new cookie


def test_the_cookie_is_secure_behind_an_https_proxy(demo):
    b = Browser(demo)
    status, _ = b.call("GET", "/api/me", headers={"x-forwarded-proto": "https"})
    assert status == 200 and "Secure" in b.last_set_cookie


def test_a_malformed_cookie_is_a_new_visitor(demo):
    b = Browser(demo)
    b.cookie = "calculator_visitor=not-a-visitor"
    b.call("GET", "/api/me")
    assert b.cookie != "calculator_visitor=not-a-visitor" and len(b.cookie.split("=", 1)[1]) == 43


def test_each_visitor_sees_only_its_own_results_and_last_inputs(demo):
    a, b = Browser(demo), Browser(demo)
    a.call("GET", "/api/me")
    b.call("GET", "/api/me")
    status, saved = a.call("POST", "/api/runs", run_body(name="A's order"))
    assert status == 201
    rid = saved["id"]

    status, mine = a.call("GET", "/api/results")
    assert status == 200 and rid in [r["id"] for r in mine]
    status, theirs = b.call("GET", "/api/results")
    assert status == 200 and rid not in [r["id"] for r in theirs]
    assert b.call("GET", f"/api/results/{rid}")[0] == 404
    for kind in ("csv", "xlsx", "pdf", "json"):
        assert b.call("GET", f"/api/results/{rid}/export/{kind}")[0] == 404
        assert a.call("GET", f"/api/results/{rid}/export/{kind}")[0] == 200
    assert b.call("GET", "/api/last-inputs") == (200, {})
    status, last = a.call("GET", "/api/last-inputs")
    assert status == 200 and last["name"] == "A's order"
    assert a.call("GET", f"/api/results/{rid}")[0] == 200

    # B saves too, and still sees only its own; A still sees its own.
    status, b_saved = b.call("POST", "/api/runs", run_body(name="B's order"))
    assert status == 201
    assert [r["id"] for r in b.call("GET", "/api/results")[1]] == [b_saved["id"]]
    assert b_saved["id"] not in [r["id"] for r in a.call("GET", "/api/results")[1]]


def test_the_visitor_id_shows_nowhere_and_the_reports_name_the_public_demo(demo):
    a = Browser(demo)
    a.call("GET", "/api/me")
    status, saved = a.call("POST", "/api/runs", run_body())
    assert status == 201
    visitor = a.cookie.split("=", 1)[1]
    hashed = hashlib.sha256(visitor.encode()).hexdigest()
    shown = [json.dumps(saved), json.dumps(a.call("GET", "/api/results")[1]), json.dumps(a.call("GET", "/api/me")[1])]
    for kind in ("csv", "json"):
        body = a.call("GET", f"/api/results/{saved['id']}/export/{kind}")[1]
        shown.append(body.decode() if isinstance(body, bytes) else json.dumps(body))
    for text in shown:
        assert visitor not in text and hashed not in text
    csv_en = a.call("GET", f"/api/results/{saved['id']}/export/csv")[1].decode()
    csv_es = a.call("GET", f"/api/results/{saved['id']}/export/csv?lang=es")[1].decode()
    assert "Run on the public demo" in csv_en and "this computer" not in csv_en
    assert "calculado en la demostración pública" in csv_es and "esta computadora" not in csv_es


def test_nobody_can_lock_the_demo_or_change_its_shared_settings(demo):
    a = Browser(demo)
    a.call("GET", "/api/me")
    no_accounts = "The public demo has no sign-in, accounts or team mode."
    for method, path, body in [
        ("POST", "/api/mode", {"mode": "team", "username": "boss", "password": "long enough"}),
        ("POST", "/api/sign-in", {"username": "boss", "password": "long enough"}),
        ("POST", "/api/sign-out", None),
        ("GET", "/api/users", None),
        ("POST", "/api/users", {"username": "boss", "password": "long enough", "role": "Admin"}),
        ("PATCH", "/api/users/1", {"role": "Admin"}),
    ]:
        assert a.call(method, path, body) == (403, {"detail": no_accounts}), path
    status, body = a.call("POST", "/api/mode?lang=es", {"mode": "team"})
    assert (status, body["detail"]) == (403, "La demostración pública no tiene inicio de sesión, cuentas ni modo de "
                                             "equipo.")

    change = {"changes": {"method_by_product": {"value": METHODS}}, "note": "a visitor's change"}
    status, body = a.call("PUT", "/api/settings", change)
    assert status == 403 and body["detail"].startswith("The public demo keeps its settings as they are")
    status, body = a.call("PUT", "/api/settings?lang=es", change)
    assert status == 403 and body["detail"].startswith("La demostración pública conserva sus ajustes")
    status, settings = a.call("GET", "/api/settings")
    assert (settings["version"]["id"], settings["editable"]) == (1, False)
    assert settings["settings"]["rates"]["value"]  # a PowerUser still sees every setting, rates included
    assert a.call("GET", "/api/me")[1]["mode"] == "solo"


def test_the_demo_answers_its_own_host_and_refuses_an_unknown_one(demo):
    assert Browser(demo, DEMO_HOST).call("GET", "/api/health") == (200, {"status": "ok"})
    assert Browser(demo, "127.0.0.1").call("GET", "/api/health")[0] == 200
    assert Browser(demo, "localhost").call("GET", "/api/health")[0] == 200
    assert Browser(demo, "elsewhere.example.test").call("GET", "/api/health")[0] == 400


def test_a_one_run_change_gives_the_same_figures_as_with_the_demo_off(demo, server):
    status, on = Browser(demo).call("POST", "/api/preview", run_body())
    assert status == 200
    conn = http.client.HTTPConnection(*server, timeout=60)
    conn.request("POST", "/api/preview", body=json.dumps(run_body()), headers={"content-type": "application/json"})
    response = conn.getresponse()
    off = json.loads(response.read())
    conn.close()
    assert response.status == 200
    assert on["result"]["total_minutes"] == pytest.approx(224.994441, abs=1e-6)  # the SPEC's known answer
    assert on["result"] == off["result"] and on["math"] == off["math"]
    marked = [d for d in on["differs_from_default"] if d["key"] == "method_by_product"]
    assert marked and marked[0]["one_run"] is True


def test_the_demo_is_solo_even_where_the_stored_mode_says_team(site: Path, tmp_path: Path):
    url = f"sqlite:///{tmp_path / 'team.db'}"
    store = Store(url)
    with store.session() as s:
        s.get(Meta, "mode").value = "team"
        s.commit()
    with serving(create_app(site, url, demo=True, allowed_hosts=[])) as address:
        status, me = Browser(address, "127.0.0.1").call("GET", "/api/me")
    assert status == 200 and (me["mode"], me["signed_in"], me["role"]) == ("solo", True, "PowerUser")


@pytest.mark.parametrize("switch, demo_on", [("1", True), ("0", False), ("", False)])
def test_the_switch_and_the_hosts_come_from_the_environment(site: Path, tmp_path: Path, monkeypatch, switch, demo_on):
    monkeypatch.setenv("CALCULATOR_DEMO", switch)
    monkeypatch.setenv("CALCULATOR_ALLOWED_HOSTS", f" {DEMO_HOST} , other.example.test")
    with serving(create_app(site, f"sqlite:///{tmp_path / 'env.db'}")) as address:
        status, me = Browser(address, "127.0.0.1").call("GET", "/api/me")
        host_status = Browser(address, DEMO_HOST).call("GET", "/api/health")[0]
        other_status = Browser(address, "other.example.test").call("GET", "/api/health")[0]
    assert status == 200 and me["demo"] is demo_on
    # The extra names answer only on the demo; with it off the app answers to this machine's own names, as before.
    assert (host_status, other_status) == ((200, 200) if demo_on else (400, 400))
