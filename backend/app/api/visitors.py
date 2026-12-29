"""Gives each demo visitor a private workspace, remembered with a random cookie. No login, no tracking."""

import re
import secrets
from datetime import date
from typing import Annotated

from fastapi import Cookie, Depends, Request, Response
from sqlalchemy.exc import IntegrityError

from app.bank.reset import real_today, reset_old_visitors
from app.bank.seed import open_workspace
from app.db import session

COOKIE = "demo_visitor"
_VALID = re.compile(r"v[0-9a-f]{24}")


_last_reset: dict[str, date] = {}


def _reset_once_a_day() -> None:
    """The first visit of each day clears yesterday's cases."""
    today = real_today()
    if _last_reset.get("day") != today:
        _last_reset["day"] = today
        reset_old_visitors(today)


def workspace(
    request: Request, response: Response, demo_visitor: Annotated[str | None, Cookie()] = None
) -> str:
    """The visitor's workspace name. A new visitor gets a fresh copy of the 12 story cases."""
    name = demo_visitor if demo_visitor and _VALID.fullmatch(demo_visitor) else "v" + secrets.token_hex(12)
    if name != demo_visitor:
        response.set_cookie(
            COOKIE, name, max_age=86400, httponly=True, samesite="lax", secure=request.url.scheme == "https"
        )
    _reset_once_a_day()
    try:
        with session() as db:
            open_workspace(db, name)
    except IntegrityError:
        pass  # another request from the same visitor opened it a moment ago
    return name


Workspace = Annotated[str, Depends(workspace)]
