"""
app.py — واجهة نظام المحفظة المحاسبي (Flask)
التشغيل:  python app.py   ثم افتح  http://127.0.0.1:5000
"""
import io
import os
import secrets
from datetime import date, timedelta
from functools import wraps
from pathlib import Path

from flask import (Flask, abort, flash, g, redirect, render_template, request, send_file, session, url_for)
from jinja2 import DictLoader

import engine as E
from engine import AccountingError, Ledger, OPS, PTYPE_LABEL, SECTION_LABEL

BASE = Path(__file__).resolve().parent
L = Ledger()

app = Flask(__name__)
_kf = BASE / "data" / ".secret_key"
if not _kf.exists():
    _kf.write_text(secrets.token_hex(32))
    try:
        _kf.chmod(0o600)
    except OSError:
        pass
app.secret_key = _kf.read_text().strip()
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")

GROUPS = {
    "capital": dict(title="رأس المال", icon="◈", parties=[]),
    "shops": dict(title="الشوبات", icon="▣", parties=["shop"]),
    "cards": dict(title="الكارت", icon="▤", parties=["card"]),
    "agents": dict(title="المندوبين وحسابات الخط", icon="◉", parties=["agent", "line"]),
    "expenses": dict(title="المصروفات", icon="▼", parties=[]),
    "payroll": dict(title="الرواتب والسلف", icon="◍", parties=["employee"]),
    "income": dict(title="الأرباح العشوائية", icon="▲", parties=[]),
    "transfers": dict(title="التحويلات الداخلية", icon="⇄", parties=[]),
}
KIND_LABEL = {k: v["label"] for k, v in OPS.items()}
KIND_LABEL["inventory_adj"] = "تسوية جرد"


# ───────────────────────── أدوات ─────────────────────────
def money(v):
    try:
        return f"{int(v):,}"
    except (TypeError, ValueError):
        return "0"


app.jinja_env.filters["money"] = money
app.jinja_env.filters["signed"] = lambda v: f"{int(v):+,}" if v else "0"


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


@app.before_request
def _before():
    if request.method == "POST":
        if not secrets.compare_digest(request.form.get("_csrf", ""), session.get("csrf", "x")):
            abort(400, "جلسة غير صالحة، حدّث الصفحة")
    g.user = L.get_user(session["uid"]) if "uid" in session else None


def login_required(admin=False):
    def deco(f):
        @wraps(f)
        def w(*a, **k):
            if L.users_count() == 0:
                return redirect(url_for("setup"))
            if not g.user:
                return redirect(url_for("login", next=request.path))
            if admin and g.user["role"] != "admin":
                abort(403)
            return f(*a, **k)
        return w
    return deco


def safe(fn, *a, ok=None, **k):
    try:
        r = fn(*a, **k)
        if ok:
            flash(ok, "ok")
        return r
    except AccountingError as e:
        flash(str(e), "err")
    except Exception as e:  # لا نكشف تفاصيل داخلية
        app.logger.exception(e)
        flash("حدث خطأ غير متوقع، العملية لم تُسجَّل", "err")
    return None


def back(default="dashboard"):
    n = request.form.get("next") or request.referrer or ""
    return redirect(n if n.startswith("/") and not n.startswith("//") else url_for(default))


def day_arg(name="date"):
    v = request.values.get(name) or ""
    try:
        return date.fromisoformat(v).isoformat()
    except ValueError:
        return ""


@app.context_processor
def _ctx():
    return dict(csrf=csrf_token, user=g.get("user"), groups=GROUPS, today=E.today(), kind_label=KIND_LABEL,
                biz=L.setting("business_name"), ptype=PTYPE_LABEL)


def form_options():
    liquid = L.accounts("liquid")
    lines = L.parties("line")
    src = [(a["code"], a["name"]) for a in liquid] + [(f"line:{l['id']}", f"خط {l['name']} {l['phone']} ({money(l['balance'])})") for l in lines]
    return dict(
        liquid=[(a["code"], a["name"]) for a in liquid], source_liquid=[(a["code"], a["name"]) for a in liquid],
        source=src, dest=src,
        shop=[(p["id"], f"{p['name']} — عليه {money(p['balance'])}") for p in L.parties("shop")],
        card=[(p["id"], f"{p['name']} — متوفر {money(p['qty'])}") for p in L.parties("card")],
        agent=[(p["id"], f"{p['name']} — عليه {money(p['balance'])}") for p in L.parties("agent")],
        line=[(p["id"], f"{p['name']} {p['phone']} — {money(p['balance'])}") for p in lines],
        employee=[(p["id"], f"{p['name']} — راتبه {money(p['salary'])}") for p in L.parties("employee")],
        expcat=[(a["code"], a["name"]) for a in L.accounts("expcat")])


