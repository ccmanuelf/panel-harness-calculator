"""The public demo's limits (CALCULATOR_DEMO=1), through a real server: it keeps each visitor's newest runs and a cap
in all, leaves a long wire list out of the last inputs, takes a smaller request, limits requests per client on the
routes that calculate, save or export, runs a few heavy jobs at a time, refuses a list with too many different codes,
and sends HSTS and a Secure cookie. With the demo off none of them applies (the last test of each kind checks)."""

import http.client
import json
import threading
import time
from pathlib import Path

import pytest
from conftest import serving
from sqlalchemy import func, select
from test_public_demo import DEMO_HOST, Browser, run_body

from app import api
from app.demo import DemoLimits, HeavyJobs, RateLimiter, client_of
from app.main import create_app
from app.store import LastInputs, SavedResult, Store, VisitorResult

SAMPLE = Path(__file__).resolve().parents[2] / "examples" / "sample-control-cabinet.csv"
EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "example-wire-list.csv"
SMALL = DemoLimits(runs_per_visitor=3, runs_total=5, requests_per_minute=10_000, last_list_bytes=1_000)
HSTS = "max-age=31536000"


@pytest.fixture(scope="module")
def small(site: Path, tmp_path_factory: pytest.TempPathFactory):
    """A demo whose storage caps are small enough to reach in a test; its other limits are the shipped ones."""
    url = f"sqlite:///{tmp_path_factory.mktemp('small') / 'demo.db'}"
    with serving(create_app(site, url, demo=True, allowed_hosts=[DEMO_HOST], demo_limits=SMALL)) as address:
        yield address, Store(url)


def raw(server, method, path, headers, body=b""):
    conn = http.client.HTTPConnection(*server, timeout=60)
    try:
        conn.request(method, path, body=body, headers={"host": DEMO_HOST, **headers})
        response = conn.getresponse()
        return response.status, dict(response.getheaders()), response.read()
    finally:
        conn.close()


def saved(browser: Browser, n: int, **extra) -> list[int]:
    ids = []
    for i in range(n):
        status, view = browser.call("POST", "/api/runs", run_body(**{"name": f"run {i}", **extra}))
        assert status == 201
        ids.append(view["id"])
    return ids


# ----- storage -------------------------------------------------------------------------------------------------------

def test_the_demo_keeps_each_visitors_newest_runs_and_a_cap_in_all(small):
    server, store = small
    a, b, c = Browser(server), Browser(server), Browser(server)
    a_ids = saved(a, 4)
    assert [r["id"] for r in a.call("GET", "/api/results")[1]] == a_ids[:0:-1]  # the newest 3, newest first
    assert a.call("GET", f"/api/results/{a_ids[0]}")[0] == 404
    b_ids = saved(b, 2)
    c_ids = saved(c, 1)  # a sixth run on the demo: the oldest one still kept, A's second, goes
    assert [r["id"] for r in a.call("GET", "/api/results")[1]] == a_ids[:1:-1]
    assert [r["id"] for r in b.call("GET", "/api/results")[1]] == b_ids[::-1]
    assert [r["id"] for r in c.call("GET", "/api/results")[1]] == c_ids
    with store.session() as s:
        assert s.scalar(select(func.count()).select_from(SavedResult)) == SMALL.runs_total
        assert s.scalar(select(func.count()).select_from(VisitorResult)) == SMALL.runs_total


def test_a_visitor_whose_runs_all_went_loses_its_last_inputs_too(small):
    server, store = small
    d = Browser(server)
    saved(d, 1, name="D's order")
    assert d.call("GET", "/api/last-inputs")[1]["name"] == "D's order"
    saved(Browser(server), 3)
    saved(Browser(server), 2)  # D's one run is now the oldest of more than five
    assert d.call("GET", "/api/results")[1] == []
    assert d.call("GET", "/api/last-inputs") == (200, {})
    with store.session() as s:
        visitors = set(s.scalars(select(VisitorResult.visitor)))
        assert set(s.scalars(select(LastInputs.who))) <= visitors


def test_a_long_wire_list_is_left_out_of_the_last_inputs(small):
    server, _ = small
    e = Browser(server)
    saved(e, 1, name="short")
    assert e.call("GET", "/api/last-inputs")[1]["wire_list"]["content"] == EXAMPLE.read_text()
    long_list = {"format": "text", "content": SAMPLE.read_text(), "filename": "sample-control-cabinet.csv"}
    status, view = e.call("POST", "/api/runs", run_body(name="long", wire_list=long_list))
    assert status == 201 and view["result"]["total_minutes"] > 0
    last = e.call("GET", "/api/last-inputs")[1]
    assert last["name"] == "long" and last["wire_list"]["content"] == ""  # the page opens on the sample next time
    assert last["wire_list"]["filename"] == "sample-control-cabinet.csv"


