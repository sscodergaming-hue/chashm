#!/usr/bin/env python3
"""Command-line administration for Chashm.

Examples:
    python3 -m server.manage create-admin --username admin
    python3 -m server.manage reset-password --username admin
    python3 -m server.manage list-users
    python3 -m server.manage bootstrap-admin     # uses CHASHM_ADMIN_USERNAME/PASSWORD
"""
from __future__ import annotations

import argparse
import getpass
import os
import sys
from pathlib import Path

from . import core


def _default_db_path() -> str:
    return os.environ.get("CHASHM_DB") or str(Path(__file__).resolve().parent / "data" / "chashm.db")


def _read_password(args) -> str:
    if getattr(args, "password", None):
        return args.password
    env_name = "CHASHM_ADMIN_PASSWORD" if args.command == "bootstrap-admin" else "CHASHM_NEW_PASSWORD"
    if args.command == "bootstrap-admin" and os.environ.get(env_name):
        return os.environ[env_name]
    if not sys.stdin.isatty():
        print("Error: provide --password or run interactively.", file=sys.stderr)
        raise SystemExit(2)
    first = getpass.getpass("Password: ")
    second = getpass.getpass("Repeat password: ")
    if first != second:
        print("Error: passwords do not match.", file=sys.stderr)
        raise SystemExit(2)
    return first


def _validate_password(password: str) -> None:
    problem = core.password_problem(password)
    if problem:
        messages = {
            "password_length": "Password must be between 8 and 128 characters.",
            "password_weak": "Password must contain at least one letter and one digit.",
        }
        print("Error: " + messages.get(problem, "Invalid password."), file=sys.stderr)
        raise SystemExit(2)


def cmd_create_admin(db_path: str, args) -> int:
    core.init_db(db_path)
    db = core.connect_db(db_path)
    try:
        username = (args.username or "").strip()
        problem = core.username_problem(username)
        if problem:
            print("Error: username must be 3–32 characters (letters, digits, . _ -).", file=sys.stderr)
            return 2
        if db.execute("SELECT 1 FROM users WHERE username = ? COLLATE NOCASE", (username,)).fetchone():
            print(f"Error: user '{username}' already exists. Use reset-password or promote instead.", file=sys.stderr)
            return 2
        password = _read_password(args)
        _validate_password(password)
        email = (args.email or "").strip().lower() or None
        problem = core.email_problem(email)
        if problem:
            print("Error: invalid email address.", file=sys.stderr)
            return 2
        user = core.create_user(db, username, password, email=email, role="admin", is_owner=True)
        with core.transaction(db, immediate=True):
            core.add_audit(db, None, "admin.created", target=f"user:{user['id']}", detail=f"username={user['username']}")
        print(f"Administrator '{user['username']}' created (id {user['id']}).")
        return 0
    finally:
        db.close()


def cmd_bootstrap_admin(db_path: str, args) -> int:
    """Create the first admin from env vars; safe to run on every container start."""
    core.init_db(db_path)
    db = core.connect_db(db_path)
    try:
        existing = db.execute("SELECT COUNT(*) AS c FROM users WHERE role = 'admin'").fetchone()["c"]
        if existing:
            print("Admin bootstrap: an administrator already exists; skipping.")
            return 0
        username = (os.environ.get("CHASHM_ADMIN_USERNAME") or args.username or "").strip()
        password = os.environ.get("CHASHM_ADMIN_PASSWORD") or args.password or ""
        if not username or not password:
            print("Admin bootstrap: CHASHM_ADMIN_USERNAME/CHASHM_ADMIN_PASSWORD not set; skipping.")
            return 0
        email = (os.environ.get("CHASHM_ADMIN_EMAIL") or args.email or "").strip().lower() or None
        problem = core.username_problem(username)
        if problem:
            print("Error: invalid CHASHM_ADMIN_USERNAME.", file=sys.stderr)
            return 2
        if db.execute("SELECT 1 FROM users WHERE username = ? COLLATE NOCASE", (username,)).fetchone():
            print(f"Admin bootstrap: user '{username}' already exists; skipping.")
            return 0
        email_problem = core.email_problem(email)
        if email_problem:
            print("Error: invalid CHASHM_ADMIN_EMAIL.", file=sys.stderr)
            return 2
        pw_problem = core.password_problem(password)
        if pw_problem:
            print("Warning: CHASHM_ADMIN_PASSWORD is weak; accepting because it was explicitly configured.", file=sys.stderr)
        user = core.create_user(db, username, password, email=email, role="admin", is_owner=True)
        with core.transaction(db, immediate=True):
            core.add_audit(db, None, "admin.created", target=f"user:{user['id']}", detail=f"username={user['username']}")
        print(f"Administrator '{user['username']}' created (id {user['id']}).")
        return 0
    finally:
        db.close()


def cmd_reset_password(db_path: str, args) -> int:
    core.init_db(db_path)
    db = core.connect_db(db_path)
    try:
        user = db.execute("SELECT * FROM users WHERE username = ? COLLATE NOCASE", (args.username,)).fetchone()
        if user is None:
            print(f"Error: user '{args.username}' not found.", file=sys.stderr)
            return 2
        password = _read_password(args)
        _validate_password(password)
        with core.transaction(db, immediate=True):
            db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (core.hash_password(password), user["id"]))
            db.execute("DELETE FROM sessions WHERE user_id = ?", (user["id"],))
            core.add_audit(db, None, "admin.password_reset", target=f"user:{user['id']}", detail=f"username={user['username']}")
        print(f"Password reset for '{user['username']}'. All sessions were signed out.")
        return 0
    finally:
        db.close()


def cmd_list_users(db_path: str, _args) -> int:
    core.init_db(db_path)
    db = core.connect_db(db_path)
    try:
        rows = db.execute("SELECT * FROM users ORDER BY id ASC").fetchall()
        if not rows:
            print("No users yet.")
            return 0
        print(f"{'ID':>4}  {'USERNAME':<24} {'ROLE':<6} {'PLAN':<6} {'EXPIRES':<25} {'DISABLED':<8} EMAIL")
        for u in rows:
            quota = core.quota_state(db, u)
            print(f"{u['id']:>4}  {u['username']:<24} {u['role']:<6} {quota['plan_id']:<6} "
                  f"{(quota['plan_expires_at'] or '-'):<25} {('yes' if u['disabled'] else 'no'):<8} {u['email'] or ''}")
        return 0
    finally:
        db.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python3 -m server.manage", description="Chashm backend administration")
    parser.add_argument("--db", default=None, help="SQLite database path (default: $CHASHM_DB or server/data/chashm.db)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("create-admin", help="Create a new administrator")
    p.add_argument("--username", required=True)
    p.add_argument("--email", default="")
    p.add_argument("--password", default="", help="Omit to be prompted securely")
    p.set_defaults(func=cmd_create_admin)

    p = sub.add_parser("bootstrap-admin", help="Create an admin from CHASHM_ADMIN_* env vars if none exists")
    p.add_argument("--username", default="")
    p.add_argument("--email", default="")
    p.add_argument("--password", default="")
    p.set_defaults(func=cmd_bootstrap_admin)

    p = sub.add_parser("reset-password", help="Reset a user's password and sign out all sessions")
    p.add_argument("--username", required=True)
    p.add_argument("--password", default="")
    p.set_defaults(func=cmd_reset_password)

    p = sub.add_parser("list-users", help="List users, plans and expiries")
    p.set_defaults(func=cmd_list_users)

    args = parser.parse_args(argv)
    db_path = args.db or _default_db_path()
    return int(args.func(db_path, args) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