# ───────────────────────── الدخول ─────────────────────────
@app.route("/setup", methods=["GET", "POST"])
def setup():
    if L.users_count():
        return redirect(url_for("login"))
    if request.method == "POST":
        safe(L.create_user, request.form["username"], request.form["password"], "admin",
             request.form.get("full_name", ""), ok="تم إنشاء المدير. سجّل الدخول")
        if L.users_count():
            L.set_setting("business_name", request.form.get("biz") or E.DEFAULT_SETTINGS["business_name"])
            return redirect(url_for("login"))
    return render_template("setup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if L.users_count() == 0:
        return redirect(url_for("setup"))
    if request.method == "POST":
        u = L.verify_user(request.form.get("username", ""), request.form.get("password", ""))
        if u:
            session.clear()
            session["uid"] = u["id"]
            L.log(u["username"], "login")
            n = request.args.get("next", "")
            return redirect(n if n.startswith("/") and not n.startswith("//") else url_for("dashboard"))
        L.log(request.form.get("username", "?")[:40], "login_failed")
        flash("اسم المستخدم أو كلمة المرور غلط", "err")
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


# ───────────────────────── لوحة التحكم ─────────────────────────
@app.route("/")
@login_required()
def dashboard():
    d = L.dashboard()
    mx = max([abs(x["value"]) for x in d["series"]] + [1])
    smx = max([abs(s["value"]) for s in d["month"]["sections"]] + [1])
    return render_template("dashboard.html", d=d, mx=mx, smx=smx)


# ───────────────────────── صفحات الأقسام (مولّدة من OPS) ─────────────────────────
@app.route("/g/<gk>", methods=["GET", "POST"])
@login_required()
def group(gk):
    if gk not in GROUPS:
        abort(404)
    ops = {k: v for k, v in OPS.items() if v["group"] == gk}
    if request.method == "POST":
        kind = request.form.get("kind")
        if kind not in ops:
            abort(400)
        p = {f["name"]: request.form.get(f["name"], "") for f in ops[kind]["fields"]}
        safe(L.record, kind, g.user["username"], day=request.form.get("date"), ok="تم تسجيل العملية", **p)
        return redirect(url_for("group", gk=gk))
    start = day_arg("from") or (date.today() - timedelta(days=30)).isoformat()
    end = day_arg("to") or ""
    ents = L.entries(kinds=list(ops), start=start, end=end or None, limit=200)
    lines = L.entry_lines([e["id"] for e in ents])
    plist = {pt: L.parties(pt, include_inactive=True) for pt in GROUPS[gk]["parties"]}
    return render_template("group.html", gk=gk, G=GROUPS[gk], ops=ops, opts=form_options(), ents=ents, lines=lines,
                           plist=plist, start=start, end=end, cats=L.accounts("expcat") if gk == "expenses" else [])


@app.post("/party/add")
@login_required()
def party_add():
    f = request.form
    safe(L.add_party, f.get("ptype"), f.get("name"), g.user["username"], phone=f.get("phone", ""),
         note=f.get("note", ""), agent_id=f.get("agent_id") or None, salary=f.get("salary") or 0, ok="تمت الإضافة")
    return back()


@app.post("/party/<int:pid>/active")
@login_required(admin=True)
def party_active(pid):
    safe(L.set_party_active, pid, request.form.get("active") == "1", g.user["username"], ok="تم")
    return back()


@app.post("/party/<int:pid>/salary")
@login_required(admin=True)
def party_salary(pid):
    safe(L.update_salary, pid, request.form.get("salary"), g.user["username"], ok="تم تعديل الراتب")
    return back()


@app.post("/expcat/add")
@login_required()
def expcat_add():
    safe(L.add_expense_category, request.form.get("name"), g.user["username"], ok="تمت إضافة التصنيف")
    return back("dashboard")


@app.post("/entry/<int:eid>/void")
@login_required()
def entry_void(eid):
    safe(L.void_entry, eid, request.form.get("reason"), g.user["username"], ok="تم إلغاء القيد")
    return back()


# ───────────────────────── كشوف الحساب والتقارير ─────────────────────────
@app.route("/statement")
@login_required()
def statement():
    pid = request.args.get("party", type=int)
    code = request.args.get("code")
    start, end = day_arg("from"), day_arg("to")
    st = safe(L.statement, party_id=pid, code=code if not pid else None, start=start or None, end=end or None)
    if st is None:
        return redirect(url_for("dashboard"))
    return render_template("statement.html", st=st, start=start, end=end, pid=pid, code=code,
                           qty=any(r["qty"] for r in st["rows"]))


@app.route("/reports")
@login_required()
def reports():
    t = date.today()
    start = day_arg("from") or t.replace(day=1).isoformat()
    end = day_arg("to") or t.isoformat()
    prev_end = (date.fromisoformat(start) - timedelta(days=1))
    prev_start = prev_end.replace(day=1)
    return render_template("reports.html", start=start, end=end, pl=L.profit_loss(start, end),
                           prev=L.profit_loss(prev_start.isoformat(), prev_end.isoformat()),
                           tb=L.trial_balance(end), cap=L.capital_summary(end), integ=L.integrity(),
                           parties={pt: L.parties(pt, upto=end) for pt in ("shop", "agent", "line", "card", "employee")})


@app.route("/capital")
@login_required()
def capital():
    return redirect(url_for("group", gk="capital"))


@app.route("/export/report.xlsx")
@login_required()
def export_xlsx():
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    t = date.today()
    start = day_arg("from") or t.replace(day=1).isoformat()
    end = day_arg("to") or t.isoformat()
    pl, tb, cap = L.profit_loss(start, end), L.trial_balance(end), L.capital_summary(end)
    wb = Workbook()
    hdr = PatternFill("solid", fgColor="1F3A5F")

    def sheet(ws, title, rows, head):
        ws.sheet_view.rightToLeft = True
        ws.append([title]); ws["A1"].font = Font(bold=True, size=14)
        ws.append([])
        ws.append(head)
        for c in ws[3]:
            c.font = Font(bold=True, color="FFFFFF"); c.fill = hdr; c.alignment = Alignment(horizontal="center")
        for r in rows:
            ws.append(r)
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = max(14, min(48, max(len(str(c.value or "")) for c in col) + 3))
        for row in ws.iter_rows(min_row=4):
            for c in row:
                if isinstance(c.value, int):
                    c.number_format = "#,##0"

    ws = wb.active; ws.title = "رأس المال"
    sheet(ws, f"ملخص رأس المال حتى {end}", [
        ["رأس المال المبدئي", cap["initial"]], ["إضافات رأس المال", cap["added"]], ["مسحوبات المالك", -cap["drawn"]],
        ["صافي الأرباح التراكمي", cap["net"]], ["حقوق الملكية الحالية", cap["equity"]], ["", ""],
        *[[n, v] for n, v in cap["composition"]], ["إجمالي الموجودات", cap["assets"]],
        ["الفرق (لازم صفر)", cap["diff"]]], ["البند", "المبلغ (د.ع)"])
    sheet(wb.create_sheet("الأرباح والخسائر"), f"الأرباح والخسائر من {start} إلى {end}", [
        *[[s["name"], s["value"]] for s in pl["sections"]], ["إجمالي ربح الأقسام", pl["gross"]],
        *[[o["name"], o["value"]] for o in pl["other"]], ["صافي الربح", pl["net"]]], ["البند", "المبلغ (د.ع)"])
    sheet(wb.create_sheet("ميزان المراجعة"), f"ميزان المراجعة حتى {end}",
          [[r["code"], r["name"], r["debit"], r["credit"], r["balance"]] for r in tb],
          ["الرمز", "الحساب", "مدين", "دائن", "الرصيد"])
    ents = L.entries(start=start, end=end, limit=5000)
    sheet(wb.create_sheet("القيود"), "سجل القيود",
          [[e["id"], e["date"], KIND_LABEL.get(e["kind"], e["kind"]), e["description"], e["amount"],
            "ملغي" if e["status"] == "void" else "", e["created_by"]] for e in ents],
          ["#", "التاريخ", "النوع", "الوصف", "المبلغ", "الحالة", "المستخدم"])
    buf = io.BytesIO(); wb.save(buf); buf.seek(0)
    return send_file(buf, as_attachment=True, download_name=f"report_{start}_{end}.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


# ───────────────────────── المطابقة والجرد ─────────────────────────
@app.route("/closing", methods=["GET", "POST"])
@login_required()
def closing():
    day = day_arg() or E.today()
    if request.method == "POST":
        act = {k[2:]: v for k, v in request.form.items() if k.startswith("a_")}
        rsn = {k[2:]: v for k, v in request.form.items() if k.startswith("r_")}
        if safe(L.close_day, day, act, rsn, g.user["username"], note=request.form.get("note", ""),
                ok="تم الإقفال والمطابقة") is not None:
            return redirect(url_for("closing", date=day))
        return render_template("closing.html", day=day, sheet=L.closing_sheet(day), done=None, items=[],
                               form=request.form, hist=L.closings(30), preview=L.profit_loss(day, day))
    done = L.closing_for(day)
    items = L.closing_detail(done["id"])[1] if done else []
    return render_template("closing.html", day=day, sheet=L.closing_sheet(day), done=done, items=items, form={},
                           hist=L.closings(30), preview=L.profit_loss(day, day),
                           unclosed=[d for d in L.unclosed_days() if d != day])


@app.post("/closing/reopen")
@login_required(admin=True)
def closing_reopen():
    day = day_arg()
    safe(L.reopen_day, day, request.form.get("reason"), g.user["username"], ok="تمت إعادة فتح اليوم")
    return redirect(url_for("closing", date=day))


# ───────────────────────── الإدارة ─────────────────────────
@app.route("/audit")
@login_required(admin=True)
def audit():
    return render_template("audit.html", rows=L.audit_log(500))


@app.route("/settings", methods=["GET", "POST"])
@login_required(admin=True)
def settings():
    if request.method == "POST":
        a = request.form.get("action")
        u = g.user["username"]
        if a == "settings":
            for k in ("business_name", "agent_alert", "line_low"):
                v = request.form.get(k, "").strip()
                if k != "business_name":
                    try:
                        v = str(E.to_int(v))
                    except AccountingError as e:
                        flash(str(e), "err"); continue
                if v:
                    L.set_setting(k, v, u)
            L.set_setting("block_negative", "1" if request.form.get("block_negative") else "0", u)
            flash("تم حفظ الإعدادات", "ok")
        elif a == "user":
            safe(L.create_user, request.form.get("username"), request.form.get("password"),
                 request.form.get("role", "staff"), request.form.get("full_name", ""), u, ok="تمت إضافة المستخدم")
        elif a == "active":
            safe(L.set_user_active, int(request.form["uid"]), request.form.get("active") == "1", u, ok="تم")
        elif a == "pw":
            safe(L.change_password, int(request.form["uid"]), request.form.get("password"), u, ok="تم تغيير كلمة المرور")
        elif a == "backup":
            flash(f"تم إنشاء نسخة احتياطية: {L.backup('manual').name}", "ok")
        return redirect(url_for("settings"))
    return render_template("settings.html", users=L.users(), db=L.db_label(),
                           s={k: L.setting(k) for k in E.DEFAULT_SETTINGS})


@app.route("/backup/download")
@login_required(admin=True)
def backup_download():
    p = L.backup("download")
    L.log(g.user["username"], "backup_download", p.name)
    return send_file(p, as_attachment=True, download_name=p.name)


@app.errorhandler(403)
def _403(e):
    return render_template("msg.html", title="غير مسموح", msg="هذه الصفحة للمدير فقط"), 403


@app.errorhandler(404)
def _404(e):
    return render_template("msg.html", title="غير موجود", msg="الصفحة غير موجودة"), 404


@app.errorhandler(400)
def _400(e):
    return render_template("msg.html", title="طلب غير صالح", msg=getattr(e, "description", "")), 400


from templates_data import TEMPLATES  # noqa: E402

app.jinja_loader = DictLoader(TEMPLATES)

if __name__ == "__main__":
    host = os.environ.get("WALLET_HOST", "127.0.0.1")
    print(f"\n  نظام المحفظة المحاسبي يشتغل على  http://{host}:5000   (قاعدة البيانات: {L.db_label()})\n")
    app.run(host=host, port=int(os.environ.get("WALLET_PORT", 5000)), debug=False)
