"""The calculator's HTTP API. Every route reads who is asking first; what comes back depends on that role."""

from __future__ import annotations

import base64
import binascii
import contextlib
import copy
import math
import unicodedata
from datetime import date
from urllib.parse import quote
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select

from . import APP_VERSION, mathview, words
from .access import (DUMMY_HASH, ROLES, SignInGuard, Who, hash_password, new_sign_in, password_matches, require,
                     settings_for, strip_costs, token_hash, users, who_is_asking)
from .demo import DemoLimits, HeavyJobs
from .engine.calc import MissingSetting, calculate, first_row_warnings
from .engine.wirelist import WireListError, parse_text, parse_xlsx, table_of, text_table, xlsx_table
from .exports import EXPORTS, export
from .sample import apply_sample
from .settings_store import bounds, seed_settings
from .store import (LastInputs, Meta, SavedResult, SettingsVersion, SignIn, Store, User, VisitorResult, keep_newest,
                    stamp)

# The public demo's refusals (CALCULATOR_DEMO=1): nobody can lock the app or change what every visitor shares.
DEMO_NO_ACCOUNTS = "The public demo has no sign-in, accounts or team mode."
DEMO_SETTINGS_KEPT = ("The public demo keeps its settings as they are: change a value for your own run only, under "
                      "Changes for this run only on Calculate.")

SOURCE_TAGS = ("default", "entered", "table", "measured", "mapped", "derived", "estimated")
MAX_UPLOAD_BYTES = 5_000_000


class WireListIn(BaseModel):
    format: Literal["text", "xlsx"]
    content: str = Field(max_length=2 * MAX_UPLOAD_BYTES)
    filename: str = Field(default="", max_length=200)


Headcount = Annotated[float, Field(ge=0, le=10_000, allow_inf_nan=False)]
AreaName = Annotated[str, Field(max_length=100)]


ONE_LINE = r"^[^\x00-\x1f\x7f]*$"  # one line of text: a line break would break the PDF footer and sheet headings


class RunIn(BaseModel):
    """One run's inputs. Only the wire list is required: a blank field takes its default from the run defaults (and
    the plan year from today's date), and the result lists every value that came from a default."""
    name: str = Field(default="", max_length=200)
    # What the numbers are for (the owner, Dec 22): optional, never calculated with, named on the answer and exports.
    product: str = Field(default="", max_length=120, pattern=ONE_LINE)
    description: str = Field(default="", max_length=240, pattern=ONE_LINE)
    product_type: str | None = Field(default=None, max_length=100)
    demand: float | None = Field(default=None, gt=0, le=1_000_000, allow_inf_nan=False)
    plan_year: int | None = Field(default=None, ge=2000, le=2100)
    headcount: dict[AreaName, Headcount | None] = Field(default={}, max_length=50)
    estimated_elevations: float | None = Field(default=None, ge=0, le=1_000_000, allow_inf_nan=False)
    estimated_jumpers: float | None = Field(default=None, ge=0, le=1_000_000, allow_inf_nan=False)
    labeling: str | None = Field(default=None, max_length=100)
    cutting: str | None = Field(default=None, max_length=100)
    crew: Literal["learning", "experienced"] | None = None
    job_units: int | None = Field(default=None, ge=1, le=1_000_000)
    length_unit: Literal["ft", "m"] = "ft"
    wire_list: WireListIn
    overrides: dict[str, object] = {}
    # The sample cabinet, untouched: it carries its own method for this run (sample.py). The page drops it on any change.
    sample: bool = False


class SettingChange(BaseModel):
    value: object
    source: str | None = None
    note: str | None = Field(default=None, max_length=1000)


class SettingsIn(BaseModel):
    changes: dict[str, SettingChange]
    note: str = Field(default="", max_length=500)


class SignInIn(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=200)


class ModeIn(BaseModel):
    mode: Literal["solo", "team"]
    username: str | None = Field(default=None, max_length=64)
    password: str | None = Field(default=None, max_length=200)


class UserIn(BaseModel):
    username: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9._-]+$")
    password: str = Field(min_length=8, max_length=200)
    role: Literal["Reader", "Creator", "PowerUser", "Admin"]


class UserChange(BaseModel):
    role: Literal["Reader", "Creator", "PowerUser", "Admin"] | None = None
    password: str | None = Field(default=None, min_length=8, max_length=200)
    active: bool | None = None