# ----- the request ---------------------------------------------------------------------------------------------------

def test_the_demo_refuses_a_request_over_2_mb_in_the_page_language(small, server):
    server_demo, _ = small
    big = {"content-type": "application/json", "content-length": "3000000"}
    status, headers, body = raw(server_demo, "POST", "/api/runs", big)
    assert (status, json.loads(body)) == (413, {"detail": "The request is over 2 MB."})
    assert headers["strict-transport-security"] == HSTS
    status, _, body = raw(server_demo, "POST", "/api/runs", big | {"x-page-language": "es"})
    assert (status, json.loads(body)) == (413, {"detail": "La solicitud pasa de 2 MB."})
    # A chunked body, which has no Content-Length, is counted as it arrives.
    conn = http.client.HTTPConnection(*server_demo, timeout=60)
    conn.request("POST", "/api/runs?lang=es", body=iter([b" " * 1_000_000] * 2 + [b" " * 1000]), encode_chunked=True,
                 headers={"host": DEMO_HOST, "content-type": "application/json", "transfer-encoding": "chunked"})
    response = conn.getresponse()
    assert (response.status, json.loads(response.read())) == (413, {"detail": "La solicitud pasa de 2 MB."})
    conn.close()
    # With the demo off the limit stays 12 MB: the same 3 MB declaration reaches the app.
    host = {"host": f"127.0.0.1:{server[1]}"}
    status, _, body = raw(server, "POST", "/api/runs", big | host, b"x" * 3_000_000)
    assert status == 422  # read, then refused as not JSON, not for its size


def test_hsts_on_every_demo_response_and_a_secure_cookie_over_plain_http(small, server):
    server_demo, _ = small
    for path in ("/", "/api/me", "/api/results/999999"):
        status, headers, _ = raw(server_demo, "GET", path, {})
        assert headers["strict-transport-security"] == HSTS, path
    status, headers, _ = raw(server_demo, "GET", "/api/me", {})
    assert "; Secure" in headers["set-cookie"]  # plain http here: the demo itself is only served over https
    status, headers, _ = raw(server, "GET", "/api/me", {"host": "127.0.0.1"})
    assert status == 200 and "strict-transport-security" not in headers and "set-cookie" not in headers


def test_the_demo_refuses_a_list_with_more_than_500_different_codes(small, server):
    server_demo, _ = small
    header = "From device,To device,Gauge,Qty,Route inside,From terminal type"
    many_gauges = header + "\n" + "".join(f"A{n},B{n},{n},1,2,FERR-18\n" for n in range(501))
    many_codes = header + "\n" + "".join(f"A{n},B{n},14,1,2,T-{n}\n" for n in range(501))
    for content in (many_gauges, many_codes):
        body = run_body(wire_list={"format": "text", "content": content, "filename": "many.csv"})
        status, out = Browser(server_demo).call("POST", "/api/preview?lang=es", body)
        assert (status, out["detail"]) == (422, "La demostración pública admite como máximo 500 calibres distintos y 500 "
                                                "códigos de terminal distintos en una lista de cables.")
        conn = http.client.HTTPConnection(*server, timeout=60)
        conn.request("POST", "/api/preview", body=json.dumps(body), headers={"content-type": "application/json"})
        response = conn.getresponse()
        response.read()
        conn.close()
        assert response.status == 200  # with the demo off, the same list runs
    exactly = header + "\n" + "".join(f"A{n},B{n},{n},1,2,FERR-18\n" for n in range(500))
    body = run_body(wire_list={"format": "text", "content": exactly, "filename": "500.csv"})
    assert Browser(server_demo).call("POST", "/api/preview", body)[0] == 200


# ----- requests per client -------------------------------------------------------------------------------------------

