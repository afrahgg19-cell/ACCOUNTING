"""
engine.py — محرك المحاسبة بنظام القيد المزدوج لنظام المحفظة
=========================================================
- كل عملية تتحول إلى قيد متوازن (مدين = دائن) ولا يُحذف شيء: الإلغاء = Void مع سبب.
- المبالغ أعداد صحيحة بالدينار العراقي (بدون كسور).
- رأس المال، الشوبات، الكارت، المندوبين والخطوط، المصروفات، الرواتب، الأرباح العشوائية.
- المطابقة والجرد: إقفال يومي يقفل التعديل ويرحّل فروقات الجرد تلقائياً.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import shutil
import sqlite3
import subprocess
import threading
from contextlib import closing, contextmanager
from datetime import date as _date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

try:  # PostgreSQL اختياري:  pip install "psycopg[binary]"
    import psycopg
except ImportError:
    psycopg = None

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB = BASE_DIR / "data" / "wallet.db"


class AccountingError(Exception):
    """خطأ محاسبي يُعرض للمستخدم كما هو."""


# ───────────────────────── طبقة قاعدة البيانات (SQLite أو PostgreSQL) ─────────────────────────
# الاختيار: متغير البيئة WALLET_DATABASE_URL أو ملف database.txt بجانب البرنامج (سطر واحد):
#   postgresql://USER:PASSWORD@HOST:5432/DBNAME
# بدون أي منهما يشتغل على SQLite (data/wallet.db).
ID_TABLES = {"users", "accounts", "parties", "entries", "lines", "closings", "closing_items", "audit"}
_NAMED = re.compile(r"(?<![:\w]):([A-Za-z_]\w*)")
_INSERT = re.compile(r"^\s*INSERT\s+(OR\s+IGNORE\s+)?INTO\s+(\w+)", re.I)


def load_db_url():
    url = os.environ.get("WALLET_DATABASE_URL", "").strip()
    if url:
        return url
    f = BASE_DIR / "database.txt"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                return line
    return None


def integrity_errors():
    errs = (sqlite3.IntegrityError,)
    if psycopg is not None:
        errs += (psycopg.errors.IntegrityError,)
    return errs


def to_pg_sql(sql, named=False):
    """يحوّل SQL المكتوب بأسلوب SQLite إلى PostgreSQL. يرجع (النص، هل يحتاج RETURNING id)."""
    s = re.sub(r"(?i)INSERT\s+OR\s+IGNORE\s+INTO", "INSERT INTO", sql).replace("%", "%%")
    s = _NAMED.sub(r"%(\1)s", s) if named else s.replace("?", "%s")
    m = _INSERT.match(sql)
    if m and m.group(1):
        s = s.rstrip().rstrip(";") + " ON CONFLICT DO NOTHING"
    ret = bool(m and m.group(2).lower() in ID_TABLES)
    if ret:
        s = s.rstrip().rstrip(";") + " RETURNING id"
    return s, ret


def _norm(v):
    if isinstance(v, Decimal):  # SUM في PostgreSQL يرجع Decimal
        return int(v) if v == v.to_integral_value() else float(v)
    return v


class _Row:
    """صف يدعم row["name"] و row[0] والتفكيك مثل sqlite3.Row."""
    __slots__ = ("_k", "_v")

    def __init__(self, keys, values):
        self._k, self._v = keys, values

    def __getitem__(self, i):
        return self._v[self._k.index(i)] if isinstance(i, str) else self._v[i]

    def keys(self):
        return list(self._k)

    def __iter__(self):
        return iter(self._v)

    def __len__(self):
        return len(self._v)


class _PgCursor:
    def __init__(self, rows, lastrowid=None, rowcount=0):
        self._rows, self.lastrowid, self.rowcount, self._i = rows, lastrowid, rowcount, 0

    def fetchone(self):
        if self._i >= len(self._rows):
            return None
        self._i += 1
        return self._rows[self._i - 1]

    def fetchall(self):
        r, self._i = self._rows[self._i:], len(self._rows)
        return r

    def __iter__(self):
        return iter(self.fetchall())


class _PgConn:
    """غلاف يجعل اتصال psycopg يتصرف مثل اتصال sqlite3 الذي كُتب عليه المحرك."""

    def __init__(self, raw):
        self.raw = raw

    def execute(self, sql, params=()):
        named = isinstance(params, dict)
        s, ret = to_pg_sql(sql, named)
        cur = self.raw.cursor()
        try:
            cur.execute(s, params or None)
            rows = []
            if cur.description:
                keys = [d.name for d in cur.description]
                rows = [_Row(keys, [_norm(x) for x in r]) for r in cur.fetchall()]
            return _PgCursor(rows, rows[0][0] if ret and rows else None, cur.rowcount)
        finally:
            cur.close()

    def executescript(self, script):
        for st in script.split(";"):
            if st.strip():
                self.execute(st)

    def commit(self):
        self.raw.commit()

    def rollback(self):
        self.raw.rollback()

    def close(self):
        self.raw.close()


# ───────────────────────── أدوات مساعدة ─────────────────────────
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٬،", "01234567890123456789,,")


def today() -> str:
    return _date.today().isoformat()


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def parse_date(v) -> str:
    try:
        return _date.fromisoformat(str(v).strip()).isoformat()
    except Exception:
        raise AccountingError("تاريخ غير صالح")


def to_int(v, field: str = "المبلغ") -> int:
    """يقبل الأرقام العربية والفواصل. الفارغ = 0."""
    if v is None:
        return 0
    s = str(v).translate(_DIGITS).replace(",", "").replace(" ", "").strip()
    if s == "":
        return 0
    try:
        return int(s)
    except ValueError:
        try:
            f = float(s)
        except ValueError:
            raise AccountingError(f"{field}: قيمة غير صالحة")
        if not f.is_integer():
            raise AccountingError(f"{field}: لا يُسمح بالكسور")
        return int(f)


def pos(v, field: str = "المبلغ") -> int:
    n = to_int(v, field)
    if n <= 0:
        raise AccountingError(f"{field} لازم يكون أكبر من صفر")
    return n


def hash_pw(pw: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 240_000).hex()
    return f"pbkdf2${salt}${h}"


def check_pw(pw: str, stored: str) -> bool:
    try:
        _, salt, h = stored.split("$")
    except ValueError:
        return False
    return hmac.compare_digest(hash_pw(pw, salt).split("$")[2], h)


# ───────────────────────── دليل الحسابات ─────────────────────────
# (code, name, type, kind, normal)
CHART = [
    ("1010", "الصندوق الرئيسي", "asset", "liquid", "D"),
    ("1020", "رصيد المحفظة الإلكترونية", "asset", "liquid", "D"),
    ("1100", "ذمم الشوبات", "asset", "control", "D"),
    ("1150", "أرصدة الخطوط", "asset", "control", "D"),
    ("1200", "ذمم المندوبين", "asset", "control", "D"),
    ("1300", "مخزون الكروت", "asset", "control", "D"),
    ("1400", "سلف الموظفين", "asset", "control", "D"),
    ("3010", "رأس المال المبدئي", "equity", "capital", "C"),
    ("3020", "إضافات رأس المال", "equity", "capital", "C"),
    ("3030", "مسحوبات المالك", "equity", "drawings", "D"),
    ("4010", "عمولات الشوبات", "revenue", "rev", "C"),
    ("4020", "أرباح الكروت", "revenue", "rev", "C"),
    ("4030", "أرباح الخطوط والمندوبين", "revenue", "rev", "C"),
    ("4040", "أرباح عشوائية وإيرادات أخرى", "revenue", "rev", "C"),
    ("4900", "زيادات الجرد", "revenue", "rev", "C"),
    ("5010", "الرواتب", "expense", "payroll", "D"),
    ("5300", "عمولات المندوبين", "expense", "exp", "D"),
    ("5400", "تالف وملغي الكروت", "expense", "exp", "D"),
    ("5900", "عجز الجرد", "expense", "exp", "D"),
]
DEFAULT_EXPENSES = ["إيجار المكتب", "كهرباء ومولدة", "الإنترنت والاتصالات",
                    "الوقود والنقل", "الصيانة", "القرطاسية", "نثرية", "مصاريف أخرى"]
CTRL = {"shop": "1100", "line": "1150", "agent": "1200", "card": "1300", "employee": "1400"}
PTYPE_LABEL = {"shop": "شوب", "line": "خط", "agent": "مندوب", "card": "كارت", "employee": "موظف"}
FUND_CHECKED = ("1010", "1020", "1150")  # حسابات ما تنزل تحت الصفر

DEFAULT_SETTINGS = {
    "business_name": "نظام المحفظة المحاسبي",
    "block_negative": "1",
    "agent_alert": "5000000",
    "line_low": "100000",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, pw_hash TEXT NOT NULL,
  role TEXT NOT NULL CHECK(role IN('admin','staff')), full_name TEXT DEFAULT '',
  active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS accounts(
  id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
  type TEXT NOT NULL, kind TEXT NOT NULL, normal TEXT NOT NULL CHECK(normal IN('D','C')),
  active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS parties(
  id INTEGER PRIMARY KEY, ptype TEXT NOT NULL, name TEXT NOT NULL, phone TEXT DEFAULT '',
  note TEXT DEFAULT '', agent_id INTEGER REFERENCES parties(id), salary INTEGER NOT NULL DEFAULT 0,
  last_cost INTEGER NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL,
  UNIQUE(ptype,name));
CREATE TABLE IF NOT EXISTS entries(
  id INTEGER PRIMARY KEY, date TEXT NOT NULL, kind TEXT NOT NULL, section TEXT,
  description TEXT NOT NULL DEFAULT '', ref TEXT, party_id INTEGER, amount INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'posted' CHECK(status IN('posted','void')),
  void_reason TEXT, voided_by TEXT, voided_at TEXT, closing_id INTEGER,
  created_by TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS lines(
  id INTEGER PRIMARY KEY, entry_id INTEGER NOT NULL REFERENCES entries(id),
  account_id INTEGER NOT NULL REFERENCES accounts(id), party_id INTEGER REFERENCES parties(id),
  debit INTEGER NOT NULL DEFAULT 0 CHECK(debit>=0), credit INTEGER NOT NULL DEFAULT 0 CHECK(credit>=0),
  qty INTEGER NOT NULL DEFAULT 0, CHECK(debit=0 OR credit=0));
CREATE TABLE IF NOT EXISTS closings(
  id INTEGER PRIMARY KEY, date TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'draft',
  note TEXT DEFAULT '', total_variance INTEGER DEFAULT 0, closed_by TEXT, closed_at TEXT,
  reopened_by TEXT, reopened_at TEXT, reopen_reason TEXT);
CREATE TABLE IF NOT EXISTS closing_items(
  id INTEGER PRIMARY KEY, closing_id INTEGER NOT NULL REFERENCES closings(id),
  key TEXT, label TEXT, unit TEXT, expected INTEGER, actual INTEGER, variance INTEGER,
  value_variance INTEGER DEFAULT 0, reason TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS audit(
  id INTEGER PRIMARY KEY, ts TEXT NOT NULL, usr TEXT, action TEXT NOT NULL, detail TEXT);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE INDEX IF NOT EXISTS ix_lines_entry ON lines(entry_id);
CREATE INDEX IF NOT EXISTS ix_lines_acct ON lines(account_id, party_id);
CREATE INDEX IF NOT EXISTS ix_entries_date ON entries(date, status);
CREATE INDEX IF NOT EXISTS ix_closings_date ON closings(date, status);
"""
# في PostgreSQL: مفاتيح تلقائية، وأعداد 64-بت (المبالغ بالدينار تتجاوز حد 32-بت بسهولة)
PG_SCHEMA = SCHEMA.replace("INTEGER PRIMARY KEY", "BIGSERIAL PRIMARY KEY").replace("INTEGER", "BIGINT")


