"""
نقل بياناتك من SQLite (data/wallet.db) إلى PostgreSQL مع الحفاظ على كل القيود والأرقام.

الاستعمال:
    1) جهّز قاعدة PostgreSQL فاضية وضع رابطها في database.txt (أو WALLET_DATABASE_URL)
    2) python migrate_to_postgres.py                  # ينقل data/wallet.db
       python migrate_to_postgres.py مسار/القاعدة.db   # أو ملف آخر
       أضف --force لمسح بيانات PostgreSQL الحالية قبل النقل
بعد النقل يتأكد السكربت من تطابق العدد والأرصدة وتوازن الحسابات. ملف SQLite الأصلي ما يُمس.
"""
import sqlite3
import sys
from pathlib import Path

import engine

TABLES = ["users", "accounts", "parties", "entries", "lines", "closings", "closing_items", "audit", "settings"]


def migrate(sqlite_path, url=None, force=False):
    sqlite_path = Path(sqlite_path)
    if not sqlite_path.exists():
        raise SystemExit(f"ما لقيت الملف: {sqlite_path}")
    url = url or engine.load_db_url()
    if not url:
        raise SystemExit("حدد رابط PostgreSQL في database.txt أو متغير WALLET_DATABASE_URL")
    pg = engine.Ledger(url=url)
    src = sqlite3.connect(f"file:{sqlite_path}?mode=ro", uri=True)
    src.row_factory = sqlite3.Row
    counts = {}
    with pg.conn() as c:
        if c.execute("SELECT COUNT(*) FROM entries").fetchone()[0] and not force:
            raise SystemExit("قاعدة PostgreSQL فيها بيانات. أضف --force لو تريد مسحها قبل النقل")
        c.execute("TRUNCATE " + ", ".join(TABLES) + " RESTART IDENTITY")
        for t in TABLES:
            cols = [r["name"] for r in src.execute(f"PRAGMA table_info({t})")]
            dst = ["usr" if (t == "audit" and k == "user") else k for k in cols]
            sql = f"INSERT INTO {t}({','.join(dst)}) VALUES({','.join('?' * len(cols))})"
            rows = src.execute(f"SELECT * FROM {t}").fetchall()
            for r in rows:
                c.execute(sql, tuple(r))
            counts[t] = len(rows)
        for t in engine.ID_TABLES:  # المفاتيح التلقائية تكمل بعد آخر رقم منقول
            c.execute(f"SELECT setval(pg_get_serial_sequence('{t}','id'), (SELECT COALESCE(MAX(id),0)+1 FROM {t}), false)")
    # تحقق
    with pg.conn() as c:
        for t in TABLES:
            n = c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            if n != counts[t]:
                raise SystemExit(f"عدد صفوف {t} غير متطابق: {counts[t]} مقابل {n}")
    bad = [lab for lab, ok, _ in pg.integrity() if not ok and "مُقفلة" not in lab]
    if bad:
        raise SystemExit("تم النقل لكن فحص السلامة فشل: " + " | ".join(bad))
    return counts


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    cnt = migrate(args[0] if args else engine.DEFAULT_DB, force="--force" in sys.argv)
    print("تم النقل بنجاح:")
    for t, n in cnt.items():
        print(f"  {t:15} {n:>8,}")
    print("الحسابات متوازنة. شغّل البرنامج الآن (python app.py) وسيعمل على PostgreSQL.")