def test_a_client_past_its_requests_per_minute_waits_in_the_page_language(site: Path, tmp_path: Path):
    url = f"sqlite:///{tmp_path / 'rate.db'}"
    limits = DemoLimits(requests_per_minute=3, previews_per_minute=2)
    with serving(create_app(site, url, demo=True, allowed_hosts=[DEMO_HOST], demo_limits=limits)) as address:
        a = Browser(address)
        proxy = lambda first: {"x-forwarded-for": f"{first}, 203.0.113.7"}  # noqa: E731 (what the host's proxy sends)
        status, view = a.call("POST", "/api/runs", run_body(), headers=proxy("198.51.100.1"))
        assert status == 201
        assert a.call("GET", f"/api/results/{view['id']}/export/csv", headers=proxy("198.51.100.2"))[0] == 200
        assert a.call("POST", "/api/runs", run_body(), headers=proxy("198.51.100.3"))[0] == 201
        # The previews have their own budget: two here.
        assert a.call("POST", "/api/preview", run_body(), headers=proxy("198.51.100.4"))[0] == 200
        assert a.call("POST", "/api/preview", run_body(), headers=proxy("198.51.100.5"))[0] == 200
        # The next one from the same proxy-seen address, whatever the client wrote before it, waits.
        status, headers, body = raw(address, "POST", "/api/preview?lang=es",
                                    {"content-type": "application/json", "cookie": a.cookie,
                                     **proxy("198.51.100.4")}, json.dumps(run_body()).encode())
        assert (status, json.loads(body)["detail"]) == (429, "Demasiadas solicitudes desde su dirección en un minuto. "
                                                             "Espere un minuto y vuelva a intentarlo.")
        assert headers["retry-after"] == "60" and headers["strict-transport-security"] == HSTS
        status, body = a.call("GET", f"/api/results/{view['id']}/export/pdf", headers=proxy("x"))
        assert (status, body["detail"]) == (429, "Too many requests from your address in one minute. Wait a minute and "
                                                 "try again.")
        # Reading is not limited, and another address has its own count.
        assert a.call("GET", "/api/results", headers=proxy("x"))[0] == 200
        assert a.call("POST", "/api/preview", run_body(), headers={"x-forwarded-for": "203.0.113.8"})[0] == 200


def test_the_rate_table_counts_a_window_and_drops_idle_clients():
    now = [0.0]
    limiter = RateLimiter(2, window=60, max_clients=3, clock=lambda: now[0])
    assert [limiter.allow("a") for _ in range(3)] == [True, True, False]
    now[0] = 61
    assert limiter.allow("a")  # a new minute
    for client in ("b", "c", "d", "e"):
        limiter.allow(client)
    assert len(limiter.hits) == 3 and "a" not in limiter.hits  # never more than max_clients, the longest idle out
    now[0] = 200
    limiter.allow("f")
    assert list(limiter.hits) == ["f"]  # idle past the window: dropped


def test_the_client_is_the_last_forwarded_address_else_the_socket():
    scope = {"headers": [(b"x-forwarded-for", b"10.0.0.1, 192.0.2.5")], "client": ("127.0.0.1", 5000)}
    assert client_of(scope) == "192.0.2.5"
    scope["headers"].append((b"x-forwarded-for", b"192.0.2.9"))
    assert client_of(scope) == "192.0.2.9"
    assert client_of({"headers": [], "client": ("127.0.0.1", 5000)}) == "127.0.0.1"


# ----- one heavy job at a time ---------------------------------------------------------------------------------------

def test_heavy_jobs_queue_instead_of_running_side_by_side(site: Path, tmp_path: Path, monkeypatch):
    running, most, lock = [0], [0], threading.Lock()

    def slow(real):
        def wrapped(*args, **kwargs):
            with lock:
                running[0] += 1
                most[0] = max(most[0], running[0])
            try:
                time.sleep(0.3)
                return real(*args, **kwargs)
            finally:
                with lock:
                    running[0] -= 1
        return wrapped

    monkeypatch.setattr(api, "parse_text", slow(api.parse_text))
    monkeypatch.setattr(api, "export", slow(api.export))
    url = f"sqlite:///{tmp_path / 'heavy.db'}"
    limits = DemoLimits(heavy_jobs=1)
    with serving(create_app(site, url, demo=True, allowed_hosts=[DEMO_HOST], demo_limits=limits)) as address:
        a = Browser(address)
        rid = a.call("POST", "/api/runs", run_body())[1]["id"]
        statuses = []

        def ask(method, path, body=None):
            statuses.append(Browser(address).call(method, path, body)[0] if body else a.call(method, path)[0])

        jobs = [threading.Thread(target=ask, args=("POST", "/api/preview", run_body())) for _ in range(3)]
        jobs += [threading.Thread(target=ask, args=("GET", f"/api/results/{rid}/export/{kind}")) for kind in
                 ("pdf", "xlsx")]
        for job in jobs:
            job.start()
        for job in jobs:
            job.join()
    assert statuses.count(200) == 5 and most[0] == 1  # every one answered, one at a time


def test_with_the_demo_off_heavy_jobs_have_no_gate():
    off = HeavyJobs(None)
    with off.one(), off.one(), off.one():
        pass
    two = HeavyJobs(2)
    with two.one(), two.one():
        assert not two.gate.acquire(blocking=False)  # a third waits


