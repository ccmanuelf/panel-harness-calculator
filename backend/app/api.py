"""The calculator's HTTP API. Every route reads who is asking first; what comes back depends on that role."""

from __future__ import annotations

import base64
import binascii
import copy
import math
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select

from . import APP_VERSION
from .access import (DUMMY_HASH, ROLES, SignInGuard, Who, hash_password, new_sign_in, password_matches, require,
                     settings_for, strip_costs, token_hash, users, who_is_asking)
from .engine.calc import MissingSetting, calculate
from .engine.wirelist import WireListError, parse_text, parse_xlsx
from .exports import EXPORTS, export
from .settings_store import seed_settings
from .store import LastInputs, Meta, SavedResult, SettingsVersion, SignIn, Store, User, stamp

SOURCE_TAGS = ("default", "entered", "table", "measured", "mapped", "derived", "estimated")
MAX_UPLOAD_BYTES = 5_000_000


class WireListIn(BaseModel):
    format: Literal["text", "xlsx"]
    content: str = Field(max_length=2 * MAX_UPLOAD_BYTES)
    filename: str = Field(default="", max_length=200)


Headcount = Annotated[float, Field(ge=0, le=10_000, allow_inf_nan=False)]
AreaName = Annotated[str, Field(max_length=100)]


class RunIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    product_type: str = Field(max_length=100)
    demand: float | None = Field(default=None, le=1_000_000, allow_inf_nan=False)
    plan_year: int | None = Field(default=None, ge=2000, le=2100)
    headcount: dict[AreaName, Headcount | None] = Field(default={}, max_length=50)
    estimated_elevations: float | None = Field(default=None, ge=0, le=1_000_000, allow_inf_nan=False)
    estimated_jumpers: float | None = Field(default=None, ge=0, le=1_000_000, allow_inf_nan=False)
    labeling: str = Field(max_length=100)
    cutting: str = Field(max_length=100)
    length_unit: Literal["ft", "m"] = "ft"
    wire_list: WireListIn
    overrides: dict[str, object] = {}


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
    seed = seed_settings()
    out = []
    for key, entry in settings.items():
        default = seed.get(key, {}).get("value")
        if entry["value"] != default:
            out.append({"key": key, "name": entry["name"], "unit": entry.get("unit", ""), "default": default,
                        "value": entry["value"], "one_run": key in overrides, "cost": bool(entry.get("cost"))})
    return out


def result_view(row: SavedResult, who: Who) -> dict:
    view = {"id": row.id, "name": row.name, "created_at": stamp(row.created_at), "created_by": row.created_by,
            "settings_version": row.settings_version, "inputs": row.inputs, "one_run_changes": row.overrides,
            "differs_from_default": row.differs_from_default, "result": row.result, "app_version": APP_VERSION}
    if who.configurator:
        return view
    view["one_run_changes"] = strip_costs({k: v for k, v in row.overrides.items() if k != "rates"})
    view["differs_from_default"] = [strip_costs(d) for d in row.differs_from_default if not d["cost"]
                                    and strip_costs(d["value"]) != strip_costs(d["default"])]
    return strip_costs(view)


