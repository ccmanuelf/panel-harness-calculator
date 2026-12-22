"""A store saved before the crew and the units in a job (the Dec 20 seed): through the real server, it reads as today's
settings without a change nobody made, and its note in today's wording, which the Spanish page translates."""

import http.client
import json

from app.api import RETIRED_WORDS
from app.settings_store import seed_settings
from app.store import SettingsVersion, Store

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
    assert RETIRED_WORDS["run_defaults"]["note"] == [DEC_20["note"]]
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
    assert answer["settings"]["run_defaults"]["value"] == today["value"]
    assert answer["differs_from_default"] == []


def test_a_note_someone_wrote_stays_as_written():
    from app.api import with_seed
    mine = seed_settings()
    mine["run_defaults"]["note"] = "Our own note."
    assert with_seed(mine)["run_defaults"]["note"] == "Our own note."