# ───────────────────────── تعريف العمليات (تُولّد النماذج تلقائياً) ─────────────────────────
def F(name, label, ftype, req=True, hint=""):
    return dict(name=name, label=label, type=ftype, required=req, hint=hint)


OPS = {
    # رأس المال
    "capital_initial": dict(label="رأس مال مبدئي", group="capital", fields=[
        F("amount", "المبلغ", "money"), F("account", "يُودَع في", "liquid"), F("note", "ملاحظة", "text", False)]),
    "capital_add": dict(label="إضافة لرأس المال", group="capital", fields=[
        F("amount", "المبلغ", "money"), F("account", "يُودَع في", "liquid"), F("note", "ملاحظة", "text", False)]),
    "capital_draw": dict(label="سحب من رأس المال / مسحوبات المالك", group="capital", fields=[
        F("amount", "المبلغ", "money"), F("account", "يُسحب من", "source_liquid"), F("note", "ملاحظة", "text", False)]),
    # الشوبات
    "shop_supply": dict(label="تزويد شوب", group="shops", section="shops", fields=[
        F("shop_id", "الشوب", "shop"), F("amount", "المبلغ المسلّم", "money"),
        F("commission", "عمولتنا (تُضاف على الشوب)", "money", False), F("source", "من حساب", "source"),
        F("note", "ملاحظة", "text", False)]),
    "shop_collect": dict(label="استلام من شوب", group="shops", section="shops", fields=[
        F("shop_id", "الشوب", "shop"), F("amount", "المبلغ", "money"), F("account", "يُودَع في", "dest"),
        F("note", "ملاحظة", "text", False)]),
    "shop_pay": dict(label="دفع لشوب", group="shops", section="shops", fields=[
        F("shop_id", "الشوب", "shop"), F("amount", "المبلغ", "money"), F("account", "يُدفع من", "source"),
        F("note", "ملاحظة", "text", False)]),
    # الكارت
    "card_buy": dict(label="شراء كروت", group="cards", section="cards", fields=[
        F("card_id", "نوع الكارت", "card"), F("qty", "العدد", "money"), F("unit_cost", "سعر شراء الكارت", "money"),
        F("account", "يُدفع من", "source"), F("note", "ملاحظة", "text", False)]),
    "card_sell": dict(label="بيع كروت", group="cards", section="cards", fields=[
        F("card_id", "نوع الكارت", "card"), F("qty", "العدد", "money"), F("unit_price", "سعر بيع الكارت", "money"),
        F("account", "يُودَع في", "dest"), F("note", "ملاحظة", "text", False)]),
    "card_return": dict(label="كروت مرتجعة من زبون", group="cards", section="cards", fields=[
        F("card_id", "نوع الكارت", "card"), F("qty", "العدد", "money"), F("unit_price", "سعر الكارت المسترد", "money"),
        F("account", "يُدفع من", "source"), F("note", "ملاحظة", "text", False)]),
    "card_writeoff": dict(label="كروت تالفة / ملغية", group="cards", section="cards", fields=[
        F("card_id", "نوع الكارت", "card"), F("qty", "العدد", "money"), F("note", "السبب", "text", False)]),
    # المندوبين والخطوط
    "agent_supply": dict(label="تسليم رصيد لمندوب", group="agents", section="agents", fields=[
        F("agent_id", "المندوب", "agent"), F("amount", "المبلغ المسلّم", "money"),
        F("profit", "ربحنا (يُضاف على المندوب)", "money", False), F("source", "من حساب", "source"),
        F("note", "ملاحظة", "text", False)]),
    "agent_collect": dict(label="استلام من مندوب", group="agents", section="agents", fields=[
        F("agent_id", "المندوب", "agent"), F("amount", "المبلغ", "money"), F("account", "يُودَع في", "dest"),
        F("note", "ملاحظة", "text", False)]),
    "agent_commission": dict(label="عمولة مندوب", group="agents", section="agents", fields=[
        F("agent_id", "المندوب", "agent"), F("amount", "مبلغ العمولة", "money"),
        F("note", "ملاحظة", "text", False)]),
    "line_topup": dict(label="شحن حساب خط", group="agents", section="agents", fields=[
        F("line_id", "الخط", "line"), F("amount", "المبلغ", "money"), F("source", "يُدفع من", "source_liquid"),
        F("note", "ملاحظة", "text", False)]),
    "line_sale": dict(label="بيع من حساب خط", group="agents", section="agents", fields=[
        F("line_id", "الخط", "line"), F("amount", "رصيد الخط المباع", "money"),
        F("profit", "ربحنا", "money", False), F("account", "يُودَع في", "dest"),
        F("note", "ملاحظة", "text", False)]),
    # مصروفات، رواتب، أرباح، تحويلات
    "expense": dict(label="مصروف", group="expenses", fields=[
        F("category", "التصنيف", "expcat"), F("amount", "المبلغ", "money"), F("account", "يُدفع من", "source"),
        F("note", "التفاصيل", "text", False)]),
    "payroll": dict(label="صرف راتب", group="payroll", fields=[
        F("employee_id", "الموظف", "employee"), F("month", "عن شهر", "month"),
        F("base", "الراتب الأساسي (فارغ = راتبه المسجّل)", "money", False), F("bonus", "مكافآت", "money", False),
        F("penalty", "استقطاعات / خصم", "money", False), F("advance_ded", "خصم سلف", "money", False),
        F("account", "يُدفع من", "source"), F("note", "ملاحظة", "text", False)]),
    "advance": dict(label="سلفة موظف", group="payroll", fields=[
        F("employee_id", "الموظف", "employee"), F("amount", "المبلغ", "money"), F("account", "يُدفع من", "source"),
        F("note", "ملاحظة", "text", False)]),
    "random_income": dict(label="ربح عشوائي / إيراد آخر", group="income", fields=[
        F("amount", "المبلغ", "money"), F("account", "يُودَع في", "dest"), F("note", "المصدر", "text", True)]),
    "transfer": dict(label="تحويل داخلي", group="transfers", fields=[
        F("source", "من", "source"), F("account", "إلى", "dest"), F("amount", "المبلغ", "money"),
        F("note", "ملاحظة", "text", False)]),
}
SECTION_LABEL = {"shops": "الشوبات", "cards": "الكارت", "agents": "المندوبين والخطوط"}