def _json_kind(v) -> str:
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, (int, float)):
        return "number"
    return type(v).__name__


def shape_problem(old, new) -> str | None:
    """Why ``new`` can't replace ``old``, or None. A blank (None) is always allowed; the run names a blank it needs.

    A dict whose values all share one kind (rates per area, a method per product type) takes new keys of that kind;
    any other dict keeps the kind of each key it already has. A list's item keeps the shape of the old item with its
    id, or else of an old item with the same keys, or else of the first item; method steps differ row by row (minutes
    as a number, per product type or a setting's name, or a percent line), so each row is checked against its own.
    """
    if old is None or new is None:
        return None
    if _json_kind(old) != _json_kind(new):
        return "the new value is not the same kind as the old"
    if isinstance(new, float) and not math.isfinite(new):
        return "a number must be finite"
    if isinstance(old, dict):
        samples = [v for v in old.values() if v is not None]
        uniform = samples and len({_json_kind(v) for v in samples}) == 1 and all(
            not isinstance(v, dict) or v.keys() == samples[0].keys() for v in samples)
        for key, value in new.items():
            template = old.get(key, samples[0] if uniform else None)  # a new key with nothing to compare passes
            problem = shape_problem(template, value)
            if problem:
                return f"{key}: {problem}"
    if isinstance(old, list) and old:
        for item in new:
            problem = shape_problem(_list_template(old, item), item)
            if problem:
                return problem
    return None


def _finite_throughout(value) -> bool:
    """No NaN or infinity anywhere inside the value, also under a key whose old value is blank."""
    stack = [value]
    while stack:
        v = stack.pop()
        if isinstance(v, float) and not math.isfinite(v):
            return False
        if isinstance(v, dict):
            stack.extend(v.values())
        elif isinstance(v, list):
            stack.extend(v)
    return True


def check_setting(key: str, name: str, old, new, *, bounded: bool = False) -> None:
    """Refuses (422) a value that can't replace the setting's: not finite anywhere or of another shape, everywhere;
    and with ``bounded`` (the public demo's one-run changes), for a setting that sizes a loop (settings_store.bounds),
    outside its shipped bounds. Locally a value past them is the person's own choice."""
    problem = "a number must be finite" if not _finite_throughout(new) else shape_problem(old, new)
    if problem:
        raise HTTPException(422, f"{name}: {problem}.")
    bound = bounds(key) if bounded else None
    if bound and isinstance(new, (int, float)) and not isinstance(new, bool) and not bound[0] <= new <= bound[1]:
        low, high = bound
        raise HTTPException(422, f"{name}: the value must be from {low:g} to {high:g}.")


def _list_template(old: list, item):
    """The old item a new list item is checked against: the one with its id, or with its keys, or the first."""
    if isinstance(item, dict):
        if "id" in item:
            for o in old:
                if isinstance(o, dict) and o.get("id") == item["id"]:
                    return o
        for o in old:
            if isinstance(o, dict) and o.keys() == item.keys():
                return o
    return old[0]


def differs_from_default(settings: dict, overrides: dict) -> list[dict]:
    """The settings the run used that differ from the shipped defaults. A one-run change is marked one_run; the
    sample's own method (sample.py) is a one-run change too, with the scope "sample" and the product type it set as
    sample_key, the one entry inside the setting that changed for this run only."""
    seed = seed_settings()
    out = []
    for key, entry in settings.items():
        default = seed.get(key, {}).get("value")
        if entry["value"] != default:
            d = {"key": key, "name": entry["name"], "unit": entry.get("unit", ""), "default": default,
                 "value": entry["value"], "one_run": key in overrides, "cost": bool(entry.get("cost"))}
            if entry.get("source") == "sample":
                d |= {"one_run": True, "scope": "sample", "sample_key": entry["sample_key"]}
            out.append(d)
    return out


UNITS = Literal["us", "metric"]
LANGS = Literal["en", "es"]
# A blank run name is stored as "" since Dec 23 and reads as "Untitled run" in the page's language (words.UNTITLED);
# earlier versions stored these English words, which read the same way.
NAMELESS = words.UNTITLED[0]


