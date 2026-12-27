import functools
import secrets
from flask import abort, g, redirect, request, session, url_for
from .db import get_db

def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)
    return session["csrf_token"]

def init_app(app):
    @app.before_request
    def load_user():
        g.user = None
        uid = session.get("uid")
        if uid:
            g.user = get_db().execute("SELECT * FROM users WHERE id = ? AND aktif = 1", (uid,)).fetchone()
            if g.user is None:
                session.pop("uid", None)

    @app.before_request
    def check_csrf():
        if request.method == "POST":
            sent = request.form.get("csrf_token", "")
            token = session.get("csrf_token", "")
            if not token or not secrets.compare_digest(token, sent):
                abort(400)

    app.jinja_env.globals["csrf_token"] = csrf_token

def login_required(view):
    @functools.wraps(view)
    def wrapped(*a, **kw):
        if g.user is None:
            return redirect(url_for("auth.login"))
        return view(*a, **kw)
    return wrapped

def role_required(*roles):
    def deco(view):
        @functools.wraps(view)
        @login_required
        def wrapped(*a, **kw):
            if g.user["role"] not in roles:
                abort(403)
            return view(*a, **kw)
        return wrapped
    return deco
