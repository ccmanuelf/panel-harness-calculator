"""An export's file name through the real server: a name in another script downloads with a plain ASCII header instead
of failing, an accented name keeps its letters (and drops only its accents in the plain fallback), and the hand-off
JSON keeps the file name earlier versions gave it."""

import http.client
import json
from pathlib import Path
from urllib.parse import unquote

from app.settings_store import seed_settings

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "example-wire-list.csv"


def call(server, method, path, body=None):
    """Status, body and the content-disposition header as raw bytes, so a non-ASCII header shows as such."""
    host, port = server
    conn = http.client.HTTPConnection(host, port, timeout=60)
    try:
        conn.request(method, path, body=None if body is None else json.dumps(body),
                     headers={"content-type": "application/json"})
        response = conn.getresponse()
        data = response.read()
        raw = next((v for k, v in response.getheaders() if k.lower() == "content-disposition"), "")
        return response.status, data, raw.encode("latin-1")
    finally:
        conn.close()


def saved(server, name: str) -> int:
    status, _, _ = call(server, "PUT", "/api/settings", {"changes": {"method_by_product": {"value": {
        **seed_settings()["method_by_product"]["value"], "standard": "formboard"}}}, "note": ""})
    assert status == 200
    body = {"name": name, "product_type": "standard", "demand": 4, "plan_year": 2027, "length_unit": "ft",
            "wire_list": {"format": "text", "content": EXAMPLE.read_text(), "filename": "example-wire-list.csv"}}
    status, data, _ = call(server, "POST", "/api/runs", body)
    assert status == 201
    return json.loads(data)["id"]


def names(header: bytes) -> tuple[str, str]:
    """The plain filename and the filename* name (decoded) of an ASCII header."""
    text = header.decode("ascii")  # fails on a header that is not plain ASCII
    plain = text.split('filename="', 1)[1].split('"', 1)[0]
    full = unquote(text.split("filename*=UTF-8''", 1)[1]) if "filename*=" in text else plain
    return plain, full


def test_a_name_in_another_script_downloads_with_an_ascii_file_name(server):
    result_id = saved(server, "Линия 4")
    for kind in ("csv", "xlsx", "pdf", "json"):
        status, _, header = call(server, "GET", f"/api/results/{result_id}/export/{kind}")
        assert status == 200, kind
        plain, full = names(header)
        assert plain.isascii() and plain.startswith(f"result-{result_id}-") and plain.endswith(f".{kind}"), plain
        assert full == f"result-{result_id}-Линия-4.{kind}", full


def test_an_accented_name_keeps_its_letters_and_the_hand_off_keeps_its_file_name(server):
    result_id = saved(server, "Línea 4")
    for lang, word in (("en", "result"), ("es", "resultado")):
        for kind in ("csv", "xlsx", "pdf"):
            status, _, header = call(server, "GET", f"/api/results/{result_id}/export/{kind}?lang={lang}")
            assert status == 200, (lang, kind)
            assert names(header) == (f"{word}-{result_id}-Linea-4.{kind}", f"{word}-{result_id}-Línea-4.{kind}")
        # The hand-off JSON: the name earlier versions gave it ("result-<id>-Línea-4.json"), with its ASCII fallback.
        status, _, header = call(server, "GET", f"/api/results/{result_id}/export/json?lang={lang}")
        assert status == 200
        assert names(header) == (f"result-{result_id}-Linea-4.json", f"result-{result_id}-Línea-4.json")


def test_a_plain_ascii_name_gets_the_header_it_always_had(server):
    result_id = saved(server, "Line 4_b")
    status, _, header = call(server, "GET", f"/api/results/{result_id}/export/json")
    assert status == 200
    assert header == f'attachment; filename="result-{result_id}-Line-4_b.json"'.encode()
