"""Gives each demo visitor a private workspace, remembered with a random cookie. No login, no tracking."""

import re
import secrets
from typing import Annotated

from fastapi import Cookie, Depends, Request, Response

from app.bank.seed import open_workspace
from app.db import session

COOKIE = "demo_visitor"
_VALID = re.compile(r"v[0-9a-f]{24}")


def workspace(
    request: Request, response: Response, demo_visitor: Annotated[str | None, Cookie()] = None
) -> str:
    """The visitor's workspace name. A new visitor gets a fresh copy of the 12 story cases."""
    name = demo_visitor if demo_visitor and _VALID.fullmatch(demo_visitor) else "v" + secrets.token_hex(12)
    if name != demo_visitor:
        response.set_cookie(
            COOKIE, name, max_age=86400, httponly=True, samesite="lax", secure=request.url.scheme == "https"
        )
    with session() as db:
        open_workspace(db, name)
    return name


Workspace = Annotated[str, Depends(workspace)]