# ----- review findings, fixed once (2026-12-25) ----------------------------------------------------------------------

def test_previews_have_their_own_budget_of_300_a_minute_and_leave_saving_its_60(site: Path, tmp_path: Path):
    """The live preview fires after each pause in typing: past 60 previews a minute the person can still save, and a
    preview past its own 300 waits with the same message."""
    url = f"sqlite:///{tmp_path / 'previews.db'}"
    with serving(create_app(site, url, demo=True, allowed_hosts=[DEMO_HOST])) as address:  # the shipped limits
        a = Browser(address)
        small = run_body(wire_list={"format": "text", "content": "From device,To device,Gauge,Qty,Route inside\n"
                                                                 "A,B,14,1,2\n", "filename": "one.csv"})
        statuses = [a.call("POST", "/api/preview", small)[0] for _ in range(61)]
        assert statuses == [200] * 61  # past 60 a minute
        assert a.call("POST", "/api/runs", small)[0] == 201  # saving keeps its own 60
        statuses = [a.call("POST", "/api/preview", small)[0] for _ in range(239)]
        assert statuses == [200] * 239  # 300 previews in all
        status, body = a.call("POST", "/api/preview?lang=es", small)
        assert (status, body["detail"]) == (429, "Demasiadas solicitudes desde su dirección en un minuto. Espere un "
                                                 "minuto y vuelva a intentarlo.")
        assert a.call("POST", "/api/runs", small)[0] == 201  # and saving still has its own


def test_a_request_waiting_for_a_heavy_job_holds_no_pooled_connection(site: Path, tmp_path: Path, monkeypatch):
    """While requests wait their turn for the heavy-job slot, none of them holds a database connection, so a long
    wait can't run the pool dry (a pool timeout would answer 500)."""
    stores, gates = [], []

    class Seen(Store):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            stores.append(self)

    class Gate(HeavyJobs):
        def __init__(self, n):
            super().__init__(n)
            gates.append(self)

    monkeypatch.setattr("app.main.Store", Seen)
    monkeypatch.setattr(api, "HeavyJobs", Gate)
    url = f"sqlite:///{tmp_path / 'pool.db'}"
    with serving(create_app(site, url, demo=True, allowed_hosts=[DEMO_HOST], demo_limits=DemoLimits(heavy_jobs=1))
                 ) as address:
        a = Browser(address)
        rid = a.call("POST", "/api/runs", run_body())[1]["id"]
        pool = stores[0].engine.pool
        statuses = []

        def ask(method, path, body=None):
            statuses.append(Browser(address).call(method, path, body)[0] if body else a.call(method, path)[0])

        jobs = [threading.Thread(target=ask, args=("POST", path, run_body())) for path in ("/api/preview",) * 3
                + ("/api/runs",) * 2]
        jobs += [threading.Thread(target=ask, args=("GET", f"/api/results/{rid}/export/{kind}")) for kind in
                 ("pdf", "xlsx")]
        assert gates[0].gate.acquire(timeout=5)  # the one slot taken: every job below waits for it
        try:
            for job in jobs:
                job.start()
            time.sleep(1.5)
            assert all(job.is_alive() for job in jobs)  # all of them waiting
            assert pool.checkedout() == 0
        finally:
            gates[0].gate.release()
        for job in jobs:
            job.join()
    assert sorted(statuses) == [200] * 5 + [201] * 2


def test_the_wire_list_grids_reading_shares_the_previews_budget(site: Path, tmp_path: Path):
    """The grid reads the list as the person types, as the live preview works it out: both count against the
    preview's budget, and past it either one waits with the same message."""
    url = f"sqlite:///{tmp_path / 'grid.db'}"
    with serving(create_app(site, url, demo=True, allowed_hosts=[DEMO_HOST],
                            demo_limits=DemoLimits(previews_per_minute=3))) as address:
        a = Browser(address)
        small = run_body(wire_list={"format": "text", "content": "From device,To device,Gauge,Qty,Route inside\n"
                                                                 "A,B,14,1,2\n", "filename": ""})
        assert a.call("POST", "/api/preview", small)[0] == 200
        assert a.call("POST", "/api/wire-list", small["wire_list"])[0] == 200
        assert a.call("POST", "/api/preview", small)[0] == 200
        status, body = a.call("POST", "/api/wire-list", small["wire_list"])
        assert (status, body["detail"]) == (429, "Too many requests from your address in one minute. Wait a minute "
                                                 "and try again.")