# Shipped wordings a later version replaced, by setting and field. A store saved before the change still holds the
# old wording; it is shown in the current one, so the page and the reports can show it in either language. The list
# holds only shipped wordings, so a wording a PowerUser or Admin wrote stays as written unless it repeats a retired one
# word for word.
RETIRED_WORDS = {
    "run_defaults": {"note": ["A blank field on the Run screen takes these: one unit a week, one person per area, the "
                              "first product type and the first labeling and cutting methods. The result lists every "
                              "value that came from here.",
                              # Dec 24: the tab is "Calculate", so the note names it.
                              "A blank field on the Run screen takes these: one unit a week, one person per area, the "
                              "first product type, the first labeling and cutting methods, a learning crew and one "
                              "unit in the job. The result lists every value that came from here."],
                     "unit": ["used when the Run screen leaves a field blank"]},
    # Jan 1, 2027: the point-to-point wiring step joined the steps an experienced crew does faster.
    "experienced_crew_steps": {"note": ["The per-wire handling steps an experienced crew does faster. Engineering, "
                                        "mounting and the wiring step are left out until a published or measured "
                                        "figure checks them. Add a step's id to include it."]},
}

# Shipped values a later version replaced. A store that still holds one word for word with its shipped source (nobody
# changed it) reads the current shipped value, so a run takes today's default; a value a PowerUser or Admin saved,
# the old one included, carries the source "entered" (or the one they picked) and stays as set. A saved result keeps
# the settings its run took.
RETIRED_VALUES = {
    # Jan 1, 2027 (the owner: "Sample experienced"): the point-to-point wiring step joined the experienced crew's steps.
    "experienced_crew_steps": [{"formboard": ["kit_cut", "trim_excess", "fit_crimp", "lacing", "buzz_test"],
                                "point_to_point": ["trim_fit_crimp", "buzz_test"]}],
}

# Entries a later version added inside a setting's value, each with the value a run takes while the entry is missing
# (resolve's fallback). A store saved before then gets the entry's shipped value, so the setting does not read as
# changed for an entry nobody set; a result saved on such a store reads the entry as the fallback its run took.
GROWN_VALUES = {"run_defaults": {"crew": "learning", "job_units": 1}}


def with_seed(settings: dict) -> dict:
    """A store made before a setting was added gets that setting's shipped default, so a run never meets a missing
    setting; an entry a later version added inside a value gets its shipped value; a shipped value a later version
    replaced, still held unchanged, reads as the current one; a shipped name, unit or note a later version reworded
    reads in its current wording."""
    seed = seed_settings()
    for key, entry in seed.items():
        settings.setdefault(key, entry)
    for key, entries in GROWN_VALUES.items():
        value = settings.get(key, {}).get("value")
        if isinstance(value, dict):
            for entry in entries:
                value.setdefault(entry, seed[key]["value"][entry])
    for key, old in RETIRED_VALUES.items():
        entry = settings.get(key, {})
        if entry.get("value") in old and entry.get("source") == seed[key].get("source"):
            entry["value"] = copy.deepcopy(seed[key]["value"])
    for key, fields in RETIRED_WORDS.items():
        for field, old in fields.items():
            if key in settings and settings[key].get(field) in old:
                settings[key][field] = seed[key][field]
    return settings


def grown_filled(differs: list[dict]) -> list[dict]:
    """A saved result's settings that differ, as read today: an entry a later version added inside a value (GROWN_VALUES)
    and that the result's value or default lacks takes the value its run took while the entry was missing (resolve's
    fallback), so a result saved on a store from before that entry lists no change nobody made. Display only: the
    saved row is never changed."""
    out = []
    for d in differs:
        entries = GROWN_VALUES.get(d.get("key"), {})
        if entries and isinstance(d.get("value"), dict) and isinstance(d.get("default"), dict):
            fill = lambda v: v | {e: taken for e, taken in entries.items() if e not in v}  # noqa: E731
            d = d | {"value": fill(d["value"]), "default": fill(d["default"])}
            if d["value"] == d["default"]:
                continue
        out.append(d)
    return out


