"""Trial control plane. Only account and strictly allowlisted usage metadata belongs here."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import hmac
import re
import secrets
import sqlite3
import time
from urllib.parse import urlparse


TRIAL_SECONDS = 30 * 24 * 60 * 60
ITERATIONS = 600_000
PAGES = frozenset(("home", "Dashboard", "Financial_Explorer", "Upload", "Data_Quality",
                   "Cleaning", "Claude_Narrative", "PDF_Report", "Productivity", "Settings"))
REVIEW_TAGS = ("Ease of use", "Dashboard design", "Data quality", "Reporting", "Performance", "Needs improvement")
_USERNAME = re.compile(r"[a-z0-9][a-z0-9_.-]{2,39}\Z")
_DUMMY = "00" * 16


class AccessError(Exception):
    """Safe user-facing control-plane error."""


@dataclass(frozen=True)
class Principal:
    user_id: str
    version: int


def username_key(value):
    value = value.strip().lower()
    if not _USERNAME.fullmatch(value):
        raise AccessError("Use 3–40 letters, digits, dots, hyphens or underscores.")
    return value


def password_hash(password):
    if not 12 <= len(password) <= 128:
        raise AccessError("Choose a password of 12–128 characters.")
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt}${digest.hex()}"


def verify_password(password, encoded):
    if len(password) > 128:
        return False
    try:
        _, rounds, salt, expected = encoded.split("$")
        if int(rounds) != ITERATIONS:
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS)
        return hmac.compare_digest(actual.hex(), expected)
    except (ValueError, TypeError):
        return False


def eligible(row, now):
    return bool(row and row["revoked_at"] is None and
                (row["expires_at"] is None or now < row["expires_at"]))


class Store:
    """Postgres in hosting, explicit SQLite path in local tests only. No financial fields."""

    def __init__(self, *, url=None, local_path=None, clock=time.time):
        if bool(url) == bool(local_path):
            raise AccessError("Configure exactly one account database.")
        if url and urlparse(url).scheme not in ("postgres", "postgresql"):
            raise AccessError("The hosted account database must be PostgreSQL.")
        self.url, self.local_path, self.clock = url, local_path, clock

    def now(self):
        return int(self.clock())

    @contextmanager
    def transaction(self):
        if self.url:
            import psycopg
            from psycopg.rows import dict_row
            # Override weaker URL settings; trust the OS CA bundle and verify hostname.
            conn = psycopg.connect(self.url, row_factory=dict_row, connect_timeout=8,
                                   sslmode="verify-full", sslrootcert="system")
        else:
            conn = sqlite3.connect(self.local_path, timeout=8)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
        try:
            with conn:
                if not self.url:
                    conn.execute("BEGIN IMMEDIATE")
                yield conn
        finally:
            conn.close()

    def sql(self, conn, statement, args=()):
        return conn.execute(statement.replace("?", "%s") if self.url else statement, args)

    def initialize(self, admin_username=None, admin_password=None):
        # PostgreSQL advisory lock serializes initialization across concurrent sessions.
        with self.transaction() as conn:
            if self.url:
                self.sql(conn, "SELECT pg_advisory_xact_lock(283410951)")
            self.sql(conn, """CREATE TABLE IF NOT EXISTS ws_accounts (
                id TEXT PRIMARY KEY, username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','trial')),
                created_at BIGINT NOT NULL, expires_at BIGINT, revoked_at BIGINT,
                version INTEGER NOT NULL DEFAULT 1, must_change INTEGER NOT NULL DEFAULT 0,
                failures INTEGER NOT NULL DEFAULT 0, locked_until BIGINT NOT NULL DEFAULT 0,
                last_login BIGINT)""")
            self.sql(conn, """CREATE TABLE IF NOT EXISTS ws_usage (
                account_id TEXT NOT NULL REFERENCES ws_accounts(id), day TEXT NOT NULL,
                page TEXT NOT NULL, visits INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY(account_id, day, page))""")
            self.sql(conn, """CREATE TABLE IF NOT EXISTS ws_reviews (
                account_id TEXT PRIMARY KEY REFERENCES ws_accounts(id),
                rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
                topic TEXT NOT NULL, updated_at BIGINT NOT NULL)""")
            self.sql(conn, """CREATE TABLE IF NOT EXISTS ws_access_audit (
                id TEXT PRIMARY KEY, admin_id TEXT NOT NULL REFERENCES ws_accounts(id),
                target_id TEXT NOT NULL REFERENCES ws_accounts(id),
                action TEXT NOT NULL, created_at BIGINT NOT NULL)""")
            if not self.sql(conn, "SELECT id FROM ws_accounts WHERE role='admin'").fetchone():
                if not (admin_username and admin_password and len(admin_password) >= 16):
                    raise AccessError("Set a bootstrap administrator username and a password of at least 16 characters.")
                self.sql(conn, """INSERT INTO ws_accounts
                    (id,username,password_hash,role,created_at) VALUES(?,?,?,'admin',?)""",
                    (secrets.token_hex(16), username_key(admin_username), password_hash(admin_password), self.now()))

    def _account(self, conn, user_id, *, lock=False):
        suffix = " FOR UPDATE" if lock and self.url else ""
        return self.sql(conn, "SELECT * FROM ws_accounts WHERE id=?" + suffix, (user_id,)).fetchone()

    def _principal(self, conn, principal, *, role=None, allow_change=False, lock=False):
        if not isinstance(principal, Principal):
            raise AccessError("Sign in to continue.")
        row = self._account(conn, principal.user_id, lock=lock)
        if not eligible(row, self.now()) or row["version"] != principal.version:
            raise AccessError("Your session has expired or access was revoked.")
        if role and row["role"] != role:
            raise AccessError("You do not have permission for this action.")
        if row["must_change"] and not allow_change:
            raise AccessError("Change your temporary password first.")
        return row

    def check(self, principal):
        with self.transaction() as conn:
            row = self._principal(conn, principal, allow_change=True)
            return {key: row[key] for key in ("id", "username", "role", "expires_at", "must_change")}

    def authenticate(self, username, password):
        try:
            name = username_key(username)
        except AccessError:
            name = ""
        now = self.now()
        with self.transaction() as conn:
            query = "SELECT * FROM ws_accounts WHERE username=?" + (" FOR UPDATE" if self.url else "")
            row = self.sql(conn, query, (name,)).fetchone()
            encoded = row["password_hash"] if row else f"pbkdf2_sha256${ITERATIONS}${_DUMMY}${'00'*32}"
            verified = verify_password(password, encoded)
            if row and row["locked_until"] <= now and eligible(row, now):
                if verified:
                    self.sql(conn, "UPDATE ws_accounts SET last_login=?,failures=0,locked_until=0 WHERE id=?", (now, row["id"]))
                    return Principal(row["id"], row["version"])
                failures = row["failures"] + 1
                until = now + 900 if failures >= 5 else 0
                self.sql(conn, "UPDATE ws_accounts SET failures=?,locked_until=? WHERE id=?",
                         (0 if until else failures, until, row["id"]))
        raise AccessError("Sign-in unsuccessful. Check your credentials or contact the administrator.")

    def change_password(self, principal, current, new):
        encoded = password_hash(new)
        with self.transaction() as conn:
            row = self._principal(conn, principal, allow_change=True, lock=True)
            if not verify_password(current, row["password_hash"]):
                raise AccessError("Current password is incorrect.")
            if verify_password(new, row["password_hash"]):
                raise AccessError("Choose a different password.")
            version = row["version"] + 1
            self.sql(conn, "UPDATE ws_accounts SET password_hash=?,must_change=0,version=? WHERE id=?",
                     (encoded, version, row["id"]))
            return Principal(row["id"], version)

    def _audit(self, conn, admin, target, action):
        self.sql(conn, "INSERT INTO ws_access_audit VALUES(?,?,?,?,?)",
                 (secrets.token_hex(16), admin, target, action, self.now()))

    def issue(self, principal, username):
        name, password, target = username_key(username), secrets.token_urlsafe(18), secrets.token_hex(16)
        with self.transaction() as conn:
            admin = self._principal(conn, principal, role="admin", lock=True)
            if self.sql(conn, "SELECT id FROM ws_accounts WHERE username=?", (name,)).fetchone():
                raise AccessError("This username already exists.")
            now = self.now()
            self.sql(conn, """INSERT INTO ws_accounts
                (id,username,password_hash,role,created_at,expires_at,must_change)
                VALUES(?,?,?,'trial',?,?,1)""", (target, name, password_hash(password), now, now+TRIAL_SECONDS))
            self._audit(conn, admin["id"], target, "issue")
        return password

    def manage(self, principal, target_id, action):
        if action not in ("revoke", "renew", "reset"):
            raise AccessError("Invalid access action.")
        password = secrets.token_urlsafe(18) if action == "reset" else None
        with self.transaction() as conn:
            admin = self._principal(conn, principal, role="admin", lock=True)
            target = self._account(conn, target_id, lock=True)
            if not target or target["role"] != "trial":
                raise AccessError("Choose a trial account.")
            if action == "revoke":
                self.sql(conn, "UPDATE ws_accounts SET revoked_at=?,version=version+1 WHERE id=?", (self.now(), target_id))
            elif action == "renew":
                self.sql(conn, """UPDATE ws_accounts SET expires_at=?,revoked_at=NULL,
                    version=version+1,failures=0,locked_until=0 WHERE id=?""", (self.now()+TRIAL_SECONDS, target_id))
            else:
                self.sql(conn, """UPDATE ws_accounts SET password_hash=?,must_change=1,
                    version=version+1,failures=0,locked_until=0 WHERE id=?""", (password_hash(password), target_id))
            self._audit(conn, admin["id"], target_id, action)
        return password

    def visit(self, principal, page):
        if page not in PAGES:
            raise AccessError("Invalid usage event.")
        with self.transaction() as conn:
            row = self._principal(conn, principal, role="trial")
            day = time.strftime("%Y-%m-%d", time.gmtime(self.now()))
            self.sql(conn, """INSERT INTO ws_usage(account_id,day,page) VALUES(?,?,?)
                ON CONFLICT(account_id,day,page) DO UPDATE SET visits=ws_usage.visits+1""", (row["id"], day, page))

    def review(self, principal, rating, topic):
        if type(rating) is not int or not 1 <= rating <= 5 or topic not in REVIEW_TAGS:
            raise AccessError("Choose a rating and predefined feedback topic.")
        with self.transaction() as conn:
            row = self._principal(conn, principal, role="trial")
            self.sql(conn, """INSERT INTO ws_reviews VALUES(?,?,?,?)
                ON CONFLICT(account_id) DO UPDATE SET rating=excluded.rating,
                topic=excluded.topic,updated_at=excluded.updated_at""", (row["id"], rating, topic, self.now()))

    def overview(self, principal):
        with self.transaction() as conn:
            self._principal(conn, principal, role="admin")
            # Explicit projections: no passwords, no credential reset tokens, no content.
            accounts = [dict(r) for r in self.sql(conn, """SELECT a.id,a.username,a.created_at,a.expires_at,
                a.revoked_at,a.last_login,COALESCE(u.visits,0) AS visits,COALESCE(u.days,0) AS active_days,
                u.last_active,r.rating,r.topic FROM ws_accounts a LEFT JOIN
                (SELECT account_id,SUM(visits) visits,COUNT(DISTINCT day) days,MAX(day) last_active
                 FROM ws_usage GROUP BY account_id) u ON u.account_id=a.id
                LEFT JOIN ws_reviews r ON r.account_id=a.id
                WHERE a.role='trial' ORDER BY a.created_at DESC""").fetchall()]
            usage = [dict(r) for r in self.sql(conn, "SELECT page,SUM(visits) AS visits FROM ws_usage GROUP BY page ORDER BY visits DESC").fetchall()]
            audit = [dict(r) for r in self.sql(conn, """SELECT a.username AS administrator,b.username AS account,
                e.action,e.created_at FROM ws_access_audit e JOIN ws_accounts a ON a.id=e.admin_id
                JOIN ws_accounts b ON b.id=e.target_id ORDER BY e.created_at DESC LIMIT 100""").fetchall()]
        for a in accounts:
            a["status"] = "Revoked" if a["revoked_at"] is not None else (
                "Expired" if a["expires_at"] <= self.now() else "Active")
        return accounts, usage, audit