# ───────────────────────── المحرك ─────────────────────────
class Ledger:
    def __init__(self, path=None, url=None):
        self.url = url if url is not None else (None if path else load_db_url())
        self.is_pg = bool(self.url)
        self._tl, self._lock, self._pool = threading.local(), threading.Lock(), []
        if self.is_pg:
            if not re.match(r"^postgres(ql)?://", self.url):
                raise RuntimeError("رابط قاعدة البيانات لازم يبدأ بـ postgresql://")
            if psycopg is None:
                raise RuntimeError('مكتبة PostgreSQL غير مثبّتة. نفّذ:  pip install "psycopg[binary]"')
            self.path = None
            self.data_dir = BASE_DIR / "data"
        else:
            self.path = Path(path or os.environ.get("WALLET_DB") or DEFAULT_DB)
            self.data_dir = self.path.parent
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.init()

    def db_label(self):
        return "PostgreSQL" if self.is_pg else "SQLite"

    # PostgreSQL: مجموعة اتصالات صغيرة (pool) بدل فتح اتصال جديد لكل استعلام
    def _checkout(self):
        with self._lock:
            while self._pool:
                c = self._pool.pop()
                if not c.raw.closed:
                    return c
        return _PgConn(psycopg.connect(self.url, cursor_factory=psycopg.ClientCursor))

    def _checkin(self, c):
        with self._lock:
            if len(self._pool) < 5:
                self._pool.append(c)
                return
        c.close()

    @contextmanager
    def _pg_ctx(self):
        tl = self._tl
        nested = getattr(tl, "c", None) is not None  # conn() داخل conn(): نفس الاتصال والمعاملة
        c = tl.c if nested else self._checkout()
        if not nested:
            tl.c = c
        ok = False
        try:
            yield c
            ok = True
        finally:
            if not nested:
                tl.c = None
                try:
                    c.commit() if ok else c.rollback()
                    self._checkin(c)
                except Exception:
                    try:
                        c.close()
                    except Exception:
                        pass
                    if ok:
                        raise

    @contextmanager
    def conn(self):
        if self.is_pg:
            with self._pg_ctx() as c:
                yield c
            return
        c = sqlite3.connect(self.path, timeout=30)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        try:
            yield c
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()

    def _write_lock(self, c):
        """يسلسل عمليات الكتابة المحاسبية: لو موظفين سجّلوا بنفس اللحظة ما يتجاوزون الرصيد."""
        if self.is_pg:
            c.execute("SELECT pg_advisory_xact_lock(727001)")
        else:
            c.execute("BEGIN IMMEDIATE")

    def init(self):
        if not self.is_pg:
            with self.conn() as c:
                c.execute("PRAGMA journal_mode=WAL")  # قراءة وكتابة بنفس الوقت بدون تعطيل
        with self.conn() as c:
            c.executescript(PG_SCHEMA if self.is_pg else SCHEMA)
            if not self.is_pg and "user" in [r["name"] for r in c.execute("PRAGMA table_info(audit)")]:
                c.execute("ALTER TABLE audit RENAME COLUMN user TO usr")  # ترحيل قواعد قديمة
            if not c.execute("SELECT 1 FROM accounts LIMIT 1").fetchone():
                for code, name, typ, kind, normal in CHART:
                    c.execute("INSERT INTO accounts(code,name,type,kind,normal) VALUES(?,?,?,?,?)",
                              (code, name, typ, kind, normal))
                for i, n in enumerate(DEFAULT_EXPENSES, 1):
                    c.execute("INSERT INTO accounts(code,name,type,kind,normal) VALUES(?,?,'expense','expcat','D')",
                              (f"51{i:02d}", n))
            for k, v in DEFAULT_SETTINGS.items():
                c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (k, v))
        if not self.is_pg:
            try:
                self.path.chmod(0o600)
            except OSError:
                pass

    # ── إعدادات ومستخدمون وتدقيق ──
    def setting(self, key, default=""):
        with self.conn() as c:
            r = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return r["value"] if r else default

    def set_setting(self, key, value, user="system"):
        with self.conn() as c:
            c.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                      (key, str(value)))
            self._audit(c, user, "setting", f"{key} = {value}")

    def _audit(self, c, user, action, detail=""):
        c.execute("INSERT INTO audit(ts,usr,action,detail) VALUES(?,?,?,?)", (now(), user, action, detail))

    def audit_log(self, limit=300):
        with self.conn() as c:
            return [dict(r) for r in c.execute(
                'SELECT id, ts, usr AS "user", action, detail FROM audit ORDER BY id DESC LIMIT ?', (limit,))]

    def log(self, user, action, detail=""):
        with self.conn() as c:
            self._audit(c, user, action, detail)

    def users_count(self):
        with self.conn() as c:
            return c.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    def create_user(self, username, password, role="staff", full_name="", by="system"):
        username = (username or "").strip()
        if len(username) < 3:
            raise AccountingError("اسم المستخدم قصير")
        if len(password or "") < 6:
            raise AccountingError("كلمة المرور لازم 6 أحرف على الأقل")
        if role not in ("admin", "staff"):
            raise AccountingError("صلاحية غير صالحة")
        with self.conn() as c:
            try:
                c.execute("INSERT INTO users(username,pw_hash,role,full_name,created_at) VALUES(?,?,?,?,?)",
                          (username, hash_pw(password), role, full_name.strip(), now()))
            except integrity_errors():
                raise AccountingError("اسم المستخدم موجود")
            self._audit(c, by, "user_create", f"{username} ({role})")

    def verify_user(self, username, password):
        with self.conn() as c:
            r = c.execute("SELECT * FROM users WHERE username=? AND active=1", (username.strip(),)).fetchone()
        return dict(r) if r and check_pw(password, r["pw_hash"]) else None

    def get_user(self, uid):
        with self.conn() as c:
            r = c.execute("SELECT * FROM users WHERE id=? AND active=1", (uid,)).fetchone()
        return dict(r) if r else None

    def users(self):
        with self.conn() as c:
            return [dict(r) for r in c.execute("SELECT id,username,role,full_name,active,created_at FROM users ORDER BY id")]

    def set_user_active(self, uid, active, by):
        with self.conn() as c:
            u = c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
            if not u:
                raise AccountingError("مستخدم غير موجود")
            if not active and u["role"] == "admin":
                n = c.execute("SELECT COUNT(*) FROM users WHERE role='admin' AND active=1 AND id!=?", (uid,)).fetchone()[0]
                if n == 0:
                    raise AccountingError("لا يمكن تعطيل آخر مدير")
            c.execute("UPDATE users SET active=? WHERE id=?", (1 if active else 0, uid))
            self._audit(c, by, "user_active", f"{u['username']} -> {int(bool(active))}")

    def change_password(self, uid, new_pw, by):
        if len(new_pw or "") < 6:
            raise AccountingError("كلمة المرور لازم 6 أحرف على الأقل")
        with self.conn() as c:
            c.execute("UPDATE users SET pw_hash=? WHERE id=?", (hash_pw(new_pw), uid))
            self._audit(c, by, "password_change", f"user #{uid}")

    # ── حسابات وأطراف ──
    def accounts(self, kind=None):
        with self.conn() as c:
            q = "SELECT * FROM accounts WHERE active=1" + (" AND kind=?" if kind else "") + " ORDER BY code"
            return [dict(r) for r in c.execute(q, (kind,) if kind else ())]

    def add_expense_category(self, name, user):
        name = (name or "").strip()
        if not name:
            raise AccountingError("اكتب اسم التصنيف")
        with self.conn() as c:
            if c.execute("SELECT 1 FROM accounts WHERE name=? AND kind='expcat'", (name,)).fetchone():
                raise AccountingError("التصنيف موجود")
            last = c.execute("SELECT MAX(code) FROM accounts WHERE kind='expcat'").fetchone()[0]
            nxt = int(last) + 1
            if nxt > 5199:
                raise AccountingError("وصلت الحد الأعلى للتصنيفات")
            c.execute("INSERT INTO accounts(code,name,type,kind,normal) VALUES(?,?,'expense','expcat','D')",
                      (str(nxt), name))
            self._audit(c, user, "expcat_add", name)

    def add_party(self, ptype, name, user, phone="", note="", agent_id=None, salary=0):
        if ptype not in PTYPE_LABEL:
            raise AccountingError("نوع غير صالح")
        name = (name or "").strip()
        if not name:
            raise AccountingError("اكتب الاسم")
        salary = to_int(salary, "الراتب")
        with self.conn() as c:
            if agent_id:
                self._party(c, int(agent_id), "agent")
            try:
                cur = c.execute(
                    "INSERT INTO parties(ptype,name,phone,note,agent_id,salary,created_at) VALUES(?,?,?,?,?,?,?)",
                    (ptype, name, phone.strip(), note.strip(), int(agent_id) if agent_id else None, salary, now()))
            except integrity_errors():
                raise AccountingError(f"{PTYPE_LABEL[ptype]} بنفس الاسم موجود")
            self._audit(c, user, "party_add", f"{PTYPE_LABEL[ptype]}: {name}")
            return cur.lastrowid

    def set_party_active(self, pid, active, user):
        with self.conn() as c:
            p = c.execute("SELECT * FROM parties WHERE id=?", (pid,)).fetchone()
            if not p:
                raise AccountingError("غير موجود")
            if not active:
                b, q = self._bal(c, CTRL[p["ptype"]], pid)
                if b != 0 or q != 0:
                    raise AccountingError("لا يمكن تعطيله وفيه رصيد/كمية. صفّر رصيده أولاً")
            c.execute("UPDATE parties SET active=? WHERE id=?", (1 if active else 0, pid))
            self._audit(c, user, "party_active", f"{p['name']} -> {int(bool(active))}")

    def update_salary(self, pid, salary, user):
        with self.conn() as c:
            self._party(c, pid, "employee")
            c.execute("UPDATE parties SET salary=? WHERE id=?", (to_int(salary, "الراتب"), pid))
            self._audit(c, user, "salary_set", f"#{pid} = {salary}")

    def _party(self, c, pid, ptype=None):
        try:
            pid = int(pid)
        except (TypeError, ValueError):
            raise AccountingError(f"اختر {PTYPE_LABEL.get(ptype, 'الطرف')}")
        p = c.execute("SELECT * FROM parties WHERE id=? AND active=1", (pid,)).fetchone()
        if not p or (ptype and p["ptype"] != ptype):
            raise AccountingError(f"{PTYPE_LABEL.get(ptype, 'الطرف')} غير موجود أو معطّل")
        return p

    def party(self, pid):
        with self.conn() as c:
            r = c.execute("SELECT * FROM parties WHERE id=?", (pid,)).fetchone()
        return dict(r) if r else None

    def parties(self, ptype, upto=None, include_inactive=False):
        code = CTRL[ptype]
        sql = """SELECT p.*, COALESCE(b.bal,0) AS balance, COALESCE(b.qty,0) AS qty FROM parties p
          LEFT JOIN (SELECT l.party_id, SUM(l.debit-l.credit) bal, SUM(l.qty) qty FROM lines l
                     JOIN entries e ON e.id=l.entry_id JOIN accounts a ON a.id=l.account_id
                     WHERE e.status='posted' AND a.code=:code AND (:upto IS NULL OR e.date<=:upto)
                     GROUP BY l.party_id) b ON b.party_id=p.id
          WHERE p.ptype=:pt AND (:inact=1 OR p.active=1) ORDER BY p.active DESC, p.name"""
        with self.conn() as c:
            return [dict(r) for r in c.execute(sql, dict(code=code, upto=upto, pt=ptype, inact=1 if include_inactive else 0))]

    # ── أرصدة ──
    def _bal(self, c, code, party_id=None, upto=None):
        r = c.execute("""SELECT COALESCE(SUM(l.debit-l.credit),0) b, COALESCE(SUM(l.qty),0) q
            FROM lines l JOIN entries e ON e.id=l.entry_id JOIN accounts a ON a.id=l.account_id
            WHERE e.status='posted' AND a.code=? AND (? IS NULL OR l.party_id=?) AND (? IS NULL OR e.date<=?)""",
                      (code, party_id, party_id, upto, upto)).fetchone()
        return r["b"], r["q"]

    def trial_balance(self, upto=None, start=None):
        sql = """WITH pl AS (SELECT l.account_id, l.debit, l.credit FROM lines l JOIN entries e ON e.id=l.entry_id
                   WHERE e.status='posted' AND (:start IS NULL OR e.date>=:start) AND (:end IS NULL OR e.date<=:end))
                 SELECT a.id,a.code,a.name,a.type,a.kind,a.normal,
                        COALESCE(SUM(pl.debit),0) AS debit, COALESCE(SUM(pl.credit),0) AS credit
                 FROM accounts a LEFT JOIN pl ON pl.account_id=a.id WHERE a.active=1 GROUP BY a.id ORDER BY a.code"""
        with self.conn() as c:
            rows = [dict(r) for r in c.execute(sql, dict(start=start, end=upto))]
        for r in rows:
            r["balance"] = r["debit"] - r["credit"] if r["normal"] == "D" else r["credit"] - r["debit"]
        return rows

    def balances(self, upto=None, start=None):
        return {r["code"]: r["balance"] for r in self.trial_balance(upto, start)}

    # ── بناء القيود ──
    def _aid(self, c, code):
        r = c.execute("SELECT id FROM accounts WHERE code=?", (code,)).fetchone()
        if not r:
            raise AccountingError(f"حساب غير موجود {code}")
        return r["id"]

    def _ref(self, c, v, liquid_only=False):
        s = str(v or "").strip()
        if s.startswith("line:"):
            if liquid_only:
                raise AccountingError("اختر حساب الصندوق أو المحفظة")
            p = self._party(c, s[5:], "line")
            return "1150", p["id"], f"خط {p['name']}"
        code = s[5:] if s.startswith("acct:") else s
        a = c.execute("SELECT * FROM accounts WHERE code=? AND kind='liquid' AND active=1", (code,)).fetchone()
        if not a:
            raise AccountingError("اختر حساب الصندوق/المحفظة")
        return a["code"], None, a["name"]

    def _build(self, c, kind, p):
        L = []

        def Dr(code, amt, party=None, qty=0):
            if amt or qty:
                L.append(dict(code=code, debit=amt, credit=0, party=party, qty=qty))

        def Cr(code, amt, party=None, qty=0):
            if amt or qty:
                L.append(dict(code=code, debit=0, credit=amt, party=party, qty=qty))

        spec = OPS[kind]
        note = (p.get("note") or "").strip()
        party_id, party_name, ref, amount = None, "", None, 0
        extra = ""

        def inv_value(card, q):
            bal, onhand = self._bal(c, "1300", card["id"])
            if onhand > 0:
                return round(bal * q / onhand), onhand
            return q * card["last_cost"], onhand

        if kind in ("capital_initial", "capital_add", "capital_draw"):
            amount = pos(p.get("amount"))
            code, pid, nm = self._ref(c, p.get("account"), liquid_only=True)
            if kind == "capital_initial":
                Dr(code, amount); Cr("3010", amount)
            elif kind == "capital_add":
                Dr(code, amount); Cr("3020", amount)
            else:
                Dr("3030", amount); Cr(code, amount)
            extra = nm
        elif kind in ("shop_supply", "shop_collect", "shop_pay"):
            shop = self._party(c, p.get("shop_id"), "shop")
            party_id, party_name = shop["id"], shop["name"]
            amount = pos(p.get("amount"))
            if kind == "shop_supply":
                com = to_int(p.get("commission"), "العمولة")
                code, pid, nm = self._ref(c, p.get("source"))
                Dr("1100", amount + com, party_id); Cr(code, amount, pid); Cr("4010", com)
                extra = f"عمولة {com:,}" if com else ""
            elif kind == "shop_collect":
                code, pid, nm = self._ref(c, p.get("account"))
                Dr(code, amount, pid); Cr("1100", amount, party_id)
            else:
                code, pid, nm = self._ref(c, p.get("account"))
                Dr("1100", amount, party_id); Cr(code, amount, pid)
        elif kind in ("card_buy", "card_sell", "card_return", "card_writeoff"):
            card = self._party(c, p.get("card_id"), "card")
            party_id, party_name = card["id"], card["name"]
            qty = pos(p.get("qty"), "العدد")
            amount = qty
            if kind == "card_buy":
                unit = pos(p.get("unit_cost"), "سعر الشراء")
                total = qty * unit; amount = total
                code, pid, nm = self._ref(c, p.get("account"))
                Dr("1300", total, party_id, qty); Cr(code, total, pid)
                c.execute("UPDATE parties SET last_cost=? WHERE id=?", (unit, party_id))
                extra = f"{qty:,} × {unit:,}"
            elif kind == "card_sell":
                unit = pos(p.get("unit_price"), "سعر البيع")
                cost, onhand = inv_value(card, qty)
                if qty > onhand:
                    raise AccountingError(f"المتوفر من «{card['name']}» {onhand:,} فقط")
                price = qty * unit; amount = price
                code, pid, nm = self._ref(c, p.get("account"))
                Dr(code, price, pid); Cr("1300", cost, party_id, -qty)
                profit = price - cost
                if profit >= 0:
                    Cr("4020", profit)
                else:
                    Dr("4020", -profit)
                extra = f"{qty:,} × {unit:,} | ربح {profit:,}"
            elif kind == "card_return":
                unit = pos(p.get("unit_price"), "سعر الاسترداد")
                cost, _ = inv_value(card, qty)
                refund = qty * unit; amount = refund
                code, pid, nm = self._ref(c, p.get("account"))
                Dr("1300", cost, party_id, qty); Cr(code, refund, pid)
                diff = refund - cost
                if diff > 0:
                    Dr("4020", diff)
                else:
                    Cr("4020", -diff)
                extra = f"{qty:,} كارت"
            else:
                cost, onhand = inv_value(card, qty)
                if qty > onhand:
                    raise AccountingError(f"المتوفر من «{card['name']}» {onhand:,} فقط")
                amount = cost
                Dr("5400", cost); Cr("1300", cost, party_id, -qty)
                extra = f"{qty:,} كارت"
        elif kind in ("agent_supply", "agent_collect", "agent_commission"):
            ag = self._party(c, p.get("agent_id"), "agent")
            party_id, party_name = ag["id"], ag["name"]
            amount = pos(p.get("amount"))
            if kind == "agent_supply":
                profit = to_int(p.get("profit"), "الربح")
                code, pid, nm = self._ref(c, p.get("source"))
                Dr("1200", amount + profit, party_id); Cr(code, amount, pid); Cr("4030", profit)
                extra = f"ربح {profit:,}" if profit else ""
            elif kind == "agent_collect":
                code, pid, nm = self._ref(c, p.get("account"))
                Dr(code, amount, pid); Cr("1200", amount, party_id)
            else:
                Dr("5300", amount); Cr("1200", amount, party_id)
        elif kind in ("line_topup", "line_sale"):
            ln = self._party(c, p.get("line_id"), "line")
            party_id, party_name = ln["id"], f"{ln['name']} {ln['phone']}".strip()
            amount = pos(p.get("amount"))
            if kind == "line_topup":
                code, pid, nm = self._ref(c, p.get("source"), liquid_only=True)
                Dr("1150", amount, party_id); Cr(code, amount, pid)
            else:
                profit = to_int(p.get("profit"), "الربح")
                code, pid, nm = self._ref(c, p.get("account"), liquid_only=True)
                Dr(code, amount + profit, pid); Cr("1150", amount, party_id); Cr("4030", profit)
                extra = f"ربح {profit:,}" if profit else ""
        elif kind == "expense":
            cat = c.execute("SELECT * FROM accounts WHERE code=? AND kind='expcat' AND active=1",
                            (str(p.get("category") or ""),)).fetchone()
            if not cat:
                raise AccountingError("اختر تصنيف المصروف")
            amount = pos(p.get("amount"))
            code, pid, nm = self._ref(c, p.get("account"))
            Dr(cat["code"], amount); Cr(code, amount, pid)
            party_name = cat["name"]
        elif kind == "advance":
            emp = self._party(c, p.get("employee_id"), "employee")
            party_id, party_name = emp["id"], emp["name"]
            amount = pos(p.get("amount"))
            code, pid, nm = self._ref(c, p.get("account"))
            Dr("1400", amount, party_id); Cr(code, amount, pid)
        elif kind == "payroll":
            emp = self._party(c, p.get("employee_id"), "employee")
            party_id, party_name = emp["id"], emp["name"]
            month = str(p.get("month") or "").strip()
            try:
                datetime.strptime(month, "%Y-%m")
            except ValueError:
                raise AccountingError("اختر الشهر")
            if c.execute("SELECT 1 FROM entries WHERE kind='payroll' AND status='posted' AND party_id=? AND ref=?",
                         (party_id, month)).fetchone():
                raise AccountingError(f"راتب {emp['name']} عن شهر {month} مصروف مسبقاً")
            base = to_int(p.get("base"), "الأساسي") or emp["salary"]
            bonus, pen = to_int(p.get("bonus"), "المكافآت"), to_int(p.get("penalty"), "الاستقطاع")
            ded = to_int(p.get("advance_ded"), "خصم السلف")
            if base <= 0:
                raise AccountingError("الراتب الأساسي صفر. سجّل راتب الموظف أو اكتبه هنا")
            expense = base + bonus - pen
            net = expense - ded
            if expense <= 0 or net < 0:
                raise AccountingError("الاستقطاعات أكبر من الراتب")
            owed, _ = self._bal(c, "1400", party_id)
            if ded > owed:
                raise AccountingError(f"خصم السلف أكبر من سلفه المتبقية ({owed:,})")
            code, pid, nm = self._ref(c, p.get("account"))
            Dr("5010", expense); Cr(code, net, pid); Cr("1400", ded, party_id)
            amount, ref = net, month
            extra = f"شهر {month} | صافي {net:,}"
        elif kind == "random_income":
            amount = pos(p.get("amount"))
            if not note:
                raise AccountingError("اكتب مصدر الربح")
            code, pid, nm = self._ref(c, p.get("account"))
            Dr(code, amount, pid); Cr("4040", amount)
        elif kind == "transfer":
            amount = pos(p.get("amount"))
            sc, sp, sn = self._ref(c, p.get("source"))
            dc, dp, dn = self._ref(c, p.get("account"))
            if (sc, sp) == (dc, dp):
                raise AccountingError("المصدر والوجهة نفس الحساب")
            Dr(dc, amount, dp); Cr(sc, amount, sp)
            extra = f"{sn} ← {dn}".replace("←", "إلى") if False else f"من {sn} إلى {dn}"
        else:
            raise AccountingError("عملية غير معروفة")

        desc = spec["label"] + (f" — {party_name}" if party_name else "")
        if extra:
            desc += f" ({extra})"
        if note:
            desc += f" — {note}"
        return dict(lines=L, desc=desc, party_id=party_id, amount=amount, section=spec.get("section"), ref=ref)

    def _assert_open(self, c, day):
        if c.execute("SELECT 1 FROM closings WHERE date=? AND status='closed'", (day,)).fetchone():
            raise AccountingError(f"يوم {day} مُقفل. اطلب من المدير إعادة فتحه")

    def _check_funds(self, c, lines):
        if self.setting("block_negative", "1") != "1":
            return
        agg = {}
        for l in lines:
            if l["code"] in FUND_CHECKED:
                k = (l["code"], l["party"])
                agg[k] = agg.get(k, 0) + l["debit"] - l["credit"]
        for (code, pid), net in agg.items():
            if net < 0:
                bal, _ = self._bal(c, code, pid)
                if bal + net < 0:
                    nm = (c.execute("SELECT name FROM parties WHERE id=?", (pid,)).fetchone() or [None])[0] if pid else \
                        c.execute("SELECT name FROM accounts WHERE code=?", (code,)).fetchone()[0]
                    raise AccountingError(f"الرصيد غير كافٍ في «{nm}»: المتاح {bal:,} والمطلوب {-net:,}")

    def _post(self, c, day, kind, user, b, closing_id=None, skip_funds=False):
        self._assert_open(c, day)
        td = sum(l["debit"] for l in b["lines"])
        tc = sum(l["credit"] for l in b["lines"])
        if td != tc or td <= 0 and not any(l["qty"] for l in b["lines"]):
            raise AccountingError("القيد غير متوازن")
        if not skip_funds:
            self._check_funds(c, b["lines"])
        cur = c.execute(
            """INSERT INTO entries(date,kind,section,description,ref,party_id,amount,closing_id,created_by,created_at)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (day, kind, b.get("section"), b["desc"], b.get("ref"), b.get("party_id"), b["amount"],
             closing_id, user, now()))
        eid = cur.lastrowid
        for l in b["lines"]:
            c.execute("INSERT INTO lines(entry_id,account_id,party_id,debit,credit,qty) VALUES(?,?,?,?,?,?)",
                      (eid, self._aid(c, l["code"]), l["party"], l["debit"], l["credit"], l["qty"]))
        self._audit(c, user, "post", f"#{eid} {b['desc']} | {b['amount']:,}")
        return eid

    def record(self, kind, user, day=None, **p) -> int:
        if kind not in OPS:
            raise AccountingError("عملية غير معروفة")
        day = parse_date(day or today())
        with self.conn() as c:
            self._write_lock(c)
            b = self._build(c, kind, p)
            return self._post(c, day, kind, user, b)

    def void_entry(self, entry_id, reason, user):
        reason = (reason or "").strip()
        if not reason:
            raise AccountingError("اكتب سبب الإلغاء")
        with self.conn() as c:
            self._write_lock(c)
            e = c.execute("SELECT * FROM entries WHERE id=?", (entry_id,)).fetchone()
            if not e or e["status"] != "posted":
                raise AccountingError("القيد غير موجود أو ملغي مسبقاً")
            if e["closing_id"]:
                raise AccountingError("هذا قيد جرد. أعد فتح اليوم من صفحة المطابقة")
            self._assert_open(c, e["date"])
            c.execute("UPDATE entries SET status='void', void_reason=?, voided_by=?, voided_at=? WHERE id=?",
                      (reason, user, now(), entry_id))
            for r in c.execute("""SELECT DISTINCT l.party_id FROM lines l JOIN accounts a ON a.id=l.account_id
                                  WHERE l.entry_id=? AND a.code='1300'""", (entry_id,)).fetchall():
                if r["party_id"] and self._bal(c, "1300", r["party_id"])[1] < 0:
                    raise AccountingError("الإلغاء يسبب كمية كروت سالبة. ألغِ عمليات البيع أولاً")
            self._audit(c, user, "void", f"#{entry_id} — {reason}")

    # ── استعلامات القيود ──
    def entries(self, kinds=None, start=None, end=None, party_id=None, limit=300, section=None):
        w, a = ["1=1"], []
        if kinds:
            w.append(f"e.kind IN ({','.join('?' * len(kinds))})"); a += list(kinds)
        if start:
            w.append("e.date>=?"); a.append(start)
        if end:
            w.append("e.date<=?"); a.append(end)
        if party_id:
            w.append("e.party_id=?"); a.append(party_id)
        if section:
            w.append("e.section=?"); a.append(section)
        with self.conn() as c:
            rows = [dict(r) for r in c.execute(
                f"SELECT e.* FROM entries e WHERE {' AND '.join(w)} ORDER BY e.date DESC, e.id DESC LIMIT ?", a + [limit])]
        return rows

    def entry_lines(self, entry_ids):
        if not entry_ids:
            return {}
        with self.conn() as c:
            q = f"""SELECT l.*, a.code, a.name AS account, p.name AS party_name FROM lines l
                    JOIN accounts a ON a.id=l.account_id LEFT JOIN parties p ON p.id=l.party_id
                    WHERE l.entry_id IN ({','.join('?' * len(entry_ids))}) ORDER BY l.id"""
            out = {}
            for r in c.execute(q, list(entry_ids)):
                out.setdefault(r["entry_id"], []).append(dict(r))
        return out

    def statement(self, party_id=None, code=None, start=None, end=None):
        with self.conn() as c:
            if party_id:
                p = c.execute("SELECT * FROM parties WHERE id=?", (party_id,)).fetchone()
                if not p:
                    raise AccountingError("غير موجود")
                code, normal, title = CTRL[p["ptype"]], "D", p["name"]
            else:
                a = c.execute("SELECT * FROM accounts WHERE code=?", (code,)).fetchone()
                if not a:
                    raise AccountingError("حساب غير موجود")
                normal, title = a["normal"], f"{a['code']} — {a['name']}"
            sgn = 1 if normal == "D" else -1
            opening = 0
            if start:
                opening = sgn * self._bal(c, code, party_id, (_date.fromisoformat(start) - timedelta(days=1)).isoformat())[0]
            q = """SELECT e.id, e.date, e.description, l.debit, l.credit, l.qty FROM lines l
                   JOIN entries e ON e.id=l.entry_id JOIN accounts a ON a.id=l.account_id
                   WHERE e.status='posted' AND a.code=? AND (? IS NULL OR l.party_id=?)
                   AND (? IS NULL OR e.date>=?) AND (? IS NULL OR e.date<=?) ORDER BY e.date, e.id, l.id"""
            rows, run = [], opening
            for r in c.execute(q, (code, party_id, party_id, start, start, end, end)):
                run += sgn * (r["debit"] - r["credit"])
                rows.append(dict(r, running=run))
        return dict(title=title, opening=opening, rows=rows, closing=run)

    # ── تقارير ──
    def profit_loss(self, start=None, end=None):
        rows = self.trial_balance(end, start)
        b = {r["code"]: r["balance"] for r in rows}
        rev = [r for r in rows if r["type"] == "revenue" and (r["debit"] or r["credit"])]
        exp = [r for r in rows if r["type"] == "expense" and (r["debit"] or r["credit"])]
        total_rev = sum(r["balance"] for r in rev)
        total_exp = sum(r["balance"] for r in exp)
        general = sum(r["balance"] for r in rows if r["kind"] == "expcat")
        sections = [
            dict(key="shops", name="الشوبات", value=b["4010"]),
            dict(key="cards", name="الكارت", value=b["4020"] - b["5400"]),
            dict(key="agents", name="المندوبين والخطوط", value=b["4030"] - b["5300"]),
            dict(key="random", name="الأرباح العشوائية", value=b["4040"]),
        ]
        gross = sum(s["value"] for s in sections)
        other = [
            dict(name="المصاريف العامة", value=-general),
            dict(name="الرواتب", value=-b["5010"]),
            dict(name="فروقات الجرد (زيادة − عجز)", value=b["4900"] - b["5900"]),
        ]
        return dict(start=start, end=end, revenue=rev, expenses=exp, total_revenue=total_rev,
                    total_expense=total_exp, net=total_rev - total_exp, sections=sections,
                    gross=gross, other=other)

    def daily_profit(self, days=14):
        end = _date.today(); start = end - timedelta(days=days - 1)
        with self.conn() as c:
            got = {r["date"]: r["p"] for r in c.execute("""
                SELECT e.date, SUM(CASE WHEN a.type IN ('revenue','expense') THEN l.credit-l.debit ELSE 0 END) p
                FROM lines l JOIN entries e ON e.id=l.entry_id JOIN accounts a ON a.id=l.account_id
                WHERE e.status='posted' AND e.date BETWEEN ? AND ? GROUP BY e.date""",
                                                       (start.isoformat(), end.isoformat()))}
        return [dict(date=(start + timedelta(days=i)).isoformat(),
                     value=got.get((start + timedelta(days=i)).isoformat(), 0)) for i in range(days)]

    def capital_summary(self, upto=None):
        rows = self.trial_balance(upto)
        b = {r["code"]: r["balance"] for r in rows}
        net = sum(r["balance"] for r in rows if r["type"] == "revenue") - \
            sum(r["balance"] for r in rows if r["type"] == "expense")
        initial, added, drawn = b["3010"], b["3020"], b["3030"]
        equity = initial + added - drawn + net
        comp = [("الصندوق الرئيسي", b["1010"]), ("المحفظة الإلكترونية", b["1020"]), ("ذمم الشوبات", b["1100"]),
                ("أرصدة الخطوط", b["1150"]), ("ذمم المندوبين", b["1200"]), ("مخزون الكروت", b["1300"]),
                ("سلف الموظفين", b["1400"])]
        assets = sum(v for _, v in comp)
        base = initial + added
        return dict(initial=initial, added=added, drawn=drawn, net=net, equity=equity, assets=assets,
                    composition=comp, diff=assets - equity, balanced=(assets == equity),
                    roi=(net / base * 100) if base > 0 else None,
                    over_draw=max(0, drawn - max(net, 0)), cash_liquid=b["1010"] + b["1020"])

    def integrity(self):
        out = []
        with self.conn() as c:
            td, tc = c.execute("""SELECT COALESCE(SUM(l.debit),0) AS d, COALESCE(SUM(l.credit),0) AS c FROM lines l
                                  JOIN entries e ON e.id=l.entry_id WHERE e.status='posted'""").fetchone()
            bad = c.execute("""SELECT COUNT(*) FROM (SELECT e.id FROM entries e JOIN lines l ON l.entry_id=e.id
                               WHERE e.status='posted' GROUP BY e.id HAVING SUM(l.debit)!=SUM(l.credit))""").fetchone()[0]
        out.append(("إجمالي المدين = إجمالي الدائن", td == tc, f"{td:,} / {tc:,}"))
        out.append(("كل قيد متوازن بذاته", bad == 0, "سليم" if bad == 0 else f"{bad} قيد غير متوازن"))
        cs = self.capital_summary()
        out.append(("الموجودات = حقوق الملكية (رأس المال + الأرباح − المسحوبات)", cs["balanced"],
                    f"{cs['assets']:,} / {cs['equity']:,}"))
        neg = [r for r in self.trial_balance() if r["code"] in FUND_CHECKED and r["balance"] < 0]
        out.append(("لا أرصدة سالبة في الصندوق/المحفظة/الخطوط", not neg, "سليم" if not neg else "، ".join(r["name"] for r in neg)))
        negl = [p["name"] for p in self.parties("line") if p["balance"] < 0]
        out.append(("لا أرصدة سالبة في حسابات الخطوط", not negl, "سليم" if not negl else "، ".join(negl)))
        badc = [p["name"] for p in self.parties("card") if p["qty"] < 0 or (p["qty"] == 0 and p["balance"] != 0)]
        out.append(("اتساق كمية وقيمة الكروت", not badc, "سليم" if not badc else "، ".join(badc)))
        uc = self.unclosed_days()
        out.append(("كل الأيام السابقة مُقفلة (مطابقة وجرد)", not [d for d in uc if d < today()],
                    "سليم" if not [d for d in uc if d < today()] else f"{len([d for d in uc if d < today()])} يوم غير مُقفل"))
        return out

    def unclosed_days(self, limit=60):
        with self.conn() as c:
            return [r[0] for r in c.execute("""
                SELECT DISTINCT e.date FROM entries e WHERE e.status='posted' AND e.closing_id IS NULL
                AND e.date NOT IN (SELECT date FROM closings WHERE status='closed') ORDER BY e.date DESC LIMIT ?""", (limit,))]

    def alerts(self):
        out = []
        aa, ll = int(self.setting("agent_alert", "5000000")), int(self.setting("line_low", "100000"))
        for a in self.parties("agent"):
            if a["balance"] > aa:
                out.append(("warn", f"المندوب {a['name']} عليه {a['balance']:,} (فوق الحد {aa:,})"))
        for l in self.parties("line"):
            if l["balance"] < ll:
                out.append(("warn", f"رصيد الخط {l['name']} واطي: {l['balance']:,}"))
        for lab, ok, det in self.integrity():
            if not ok and "مُقفلة" not in lab:
                out.append(("bad", f"{lab}: {det}"))
        return out

    # ── المطابقة والجرد ──
    def closing_sheet(self, day):
        rows = []
        with self.conn() as c:
            for a in c.execute("SELECT * FROM accounts WHERE kind='liquid' AND active=1 ORDER BY code"):
                b, _ = self._bal(c, a["code"], None, day)
                rows.append(dict(key=f"acct:{a['code']}", label=a["name"], unit="iqd", expected=b, group="liquid", required=True))
        for ln in self.parties("line", upto=day):
            rows.append(dict(key=f"line:{ln['id']}", label=f"خط {ln['name']} {ln['phone']}".strip(), unit="iqd",
                             expected=ln["balance"], group="line", required=False))
        for cd in self.parties("card", upto=day):
            rows.append(dict(key=f"card:{cd['id']}", label=f"كروت {cd['name']}", unit="qty",
                             expected=cd["qty"], value=cd["balance"], group="card", required=False))
        return rows

    def closing_for(self, day):
        with self.conn() as c:
            r = c.execute("SELECT * FROM closings WHERE date=? AND status='closed' ORDER BY id DESC", (day,)).fetchone()
        return dict(r) if r else None

    def close_day(self, day, actuals: dict, reasons: dict, user, note=""):
        day = parse_date(day)
        if day > today():
            raise AccountingError("لا يمكن إقفال يوم مستقبلي")
        if self.closing_for(day):
            raise AccountingError("اليوم مُقفل مسبقاً")
        sheet = self.closing_sheet(day)
        items, problems = [], []
        for r in sheet:
            raw = actuals.get(r["key"])
            if raw is None or str(raw).strip() == "":
                if r["required"]:
                    problems.append(f"أدخل الرصيد الفعلي لـ {r['label']}")
                continue
            try:
                actual = to_int(raw, r["label"])
            except AccountingError as e:
                problems.append(str(e)); continue
            if actual < 0:
                problems.append(f"{r['label']}: القيمة لا تكون سالبة"); continue
            var = actual - r["expected"]
            reason = (reasons.get(r["key"]) or "").strip()
            if var and not reason:
                problems.append(f"{r['label']}: فرق {var:+,} — اكتب سبب الفرق")
            items.append(dict(r, actual=actual, variance=var, reason=reason))
        if problems:
            raise AccountingError(" | ".join(problems))
        with self.conn() as c:
            self._write_lock(c)
            now_exp = {r["key"]: r["expected"] for r in self.closing_sheet(day)}
            if self.closing_for(day) or any(now_exp.get(it["key"]) != it["expected"] for it in items):
                raise AccountingError("تغيّرت الأرصدة أثناء الإقفال بسبب عملية جديدة. أعد المحاولة")
            cid = c.execute("INSERT INTO closings(date,status,note) VALUES(?,?,?)", (day, "draft", note.strip())).lastrowid
            total = 0
            for it in items:
                vv = 0
                if it["variance"]:
                    vv = self._post_adjustment(c, day, user, cid, it)
                total += vv if it["unit"] == "qty" else it["variance"]
                c.execute("""INSERT INTO closing_items(closing_id,key,label,unit,expected,actual,variance,value_variance,reason)
                             VALUES(?,?,?,?,?,?,?,?,?)""",
                          (cid, it["key"], it["label"], it["unit"], it["expected"], it["actual"], it["variance"], vv, it["reason"]))
            c.execute("UPDATE closings SET status='closed', total_variance=?, closed_by=?, closed_at=? WHERE id=?",
                      (total, user, now(), cid))
            self._audit(c, user, "close_day", f"{day} | فرق إجمالي {total:+,}")
        try:  # فشل النسخ الاحتياطي ما يفشّل الإقفال، لكن يتسجل
            self.backup("close")
        except Exception as e:
            self.log(user, "backup_failed", str(e)[:200])
        return cid

    def _post_adjustment(self, c, day, user, cid, it):
        kind, _, ident = it["key"].partition(":")
        var = it["variance"]
        if kind == "acct":
            code, party, qty, amt = ident, None, 0, abs(var)
        elif kind == "line":
            code, party, qty, amt = "1150", int(ident), 0, abs(var)
        else:  # card: القيمة بسعر الكلفة
            party, code = int(ident), "1300"
            card = c.execute("SELECT * FROM parties WHERE id=?", (party,)).fetchone()
            bal, onhand = self._bal(c, "1300", party, day)
            q = abs(var)
            if var < 0:
                amt = round(bal * q / onhand) if onhand > 0 else 0
            else:
                amt = round(bal / onhand * q) if onhand > 0 and bal > 0 else q * card["last_cost"]
            qty = var
        lines = []
        if var < 0:
            lines += [dict(code="5900", debit=amt, credit=0, party=None, qty=0),
                      dict(code=code, debit=0, credit=amt, party=party, qty=qty)]
        else:
            lines += [dict(code=code, debit=amt, credit=0, party=party, qty=qty),
                      dict(code="4900", debit=0, credit=amt, party=None, qty=0)]
        if amt == 0 and kind != "card":
            return 0
        b = dict(lines=lines, section=None, party_id=party, amount=amt,
                 desc=f"تسوية جرد {day} — {it['label']}: {'عجز' if var < 0 else 'زيادة'} {abs(var):,} ({it['reason']})")
        self._post(c, day, "inventory_adj", user, b, closing_id=cid, skip_funds=True)
        return -amt if var < 0 else amt

    def reopen_day(self, day, reason, user):
        reason = (reason or "").strip()
        if not reason:
            raise AccountingError("اكتب سبب إعادة الفتح")
        with self.conn() as c:
            self._write_lock(c)
            cl = c.execute("SELECT * FROM closings WHERE date=? AND status='closed' ORDER BY id DESC", (day,)).fetchone()
            if not cl:
                raise AccountingError("اليوم غير مُقفل")
            c.execute("UPDATE closings SET status='reopened', reopened_by=?, reopened_at=?, reopen_reason=? WHERE id=?",
                      (user, now(), reason, cl["id"]))
            c.execute("""UPDATE entries SET status='void', void_reason='إعادة فتح اليوم', voided_by=?, voided_at=?
                         WHERE closing_id=? AND status='posted'""", (user, now(), cl["id"]))
            self._audit(c, user, "reopen_day", f"{day} — {reason}")

    def closings(self, limit=100):
        with self.conn() as c:
            return [dict(r) for r in c.execute("SELECT * FROM closings WHERE status!='draft' ORDER BY date DESC, id DESC LIMIT ?", (limit,))]

    def closing_detail(self, cid):
        with self.conn() as c:
            cl = c.execute("SELECT * FROM closings WHERE id=?", (cid,)).fetchone()
            if not cl:
                raise AccountingError("غير موجود")
            items = [dict(r) for r in c.execute("SELECT * FROM closing_items WHERE closing_id=? ORDER BY id", (cid,))]
        return dict(cl), items

    # ── نسخ احتياطي ──
    def backup(self, label="manual"):
        d = self.data_dir / "backups"
        d.mkdir(parents=True, exist_ok=True)
        stamp = f"wallet_{datetime.now():%Y%m%d_%H%M%S}_{label}"
        if self.is_pg:
            exe = shutil.which("pg_dump")
            if not exe:
                raise AccountingError("pg_dump غير مثبّت على هذا الجهاز. ثبّت أدوات PostgreSQL أو اعتمد نسخ السيرفر")
            u, q = urlparse(self.url), parse_qs(urlparse(self.url).query)
            env = dict(os.environ, PGHOST=u.hostname or "localhost", PGPORT=str(u.port or 5432),
                       PGDATABASE=u.path.lstrip("/"))
            if u.username:
                env["PGUSER"] = unquote(u.username)
            if u.password:
                env["PGPASSWORD"] = unquote(u.password)
            if "sslmode" in q:
                env["PGSSLMODE"] = q["sslmode"][0]
            dest = d / (stamp + ".sql")
            r = subprocess.run([exe, "--no-owner", "-f", str(dest)], env=env, capture_output=True, timeout=600)
            if r.returncode != 0:
                dest.unlink(missing_ok=True)
                raise AccountingError("فشل النسخ الاحتياطي: " + r.stderr.decode(errors="ignore")[:200])
        else:
            dest = d / (stamp + ".db")
            with closing(sqlite3.connect(self.path)) as src, closing(sqlite3.connect(dest)) as dst:
                src.backup(dst)
        for old in sorted(d.glob("wallet_*"))[:-40]:
            old.unlink(missing_ok=True)
        return dest

    # ── لوحة التحكم ──
    def dashboard(self):
        t = today()
        month_start = t[:8] + "01"
        b = self.balances()
        return dict(
            capital=self.capital_summary(),
            cash=b["1010"], wallet=b["1020"], shops=b["1100"], lines=b["1150"], agents=b["1200"], cards=b["1300"],
            today=self.profit_loss(t, t), month=self.profit_loss(month_start, t),
            series=self.daily_profit(14), alerts=self.alerts(), unclosed=self.unclosed_days(10))