def resolve(body: RunIn, settings: dict) -> tuple[dict, list[dict]]:
    """The run's inputs with every blank field filled from the run defaults (the plan year from today's date), and
    the list of values that came from a default, so the result can name each one."""
    defaults = settings["run_defaults"]["value"]
    fallback = GROWN_VALUES["run_defaults"]  # what a run takes for an entry a store from before it lacks
    used: list[dict] = []

    def take(key: str, typed, fallback, unit: str = ""):
        if typed is not None and typed != "":
            return typed
        used.append({"key": key, "value": fallback, "unit": unit})
        return fallback

    product_type = take("product_type", body.product_type, defaults.get("product_type"))
    method = (settings["method_by_product"]["value"] or {}).get(product_type)
    areas = list(dict.fromkeys((settings["area_map"]["value"].get(method) or {}).values())) if method else []
    headcount = {k: v for k, v in body.headcount.items() if v is not None}
    for area in areas:
        if area not in headcount and defaults.get("headcount") is not None:
            headcount[area] = defaults["headcount"]
            used.append({"key": f"headcount:{area}", "value": defaults["headcount"], "unit": "people"})
    run = {
        "product_type": product_type,
        "demand": take("demand", body.demand, defaults.get("demand"), "units per week"),
        "plan_year": take("plan_year", body.plan_year, date.today().year),
        "labeling": take("labeling", body.labeling, defaults.get("labeling")),
        "cutting": take("cutting", body.cutting, defaults.get("cutting")),
        "crew": take("crew", body.crew, defaults.get("crew", fallback["crew"])),
        "job_units": take("job_units", body.job_units, defaults.get("job_units", fallback["job_units"]), "units"),
        "headcount": headcount,
        "estimated_elevations": body.estimated_elevations,
        "estimated_jumpers": body.estimated_jumpers,
    }
    return run, used


def view_of(row: SavedResult | None, who: Who, lang: str = "en", units: str = "us", *, preview: dict | None = None) -> dict:
    """A result as this person may see it, with the math behind every number and the engine's own texts in their
    language and units. A preview (calculated while typing, never saved) has no id and no saved time."""
    if preview is not None:
        view = {"id": None, "created_at": None, **preview}
    else:
        view = {"id": row.id, "name": row.name, "created_at": stamp(row.created_at), "created_by": row.created_by,
                "settings_version": row.settings_version, "inputs": row.inputs, "one_run_changes": row.overrides,
                "differs_from_default": grown_filled(row.differs_from_default), "result": row.result,
                "app_version": APP_VERSION}
    if not who.configurator:
        view["one_run_changes"] = strip_costs({k: v for k, v in view["one_run_changes"].items() if k != "rates"})
        view["differs_from_default"] = [strip_costs(d) for d in view["differs_from_default"] if not d["cost"]
                                        and strip_costs(d["value"]) != strip_costs(d["default"])]
        view = strip_costs(view)
    view["math"] = mathview.steps(view["result"], lang, units, who.configurator)
    return words.localize(view, lang)  # the engine's warnings, notes and rules in the page's language


def download_name(result_id: int, name: str, ext: str, lang: str) -> tuple[str, str]:
    """An export's file name, as (plain, full): "result" in the report's language, the id and the name as shown, its
    letters, digits, "-" and "_" kept and anything else as "-" (the hand-off JSON keeps its English word). The full name
    keeps the name's own letters, as earlier versions wrote it; the plain one is ASCII, its accents dropped ("Línea"
    as "Linea"), for the header's plain filename, since a name in another script failed the download header."""
    word = "resultado" if lang == "es" and ext != "json" else "result"

    def part(text: str, keep) -> str:
        return "".join(c if keep(c) or c in "-_" else "-" for c in text)[:60] or word

    unaccented = "".join(c for c in unicodedata.normalize("NFKD", name) if not unicodedata.combining(c))
    plain = part(unaccented, lambda c: c.isascii() and c.isalnum())
    return f"{word}-{result_id}-{plain}.{ext}", f"{word}-{result_id}-{part(name, str.isalnum)}.{ext}"


def disposition(result_id: int, name: str, ext: str, lang: str) -> str:
    """The download header: the plain ASCII file name, and the full one as filename* (RFC 6266) when it differs, so a
    browser saves the name with its own letters."""
    plain, full = download_name(result_id, name, ext, lang)
    header = f'attachment; filename="{plain}"'
    return header if full == plain else f"{header}; filename*=UTF-8''{quote(full, safe='')}"


def result_view(row: SavedResult, who: Who) -> dict:
    """A saved result as this person may see it, for the exports."""
    view = view_of(row, who)
    view.pop("math", None)
    return view