def build_router(store: Store) -> APIRouter:
    api = APIRouter(prefix="/api")

    guard = SignInGuard()

    def asking(request: Request):
        s = store.session()
        return s, who_is_asking(store, s, request)

    @api.get("/me")
    def me(request: Request) -> dict:
        s, who = asking(request)
        with s:
            mode = store.mode(s)
        if who is None:
            return {"mode": mode, "signed_in": False, "app_version": APP_VERSION}
        return {"mode": mode, "signed_in": True, "name": who.name, "role": who.role,
                "configurator": who.configurator, "can_run": who.can_run, "can_manage": who.can_manage,
                "app_version": APP_VERSION}

    @api.post("/sign-in")
    def sign_in(body: SignInIn) -> dict:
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
        s, who = asking(request)
        with s:
            require(who, manage=True)
            return [{"id": u.id, "username": u.username, "role": u.role, "active": u.active} for u in users(s)]

    @api.post("/users", status_code=201)
    def add_user(body: UserIn, request: Request) -> dict:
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
            differ = differs_from_default(version.settings, {})
            if not who.configurator:
                differ = [strip_costs(d) for d in differ if not d["cost"]
                          and strip_costs(d["value"]) != strip_costs(d["default"])]
            # A change note is free text and may name a rate, so only configurators read it.
            return {"version": {"id": version.id, "created_at": stamp(version.created_at),
                                "created_by": version.created_by, "note": version.note if who.configurator else ""},
                    "settings": settings_for(who, version.settings), "differs_from_default": differ,
                    "editable": who.configurator, "source_tags": SOURCE_TAGS, "roles": ROLES,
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
        s, who = asking(request)
        with s:
            require(who, configure=True)
            current = copy.deepcopy(store.current_settings(s).settings)
            for key, change in body.changes.items():
                if key not in current:
                    raise HTTPException(422, f"No setting named {key!r}.")
                problem = shape_problem(current[key]["value"], change.value)
                if problem:
                    raise HTTPException(422, f"{current[key]['name']}: {problem}.")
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
            found = s.get(LastInputs, who.name)
            return found.inputs if found else {}

    @api.post("/runs", status_code=201)
    def run(body: RunIn, request: Request) -> dict:
        s, who = asking(request)
        with s:
            require(who, run=True)
            if body.overrides and not who.configurator:
                raise HTTPException(403, "Only a PowerUser or Admin changes a setting for one run; everyday users "
                                         "pick the labeling and cutting method.")
            version = store.current_settings(s)
            settings = copy.deepcopy(version.settings)
            for key, val in body.overrides.items():
                if key not in settings:
                    raise HTTPException(422, f"No setting named {key!r}.")
                problem = shape_problem(settings[key]["value"], val)
                if problem:
                    raise HTTPException(422, f"{settings[key]['name']}: {problem}.")
                settings[key]["value"] = val
                settings[key]["source"] = "entered"
            try:
                if body.wire_list.format == "xlsx":
                    data = base64.b64decode(body.wire_list.content, validate=True)
                    if len(data) > MAX_UPLOAD_BYTES:
                        raise HTTPException(413, "The file is over 5 MB.")
                    rows = parse_xlsx(data, body.length_unit)
                else:
                    rows = parse_text(body.wire_list.content, body.length_unit)
                headcount = {k: v for k, v in body.headcount.items() if v is not None}
                result = calculate(rows, settings, product_type=body.product_type, demand=body.demand,
                                   plan_year=body.plan_year, labeling=body.labeling, cutting=body.cutting,
                                   headcount=headcount, estimated_elevations=body.estimated_elevations,
                                   estimated_jumpers=body.estimated_jumpers)
            except (MissingSetting, WireListError) as exc:
                raise HTTPException(422, str(exc)) from None
            except (KeyError, IndexError, TypeError, ValueError, ZeroDivisionError, OverflowError):
                # A setting of the right kind can still hold a value the rules can't use (a zero divisor, a
                # missing product type in a table). Say so instead of failing the request.
                raise HTTPException(422, "The settings in use hold a value this calculation can't use, such as a "
                                         "zero or a missing entry. A PowerUser or Admin checks the settings that "
                                         "differ from the defaults.") from None
            except binascii.Error:
                raise HTTPException(422, "The uploaded file could not be read.") from None
            inputs = body.model_dump(exclude={"overrides"})
            inputs["wire_list"] = {"format": body.wire_list.format, "filename": body.wire_list.filename,
                                   "rows": len(rows)}
            saved = SavedResult(created_by=who.name, name=body.name, settings_version=version.id, inputs=inputs,
                                overrides=body.overrides, differs_from_default=differs_from_default(
                                    settings, body.overrides), result=result)
            s.add(saved)
            kept = s.get(LastInputs, who.name)
            last = body.model_dump(exclude={"overrides"})
            if kept:
                kept.inputs = last
            else:
                s.add(LastInputs(who=who.name, inputs=last))
            s.commit()
            return result_view(saved, who)

    @api.get("/results")
    def list_results(request: Request) -> list[dict]:
        s, who = asking(request)
        with s:
            require(who)
            rows = s.scalars(select(SavedResult).order_by(SavedResult.id.desc()).limit(500))
            out = []
            for r in rows:
                item = {"id": r.id, "name": r.name, "created_at": stamp(r.created_at),
                        "created_by": r.created_by, "settings_version": r.settings_version,
                        "product_type": r.inputs.get("product_type"), "mode": r.result["mode"],
                        "limit_area": r.result["limit_area"], "total_hours": r.result["total_hours"],
                        "one_run_changes": bool(r.overrides)}
                if who.configurator:
                    item["total_cost"] = r.result["total_cost"]
                out.append(item)
            return out

    @api.get("/results/{result_id}")
    def get_result(result_id: int, request: Request) -> dict:
        s, who = asking(request)
        with s:
            require(who)
            row = s.get(SavedResult, result_id)
            if row is None:
                raise HTTPException(404, "No such result.")
            return result_view(row, who)

    @api.get("/results/{result_id}/export/{kind}")
    def export_result(result_id: int, kind: str, request: Request, units: Literal["ft", "m"] = "ft") -> Response:
        s, who = asking(request)
        with s:
            require(who)
            row = s.get(SavedResult, result_id)
            if row is None:
                raise HTTPException(404, "No such result.")
            if kind not in EXPORTS:
                raise HTTPException(404, "Export as csv, xlsx, pdf or json.")
            body, media, ext = export(kind, result_view(row, who), units=units)
            safe = "".join(c if c.isalnum() or c in "-_" else "-" for c in row.name)[:60] or "result"
            return Response(body, media_type=media, headers={
                "content-disposition": f'attachment; filename="result-{row.id}-{safe}.{ext}"'})

    return api