def distinct_codes(rows) -> tuple[int, int]:
    """How many different gauges and different terminal codes a wire list names."""
    gauges = {r.gauge for r in rows if r.gauge}
    codes = {c.strip() for r in rows for c in (r.from_terminal, r.to_terminal) if c.strip()}
    return len(gauges), len(codes)


def build_router(store: Store, limits: DemoLimits | None = None) -> APIRouter:
    """The routes. ``limits`` is the public demo's (main.create_app passes it with the demo on, None otherwise)."""
    api = APIRouter(prefix="/api")

    guard = SignInGuard()
    heavy = HeavyJobs(limits.heavy_jobs if limits else None)  # reading and calculating a list, a PDF or XLSX export

    def asking(request: Request):
        s = store.session()
        return s, who_is_asking(store, s, request)

    def not_on_the_demo(message: str) -> None:
        if store.demo:
            raise HTTPException(403, message)

    def visitors_own(s, row: SavedResult | None, who: Who) -> SavedResult | None:
        """The saved result, or None where it is not there for this person: on the public demo, another visitor's."""
        if row is None or not store.demo:
            return row
        owner = s.get(VisitorResult, row.id)
        return row if owner is not None and owner.visitor == who.visitor else None

    @api.get("/me")
    def me(request: Request) -> dict:
        s, who = asking(request)
        with s:
            mode = store.mode(s)
        if who is None:
            return {"mode": mode, "signed_in": False, "demo": store.demo, "app_version": APP_VERSION}
        return {"mode": mode, "signed_in": True, "name": who.name, "role": who.role,
                "configurator": who.configurator, "can_run": who.can_run, "can_manage": who.can_manage,
                "demo": store.demo, "app_version": APP_VERSION}

    @api.post("/sign-in")
    def sign_in(body: SignInIn) -> dict:
        not_on_the_demo(DEMO_NO_ACCOUNTS)
        guard.check(body.username)
        with store.session() as s:
            user = s.scalar(select(User).where(User.username == body.username))
            matches = password_matches(body.password, user.password_hash if user else DUMMY_HASH)
            if user is None or not user.active or not matches:
                guard.failed(body.username)
                raise HTTPException(401, "Wrong username or password.")
            guard.succeeded(body.username)
            token = new_sign_in(s, user)
            s.commit()
            return {"token": token}

    @api.post("/sign-out", status_code=204)
    def sign_out(request: Request) -> Response:
        not_on_the_demo(DEMO_NO_ACCOUNTS)
        header = request.headers.get("authorization", "")
        if header.lower().startswith("bearer "):
            with store.session() as s:
                found = s.get(SignIn, token_hash(header[7:].strip()))
                if found:
                    s.delete(found)
                    s.commit()
        return Response(status_code=204)

    @api.post("/mode")
    def set_mode(body: ModeIn, request: Request) -> dict:
        not_on_the_demo(DEMO_NO_ACCOUNTS)
        s, who = asking(request)
        with s:
            require(who, manage=True)
            token = None
            if body.mode == "team":
                admins = [u for u in users(s) if u.role == "Admin" and u.active]
                if not admins:
                    if not body.username or not body.password or len(body.password) < 8:
                        raise HTTPException(422, "Team mode needs a first Admin account: a username and a password "
                                                 "of at least 8 characters.")
                    try:
                        UserIn(username=body.username, password=body.password, role="Admin")
                    except ValidationError:
                        raise HTTPException(422, "A username uses letters, digits, dot, dash or underscore, "
                                                 "64 characters at most.") from None
                    user = User(username=body.username, role="Admin", password_hash=hash_password(body.password))
                    s.add(user)
                    s.flush()
                    token = new_sign_in(s, user)
            s.get(Meta, "mode").value = body.mode
            s.commit()
            return {"mode": body.mode, "token": token}

    @api.get("/users")
    def list_users(request: Request) -> list[dict]:
        not_on_the_demo(DEMO_NO_ACCOUNTS)
        s, who = asking(request)
        with s:
            require(who, manage=True)
            return [{"id": u.id, "username": u.username, "role": u.role, "active": u.active} for u in users(s)]

    @api.post("/users", status_code=201)
    def add_user(body: UserIn, request: Request) -> dict:
        not_on_the_demo(DEMO_NO_ACCOUNTS)
        s, who = asking(request)
        with s:
            require(who, manage=True)
            if s.scalar(select(User).where(User.username == body.username)):
                raise HTTPException(409, "That username is taken.")
            user = User(username=body.username, role=body.role, password_hash=hash_password(body.password))
            s.add(user)
            s.commit()
            return {"id": user.id, "username": user.username, "role": user.role, "active": True}

    @api.patch("/users/{user_id}")
    def change_user(user_id: int, body: UserChange, request: Request) -> dict:
        not_on_the_demo(DEMO_NO_ACCOUNTS)
        s, who = asking(request)
        with s:
            require(who, manage=True)
            user = s.get(User, user_id)
            if user is None:
                raise HTTPException(404, "No such account.")
            losing_admin = user.role == "Admin" and user.active and (
                (body.role and body.role != "Admin") or body.active is False)
            if losing_admin and store.mode(s) == "team":
                others = [u for u in users(s) if u.role == "Admin" and u.active and u.id != user.id]
                if not others:
                    raise HTTPException(409, "Team mode keeps at least one active Admin.")
            if body.role:
                user.role = body.role
            if body.password:
                user.password_hash = hash_password(body.password)
            if body.active is not None:
                user.active = body.active
            if body.role or body.password or body.active is False:
                for found in s.scalars(select(SignIn).where(SignIn.user_id == user.id)):
                    s.delete(found)  # a changed account signs in again
            s.commit()
            return {"id": user.id, "username": user.username, "role": user.role, "active": user.active}

    @api.get("/settings")
    def get_settings(request: Request) -> dict:
        s, who = asking(request)
        with s:
            require(who)
            version = store.current_settings(s)
            current = with_seed(copy.deepcopy(version.settings))
            differ = differs_from_default(current, {})
            if not who.configurator:
                differ = [strip_costs(d) for d in differ if not d["cost"]
                          and strip_costs(d["value"]) != strip_costs(d["default"])]
            # A change note is free text and may name a rate, so only configurators read it.
            return {"version": {"id": version.id, "created_at": stamp(version.created_at),
                                "created_by": version.created_by, "note": version.note if who.configurator else ""},
                    "settings": settings_for(who, current), "differs_from_default": differ,
                    "editable": who.configurator and not store.demo, "source_tags": SOURCE_TAGS, "roles": ROLES,
                    "current_year": date.today().year}

    @api.get("/settings/versions")
    def list_versions(request: Request) -> list[dict]:
        s, who = asking(request)
        with s:
            require(who)
            rows = s.scalars(select(SettingsVersion).order_by(SettingsVersion.id.desc()))
            return [{"id": v.id, "created_at": stamp(v.created_at), "created_by": v.created_by,
                     "note": v.note if who.configurator else ""} for v in rows]

    @api.put("/settings")
    def save_settings(body: SettingsIn, request: Request) -> dict:
        not_on_the_demo(DEMO_SETTINGS_KEPT)
        s, who = asking(request)
        with s:
            require(who, configure=True)
            current = with_seed(copy.deepcopy(store.current_settings(s).settings))
            for key, change in body.changes.items():
                if key not in current:
                    raise HTTPException(422, f"No setting named {key!r}.")
                check_setting(key, current[key]["name"], current[key]["value"], change.value)
                if change.source is not None and change.source not in SOURCE_TAGS:
                    raise HTTPException(422, f"Unknown source tag {change.source!r}.")
                current[key]["value"] = change.value
                current[key]["source"] = change.source or "entered"
                if change.note is not None:
                    current[key]["note"] = change.note
            version = SettingsVersion(created_by=who.name, note=body.note, settings=current)
            s.add(version)
            s.commit()
            return {"version": version.id}

    @api.get("/last-inputs")
    def last_inputs(request: Request) -> dict:
        s, who = asking(request)
        with s:
            require(who)
            found = s.get(LastInputs, who.key)
            return found.inputs if found else {}

    def calculated(body: RunIn, who: Who, s) -> tuple[SettingsVersion, dict, dict, list]:
        """The run worked out on the current settings and any one-run changes; nothing is saved here. On the public
        demo the heavy-job slot is taken before the session reads anything (a demo visitor is known by its cookie, with
        no read), so a request waiting its turn holds no pooled database connection."""
        if body.overrides and not who.configurator:
            raise HTTPException(403, "Only a PowerUser or Admin changes a setting for one run; everyday users "
                                     "pick the labeling and cutting method, the crew and the units in the job.")
        with heavy.one():
            return worked_out(body, s)

    def worked_out(body: RunIn, s) -> tuple[SettingsVersion, dict, dict, list]:
        version = store.current_settings(s)
        settings = with_seed(copy.deepcopy(version.settings))
        for key, val in body.overrides.items():
            if key not in settings:
                raise HTTPException(422, f"No setting named {key!r}.")
            check_setting(key, settings[key]["name"], settings[key]["value"], val, bounded=limits is not None)
            settings[key]["value"] = val
            settings[key]["source"] = "entered"
        if body.sample:
            apply_sample(body, settings)
        try:
            if body.wire_list.format == "xlsx":
                data = base64.b64decode(body.wire_list.content, validate=True)
                if len(data) > MAX_UPLOAD_BYTES:
                    raise HTTPException(413, "The file is over 5 MB.")
                rows = parse_xlsx(data, body.length_unit)
            else:
                rows = parse_text(body.wire_list.content, body.length_unit)
            if limits and max(distinct_codes(rows)) > limits.distinct_codes:
                most = limits.distinct_codes
                raise HTTPException(422, f"The public demo takes at most {most:,} different gauges and {most:,} "
                                         f"different terminal codes in one wire list.")
            run, used = resolve(body, settings)
            result = calculate(rows, settings, **run)
            if limits:  # the demo stores a few row warnings per result; locally every one is kept
                result["warnings"] = first_row_warnings(result["warnings"], limits.row_warnings)
        except (MissingSetting, WireListError) as exc:
            # The page knows a stop by its code, not its words, which come in the page's language.
            problem = getattr(exc, "problem", None)
            raise HTTPException(422, str(exc), headers={"X-Problem": problem} if problem else None) from None
        except (KeyError, IndexError, TypeError, ValueError, ZeroDivisionError, OverflowError):
            # A setting of the right kind can still hold a value the rules can't use (a zero divisor, a
            # missing product type in a table). Say so instead of failing the request.
            raise HTTPException(422, "The settings in use hold a value this calculation can't use, such as a "
                                     "zero or a missing entry. A PowerUser or Admin checks the settings that "
                                     "differ from the defaults.") from None
        except binascii.Error:
            raise HTTPException(422, "The uploaded file could not be read.") from None
        result["defaults_used"] = used
        result["product"], result["description"] = body.product.strip(), body.description.strip()
        inputs = body.model_dump(exclude={"overrides"})
        inputs["wire_list"] = {"format": body.wire_list.format, "filename": body.wire_list.filename,
                               "rows": len(rows)}
        return version, settings, {"inputs": inputs, "result": result}, rows

    @api.post("/preview")
    def preview(body: RunIn, request: Request, lang: LANGS = "en", units: UNITS = "us") -> dict:
        """The live answer while the person types: worked out, never saved."""
        s, who = asking(request)
        with s:
            require(who, run=True)
            version, settings, out, _ = calculated(body, who, s)
            return view_of(None, who, lang, units, preview={
                "name": body.name.strip(), "created_by": who.name, "settings_version": version.id,
                "inputs": out["inputs"], "one_run_changes": body.overrides,
                "differs_from_default": differs_from_default(settings, body.overrides), "result": out["result"],
                "app_version": APP_VERSION})

    @api.post("/wire-list")
    def wire_list(body: WireListIn, request: Request) -> dict:
        """The wire list as the page's grid shows it (wirelist.table_of): every row's cells as text, read exactly as a
        run reads them, and the cells to mark. It calculates nothing and saves nothing. On the public demo it shares
        the live preview's budget and takes a heavy-job slot, once the session that checks the role is closed."""
        s, who = asking(request)
        with s:
            require(who, run=True)
        with heavy.one():
            try:
                if body.format == "xlsx":
                    data = base64.b64decode(body.content, validate=True)
                    if len(data) > MAX_UPLOAD_BYTES:
                        raise HTTPException(413, "The file is over 5 MB.")
                    with xlsx_table(data) as table:
                        return table_of(table)
                return table_of(text_table(body.content))
            except WireListError as exc:
                raise HTTPException(422, str(exc)) from None
            except (binascii.Error, KeyError, IndexError, TypeError, ValueError):
                # A workbook that opens but whose cells can't be read answers as a run's reading of it does: a 422.
                raise HTTPException(422, "The uploaded file could not be read.") from None

    @api.post("/runs", status_code=201)
    def run(body: RunIn, request: Request, lang: LANGS = "en", units: UNITS = "us") -> dict:
        s, who = asking(request)
        with s:
            require(who, run=True)
            version, settings, out, _ = calculated(body, who, s)
            saved = SavedResult(created_by=who.name, name=body.name.strip(), settings_version=version.id,
                                inputs=out["inputs"], overrides=body.overrides,
                                differs_from_default=differs_from_default(settings, body.overrides),
                                result=out["result"])
            s.add(saved)
            if store.demo:
                s.flush()
                s.add(VisitorResult(result_id=saved.id, visitor=who.visitor))
            kept = s.get(LastInputs, who.key)
            last = body.model_dump(exclude={"overrides"})
            if limits and len(body.wire_list.content.encode()) > limits.last_list_bytes:
                last["wire_list"]["content"] = ""  # a long list is not kept: the page opens on the sample next time
            if kept:
                kept.inputs = last
            else:
                s.add(LastInputs(who=who.key, inputs=last))
            if limits:
                s.flush()
                keep_newest(s, who.visitor, limits.runs_per_visitor, limits.runs_total)
            s.commit()
            return view_of(saved, who, lang, units)

    @api.get("/results")
    def list_results(request: Request) -> list[dict]:
        s, who = asking(request)
        with s:
            require(who)
            query = select(SavedResult)
            if store.demo:  # each visitor's own runs only
                query = query.join(VisitorResult, VisitorResult.result_id == SavedResult.id).where(
                    VisitorResult.visitor == who.visitor)
            rows = s.scalars(query.order_by(SavedResult.id.desc()).limit(500))
            out = []
            for r in rows:
                item = {"id": r.id, "name": r.name or NAMELESS, "created_at": stamp(r.created_at),
                        "created_by": r.created_by, "settings_version": r.settings_version,
                        "product_type": r.result.get("product_type") or r.inputs.get("product_type"), "mode": r.result["mode"],
                        "limit_area": r.result["limit_area"], "total_hours": r.result["total_hours"],
                        "one_run_changes": bool(r.overrides)}
                if who.configurator:
                    item["total_cost"] = r.result["total_cost"]
                out.append(item)
            return out

    @api.get("/results/{result_id}")
    def get_result(result_id: int, request: Request, lang: LANGS = "en", units: UNITS = "us") -> dict:
        s, who = asking(request)
        with s:
            require(who)
            row = visitors_own(s, s.get(SavedResult, result_id), who)
            if row is None:
                raise HTTPException(404, "No such result.")
            return view_of(row, who, lang, units)

    @api.get("/results/{result_id}/export/{kind}")
    def export_result(result_id: int, kind: str, request: Request, units: UNITS = "us", lang: LANGS = "en",
                      tz: str | None = Query(None, max_length=64)) -> Response:
        s, who = asking(request)
        with s:
            require(who)
            row = visitors_own(s, s.get(SavedResult, result_id), who)
            if row is None:
                raise HTTPException(404, "No such result.")
            if kind not in EXPORTS:
                raise HTTPException(404, "Export as csv, xlsx, pdf or json.")
            # The reports read in the page's language; the hand-off file stays in English, as its readers are programs,
            # and keeps the name as stored (a blank one as "Untitled run", as earlier versions stored it).
            view = result_view(row, who)
            if kind == "json":
                view["name"] = row.name or NAMELESS
            else:
                view = words.localize(view, lang)
                # A product type reads by its name in the settings in use, as the page's Run and Saved screens read
                # it, so a type renamed after the run reads the same on the screen and in its reports.
                current = with_seed(copy.deepcopy(store.current_settings(s).settings))
                view["product_types"] = current["product_types"]["value"]
            if kind in ("pdf", "xlsx"):
                s.commit()  # nothing was written: hands the pooled connection back before waiting for the slot
            with heavy.one() if kind in ("pdf", "xlsx") else contextlib.nullcontext():
                body, media, ext = export(kind, view, units=units, lang=lang, with_costs=who.configurator, tz=tz)
            return Response(body, media_type=media, headers={
                "content-disposition": disposition(row.id, view["name"], ext, lang)})

    return api
