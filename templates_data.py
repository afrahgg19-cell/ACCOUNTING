# -*- coding: utf-8 -*-
"""قوالب الواجهة (RTL) — مجمّعة في ملف واحد ليبقى المشروع نظيفاً."""

CSS = r"""
:root{--bg:#0b1020;--panel:#121a30;--panel2:#18223d;--line:#24304f;--tx:#e8ecf8;--mut:#8fa0c4;--acc:#d4af37;--acc2:#f0d77a;
--ok:#34c38f;--bad:#f46a6a;--warn:#f1b44c;--blue:#4c8dff}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:radial-gradient(1200px 600px at 100% -10%,#1a2750 0,transparent 60%),var(--bg);color:var(--tx);
font-family:"Segoe UI",Tahoma,"Noto Naskh Arabic",system-ui,sans-serif;line-height:1.6;font-size:15px}
a{color:var(--acc2);text-decoration:none}a:hover{text-decoration:underline}
.shell{display:flex;min-height:100vh}
.side{width:236px;background:linear-gradient(180deg,#0e1530,#0a0f22);border-left:1px solid var(--line);padding:18px 12px;position:sticky;top:0;height:100vh;overflow:auto;flex-shrink:0}
.brand{font-size:18px;font-weight:800;color:var(--acc);padding:6px 10px 16px;border-bottom:1px solid var(--line);margin-bottom:10px;letter-spacing:.3px}
.brand small{display:block;color:var(--mut);font-weight:400;font-size:12px}
.nav a{display:flex;gap:10px;align-items:center;padding:9px 12px;border-radius:10px;color:var(--tx);margin:2px 0;font-size:14.5px}
.nav a:hover{background:var(--panel2);text-decoration:none}.nav a.on{background:linear-gradient(90deg,#2a2f1c,#1d2540);color:var(--acc2);border:1px solid #3d3a1e}
.nav i{font-style:normal;width:18px;text-align:center;color:var(--acc)}.nav hr{border:0;border-top:1px solid var(--line);margin:10px 0}
.main{flex:1;min-width:0;padding:22px clamp(14px,3vw,34px) 60px}
h1{font-size:24px;margin:0 0 4px}h2{font-size:17px;margin:0 0 12px;color:var(--acc2)}h3{font-size:15px;margin:0 0 8px}
.sub{color:var(--mut);margin-bottom:18px}
.top{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap;margin-bottom:6px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px;margin-bottom:16px;box-shadow:0 8px 30px #0006}
.grid{display:grid;gap:14px}.g2{grid-template-columns:repeat(2,1fr)}.g3{grid-template-columns:repeat(3,1fr)}.g4{grid-template-columns:repeat(4,1fr)}
.kpi{background:linear-gradient(160deg,var(--panel2),var(--panel));border:1px solid var(--line);border-radius:16px;padding:16px}
.kpi .l{color:var(--mut);font-size:13px}.kpi .v{font-size:24px;font-weight:800;margin-top:4px;font-variant-numeric:tabular-nums}
.kpi .u{font-size:12px;color:var(--mut)}.kpi.gold{border-color:#5b4d1b;background:linear-gradient(160deg,#2a2410,var(--panel))}.kpi.gold .v{color:var(--acc2)}
.pos{color:var(--ok)}.neg{color:var(--bad)}.mut{color:var(--mut)}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:9px 10px;text-align:right;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--mut);font-weight:600;font-size:12.5px;background:#0f1730;position:sticky;top:0}
td.n,th.n{text-align:left;font-variant-numeric:tabular-nums;white-space:nowrap;direction:ltr}
tr.void td{opacity:.45;text-decoration:line-through}tr.tot td{font-weight:800;border-top:2px solid var(--line);background:#0f1730}
.scroll{overflow:auto;max-height:520px;border-radius:10px}.scroll.all{max-height:none}
label{display:block;font-size:12.5px;color:var(--mut);margin:0 0 4px}
input,select,textarea{width:100%;background:#0b1328;border:1px solid var(--line);color:var(--tx);border-radius:10px;padding:10px 12px;font:inherit;outline:none}
input:focus,select:focus{border-color:var(--acc);box-shadow:0 0 0 3px #d4af3722}
.fg{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;align-items:end}
.btn{display:inline-block;background:linear-gradient(180deg,var(--acc2),var(--acc));color:#1b1500;font-weight:800;border:0;border-radius:10px;padding:10px 18px;cursor:pointer;font:inherit;font-weight:800}
.btn:hover{filter:brightness(1.07);text-decoration:none}.btn.sec{background:var(--panel2);color:var(--tx);border:1px solid var(--line);font-weight:600}
.btn.red{background:#3a1820;color:#ff9b9b;border:1px solid #6b2a35}.btn.sm{padding:4px 10px;font-size:12.5px;border-radius:8px}
.flash{padding:11px 14px;border-radius:12px;margin-bottom:12px;border:1px solid}.flash.ok{background:#10281f;border-color:#1f6a4d;color:#a8f0d0}
.flash.err{background:#2c1218;border-color:#7a2a36;color:#ffc2c2}
.pill{display:inline-block;padding:1px 9px;border-radius:99px;font-size:12px;border:1px solid var(--line);color:var(--mut)}
.pill.ok{color:var(--ok);border-color:#1f6a4d}.pill.bad{color:var(--bad);border-color:#7a2a36}.pill.warn{color:var(--warn);border-color:#6b5320}
details.op{background:var(--panel2);border:1px solid var(--line);border-radius:12px;margin-bottom:10px}
details.op>summary{cursor:pointer;padding:12px 14px;font-weight:700;list-style:none}details.op>summary::before{content:"＋ ";color:var(--acc)}
details.op[open]>summary::before{content:"－ "}details.op>form{padding:4px 14px 14px}
.tabs{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}
.bar{height:10px;border-radius:6px;background:#1c2749;overflow:hidden}.bar>b{display:block;height:100%;background:linear-gradient(90deg,var(--acc),var(--acc2))}
.chart{display:flex;align-items:flex-end;gap:6px;height:140px;direction:ltr;padding-top:10px}
.chart div{flex:1;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;height:100%;font-size:10px;color:var(--mut)}
.chart b{width:100%;border-radius:5px 5px 0 0;min-height:2px;background:linear-gradient(180deg,var(--acc2),var(--acc))}.chart b.n{background:linear-gradient(180deg,#ff8f8f,var(--bad))}
.auth{max-width:420px;margin:9vh auto;padding:0 16px}
.menu-btn{display:none}
@media(max-width:900px){.g4{grid-template-columns:repeat(2,1fr)}.g3{grid-template-columns:repeat(2,1fr)}.g2{grid-template-columns:1fr}
.side{position:fixed;right:0;top:0;z-index:20;transform:translateX(105%);transition:.2s;box-shadow:-10px 0 40px #000a}.side.open{transform:none}
.menu-btn{display:inline-block;position:fixed;left:12px;top:12px;z-index:30;background:var(--panel2);border:1px solid var(--line);color:var(--tx);border-radius:10px;padding:8px 12px}
.main{padding-top:58px}}
@media(max-width:520px){.g4,.g3{grid-template-columns:1fr}}
@media print{.side,.menu-btn,.noprint,details.op{display:none!important}body{background:#fff;color:#000}.card{box-shadow:none;border:1px solid #bbb;background:#fff}}
"""

BASE = r"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{% block title %}{{ biz }}{% endblock %}</title>
<style>""" + CSS + r"""</style></head><body>
{% if user %}<button class="menu-btn" onclick="document.querySelector('.side').classList.toggle('open')">☰</button>
<div class="shell"><aside class="side"><div class="brand">{{ biz }}<small>{{ user.full_name or user.username }} · {{ 'مدير' if user.role=='admin' else 'موظف' }}</small></div>
<nav class="nav">
<a href="{{ url_for('dashboard') }}" class="{{ 'on' if request.endpoint=='dashboard' }}"><i>◆</i>لوحة التحكم</a>
{% for k,G in groups.items() %}<a href="{{ url_for('group',gk=k) }}" class="{{ 'on' if request.view_args and request.view_args.get('gk')==k }}"><i>{{ G.icon }}</i>{{ G.title }}</a>{% endfor %}
<hr>
<a href="{{ url_for('closing') }}" class="{{ 'on' if request.endpoint=='closing' }}"><i>✔</i>المطابقة والجرد</a>
<a href="{{ url_for('reports') }}" class="{{ 'on' if request.endpoint=='reports' }}"><i>▦</i>التقارير</a>
{% if user.role=='admin' %}<a href="{{ url_for('audit') }}"><i>☰</i>سجل التدقيق</a><a href="{{ url_for('settings') }}"><i>⚙</i>الإعدادات</a>{% endif %}
<hr><form method="post" action="{{ url_for('logout') }}"><input type="hidden" name="_csrf" value="{{ csrf() }}"><button class="btn sec" style="width:100%">تسجيل الخروج</button></form>
</nav></aside><main class="main">{% endif %}
{% with m=get_flashed_messages(with_categories=true) %}{% for c,t in m %}<div class="flash {{ c }}">{{ t }}</div>{% endfor %}{% endwith %}
{% block body %}{% endblock %}
{% if user %}</main></div>{% endif %}</body></html>"""

SETUP = r"""{% extends "base.html" %}{% block body %}<div class="auth"><div class="card"><h1>إعداد النظام</h1>
<p class="sub">أنشئ حساب المدير. كلمة المرور 6 أحرف على الأقل.</p>
<form method="post"><input type="hidden" name="_csrf" value="{{ csrf() }}">
<p><label>اسم النشاط</label><input name="biz" placeholder="مثال: مكتب المحفظة"></p>
<p><label>الاسم الكامل</label><input name="full_name"></p>
<p><label>اسم المستخدم</label><input name="username" required autocomplete="username"></p>
<p><label>كلمة المرور</label><input type="password" name="password" required autocomplete="new-password"></p>
<button class="btn" style="width:100%">إنشاء وبدء</button></form></div></div>{% endblock %}"""

LOGIN = r"""{% extends "base.html" %}{% block body %}<div class="auth"><div class="card"><h1>{{ biz }}</h1>
<p class="sub">تسجيل الدخول</p><form method="post"><input type="hidden" name="_csrf" value="{{ csrf() }}">
<p><label>اسم المستخدم</label><input name="username" required autofocus autocomplete="username"></p>
<p><label>كلمة المرور</label><input type="password" name="password" required autocomplete="current-password"></p>
<button class="btn" style="width:100%">دخول</button></form></div></div>{% endblock %}"""

MSG = r"""{% extends "base.html" %}{% block body %}<div class="card"><h1>{{ title }}</h1><p>{{ msg }}</p><a class="btn sec" href="{{ url_for('dashboard') }}">الرئيسية</a></div>{% endblock %}"""

DASH = r"""{% extends "base.html" %}{% block body %}
<div class="top"><div><h1>لوحة التحكم</h1><div class="sub">{{ today }}</div></div>
<a class="btn" href="{{ url_for('closing') }}">إقفال اليوم ←</a></div>
{% for t,m in d.alerts %}<div class="flash {{ 'err' if t=='bad' else 'ok' if t=='ok' else '' }}" style="{{ 'background:#2b2410;border-color:#6b5320;color:#f6d98a' if t=='warn' }}">{{ '⚠️' if t=='warn' else '⛔' }} {{ m }}</div>{% endfor %}
<div class="grid g4">
<div class="kpi gold"><div class="l">حقوق الملكية (رأس المال الحالي)</div><div class="v">{{ d.capital.equity|money }}</div><div class="u">دينار عراقي</div></div>
<div class="kpi"><div class="l">رأس المال المدفوع</div><div class="v">{{ (d.capital.initial+d.capital.added)|money }}</div><div class="u">مبدئي {{ d.capital.initial|money }} + إضافات {{ d.capital.added|money }}</div></div>
<div class="kpi"><div class="l">صافي ربح الشهر</div><div class="v {{ 'pos' if d.month.net>=0 else 'neg' }}">{{ d.month.net|money }}</div><div class="u">اليوم: {{ d.today.net|money }}</div></div>
<div class="kpi"><div class="l">مسحوبات المالك (تراكمي)</div><div class="v">{{ d.capital.drawn|money }}</div><div class="u">صافي أرباح تراكمي {{ d.capital.net|money }}</div></div></div>
<div class="grid g4" style="margin-top:14px">
<div class="kpi"><div class="l">الصندوق الرئيسي</div><div class="v">{{ d.cash|money }}</div></div>
<div class="kpi"><div class="l">المحفظة الإلكترونية</div><div class="v">{{ d.wallet|money }}</div></div>
<div class="kpi"><div class="l">أرصدة الخطوط</div><div class="v">{{ d.lines|money }}</div></div>
<div class="kpi"><div class="l">مخزون الكروت (كلفة)</div><div class="v">{{ d.cards|money }}</div></div>
<div class="kpi"><div class="l">ذمم الشوبات</div><div class="v">{{ d.shops|money }}</div></div>
<div class="kpi"><div class="l">ذمم المندوبين</div><div class="v">{{ d.agents|money }}</div></div>
<div class="kpi"><div class="l">إجمالي الموجودات</div><div class="v">{{ d.capital.assets|money }}</div></div>
<div class="kpi"><div class="l">توازن الميزانية</div><div class="v"><span class="pill {{ 'ok' if d.capital.balanced else 'bad' }}">{{ 'متوازنة ✔' if d.capital.balanced else 'فرق '+(d.capital.diff|money) }}</span></div></div></div>
<div class="grid g2" style="margin-top:14px">
<div class="card"><h2>صافي الربح — آخر 14 يوم</h2><div class="chart">
{% for x in d.series %}<div title="{{ x.date }}: {{ x.value|money }}"><b class="{{ 'n' if x.value<0 }}" style="height:{{ (x.value|abs)/mx*100 }}%"></b>{{ x.date[8:] }}</div>{% endfor %}</div></div>
<div class="card"><h2>أرباح الشهر حسب القسم</h2>
{% for s in d.month.sections %}<p style="margin:8px 0 3px">{{ s.name }} <b class="n" style="float:left;direction:ltr">{{ s.value|money }}</b></p>
<div class="bar"><b style="width:{{ ((s.value|abs)/smx*100) if s.value>0 else 0 }}%"></b></div>{% endfor %}
{% for o in d.month.other %}<p style="margin:8px 0 0" class="mut">{{ o.name }} <b style="float:left;direction:ltr">{{ o.value|money }}</b></p>{% endfor %}</div></div>
{% if d.unclosed %}<div class="card"><h2>أيام غير مُقفلة</h2>{% for x in d.unclosed %}<a class="pill warn" href="{{ url_for('closing',date=x) }}">{{ x }}</a> {% endfor %}</div>{% endif %}
{% endblock %}"""

GROUP = r"""{% extends "base.html" %}{% block body %}
{% macro field(f) %}<div><label>{{ f.label }}{% if f.required %} *{% endif %}</label>
{% if f.type=='money' %}<input name="{{ f.name }}" inputmode="numeric" autocomplete="off" {{ 'required' if f.required }} placeholder="0">
{% elif f.type=='text' %}<input name="{{ f.name }}" {{ 'required' if f.required }} autocomplete="off">
{% elif f.type=='month' %}<input type="month" name="{{ f.name }}" value="{{ today[:7] }}" required>
{% else %}<select name="{{ f.name }}" {{ 'required' if f.required }}><option value="">— اختر —</option>{% for v,t in opts[f.type] %}<option value="{{ v }}">{{ t }}</option>{% endfor %}</select>{% endif %}</div>{% endmacro %}
<div class="top"><div><h1>{{ G.icon }} {{ G.title }}</h1></div></div>
<div class="grid g2" style="align-items:start"><div>
<div class="card"><h2>تسجيل عملية</h2>
{% for k,o in ops.items() %}<details class="op" {{ 'open' if ops|length==1 }}><summary>{{ o.label }}</summary>
<form method="post"><input type="hidden" name="_csrf" value="{{ csrf() }}"><input type="hidden" name="kind" value="{{ k }}">
<div class="fg"><div><label>التاريخ</label><input type="date" name="date" value="{{ today }}" max="{{ today }}" required></div>
{% for f in o.fields %}{{ field(f) }}{% endfor %}</div><p><button class="btn">حفظ</button></p></form></details>{% endfor %}
{% if gk=='expenses' %}<details class="op"><summary>تصنيف مصروف جديد</summary><form method="post" action="{{ url_for('expcat_add') }}">
<input type="hidden" name="_csrf" value="{{ csrf() }}"><input type="hidden" name="next" value="{{ request.path }}"><div class="fg"><div><label>الاسم</label><input name="name" required></div></div><p><button class="btn sec">إضافة</button></p></form></details>{% endif %}</div></div>
<div>
{% for pt,rows in plist.items() %}<div class="card"><h2>{{ {'shop':'الشوبات','card':'أنواع الكروت','agent':'المندوبين','line':'حسابات الخطوط','employee':'الموظفين'}[pt] }}</h2>
<form method="post" action="{{ url_for('party_add') }}"><input type="hidden" name="_csrf" value="{{ csrf() }}"><input type="hidden" name="ptype" value="{{ pt }}"><input type="hidden" name="next" value="{{ request.path }}">
<div class="fg"><div><label>الاسم</label><input name="name" required></div>
{% if pt in ('agent','shop','line') %}<div><label>هاتف / رقم</label><input name="phone"></div>{% endif %}
{% if pt=='line' %}<div><label>المندوب (اختياري)</label><select name="agent_id"><option value="">—</option>{% for v,t in opts.agent %}<option value="{{ v }}">{{ t.split(' — ')[0] }}</option>{% endfor %}</select></div>{% endif %}
{% if pt=='employee' %}<div><label>الراتب الشهري</label><input name="salary" inputmode="numeric"></div>{% endif %}
<div><button class="btn sec">+ إضافة</button></div></div></form>
<div class="scroll" style="margin-top:12px"><table><tr><th>الاسم</th>{% if pt=='card' %}<th class="n">الكمية</th>{% endif %}{% if pt=='employee' %}<th class="n">الراتب</th>{% endif %}<th class="n">{{ 'سلفته' if pt=='employee' else ('رصيد' if pt=='line' else 'القيمة / عليه') }}</th><th></th></tr>
{% for p in rows %}<tr class="{{ 'void' if not p.active }}"><td><a href="{{ url_for('statement',party=p.id) }}">{{ p.name }}</a> <span class="mut">{{ p.phone }}</span></td>
{% if pt=='card' %}<td class="n">{{ p.qty|money }}</td>{% endif %}
{% if pt=='employee' %}<td class="n">{{ p.salary|money }}{% if user.role=='admin' %}<form method="post" action="{{ url_for('party_salary',pid=p.id) }}" style="display:flex;gap:4px;margin-top:4px"><input type="hidden" name="_csrf" value="{{ csrf() }}"><input type="hidden" name="next" value="{{ request.path }}"><input name="salary" style="padding:3px 6px;width:90px" placeholder="جديد"><button class="btn sm sec">✓</button></form>{% endif %}</td>{% endif %}
<td class="n">{{ p.balance|money }}</td><td>{% if user.role=='admin' %}<form method="post" action="{{ url_for('party_active',pid=p.id) }}"><input type="hidden" name="_csrf" value="{{ csrf() }}"><input type="hidden" name="next" value="{{ request.path }}"><input type="hidden" name="active" value="{{ 0 if p.active else 1 }}"><button class="btn sm sec">{{ 'تعطيل' if p.active else 'تفعيل' }}</button></form>{% endif %}</td></tr>
{% else %}<tr><td colspan="5" class="mut">لا يوجد</td></tr>{% endfor %}
{% if rows %}<tr class="tot"><td>المجموع</td>{% if pt=='card' %}<td class="n">{{ rows|sum(attribute='qty')|money }}</td>{% endif %}{% if pt=='employee' %}<td></td>{% endif %}<td class="n">{{ rows|sum(attribute='balance')|money }}</td><td></td></tr>{% endif %}</table></div></div>{% endfor %}
</div></div>
<div class="card"><div class="top"><h2>سجل العمليات</h2><form method="get" class="fg noprint" style="min-width:320px"><div><label>من</label><input type="date" name="from" value="{{ start }}"></div><div><label>إلى</label><input type="date" name="to" value="{{ end }}"></div><div><button class="btn sec">عرض</button></div></form></div>
<div class="scroll"><table><tr><th>#</th><th>التاريخ</th><th>العملية</th><th class="n">المبلغ</th><th>بواسطة</th><th></th></tr>
{% for e in ents %}<tr class="{{ 'void' if e.status=='void' }}"><td>{{ e.id }}</td><td>{{ e.date }}</td><td>{{ e.description }}
{% if e.status=='void' %}<br><span class="pill bad">ملغي: {{ e.void_reason }}</span>{% endif %}
<details><summary class="mut" style="cursor:pointer;font-size:12px">القيد المحاسبي</summary>{% for l in lines.get(e.id,[]) %}<div class="mut" style="font-size:12px">{{ l.account }}{% if l.party_name %} ({{ l.party_name }}){% endif %}: {% if l.debit %}مدين {{ l.debit|money }}{% else %}دائن {{ l.credit|money }}{% endif %}</div>{% endfor %}</details></td>
<td class="n">{{ e.amount|money }}</td><td>{{ e.created_by }}</td>
<td>{% if e.status=='posted' and not e.closing_id %}<form method="post" action="{{ url_for('entry_void',eid=e.id) }}" style="display:flex;gap:4px" onsubmit="return this.reason.value.trim()?confirm('إلغاء القيد #{{ e.id }}؟'):(alert('اكتب السبب'),false)"><input type="hidden" name="_csrf" value="{{ csrf() }}"><input type="hidden" name="next" value="{{ request.full_path }}"><input name="reason" placeholder="سبب الإلغاء" style="padding:3px 6px;width:110px"><button class="btn sm red">إلغاء</button></form>{% endif %}</td></tr>
{% else %}<tr><td colspan="6" class="mut">لا توجد عمليات</td></tr>{% endfor %}</table></div></div>{% endblock %}"""

STATEMENT = r"""{% extends "base.html" %}{% block body %}
<div class="top"><div><h1>كشف حساب: {{ st.title }}</h1></div><button class="btn sec noprint" onclick="print()">طباعة</button></div>
<form class="fg noprint card" method="get">{% if pid %}<input type="hidden" name="party" value="{{ pid }}">{% else %}<input type="hidden" name="code" value="{{ code }}">{% endif %}
<div><label>من</label><input type="date" name="from" value="{{ start }}"></div><div><label>إلى</label><input type="date" name="to" value="{{ end }}"></div><div><button class="btn">عرض</button></div></form>
<div class="card"><div class="scroll all"><table><tr><th>#</th><th>التاريخ</th><th>البيان</th><th class="n">مدين</th><th class="n">دائن</th>{% if qty %}<th class="n">الكمية</th>{% endif %}<th class="n">الرصيد</th></tr>
<tr class="tot"><td colspan="{{ 5 if qty else 4 }}">رصيد افتتاحي</td><td class="n" colspan="2">{{ st.opening|money }}</td></tr>
{% for r in st.rows %}<tr><td>{{ r.id }}</td><td>{{ r.date }}</td><td>{{ r.description }}</td><td class="n">{{ r.debit|money if r.debit }}</td><td class="n">{{ r.credit|money if r.credit }}</td>{% if qty %}<td class="n">{{ r.qty|signed if r.qty }}</td>{% endif %}<td class="n">{{ r.running|money }}</td></tr>{% endfor %}
<tr class="tot"><td colspan="{{ 5 if qty else 4 }}">الرصيد الختامي</td><td class="n" colspan="2">{{ st.closing|money }}</td></tr></table></div></div>{% endblock %}"""

REPORTS = r"""{% extends "base.html" %}{% block body %}
<div class="top"><div><h1>التقارير</h1></div><div class="noprint"><a class="btn" href="{{ url_for('export_xlsx',**{'from':start,'to':end}) }}">تصدير Excel</a> <button class="btn sec" onclick="print()">طباعة / PDF</button></div></div>
<form class="fg card noprint" method="get"><div><label>من</label><input type="date" name="from" value="{{ start }}"></div><div><label>إلى</label><input type="date" name="to" value="{{ end }}"></div><div><button class="btn">عرض</button></div></form>
<div class="grid g2" style="align-items:start">
<div class="card"><h2>الأرباح والخسائر ({{ start }} ← {{ end }})</h2><table><tr><th>البند</th><th class="n">الفترة</th><th class="n">الفترة السابقة</th></tr>
{% for s in pl.sections %}<tr><td>{{ s.name }}</td><td class="n">{{ s.value|money }}</td><td class="n mut">{{ prev.sections[loop.index0].value|money }}</td></tr>{% endfor %}
<tr class="tot"><td>إجمالي ربح الأقسام</td><td class="n">{{ pl.gross|money }}</td><td class="n">{{ prev.gross|money }}</td></tr>
{% for o in pl.other %}<tr><td>{{ o.name }}</td><td class="n">{{ o.value|money }}</td><td class="n mut">{{ prev.other[loop.index0].value|money }}</td></tr>{% endfor %}
<tr class="tot"><td>صافي الربح</td><td class="n {{ 'pos' if pl.net>=0 else 'neg' }}">{{ pl.net|money }}</td><td class="n">{{ prev.net|money }}</td></tr></table>
<p class="mut">المقارنة مع الفترة السابقة (الشهر السابق لبداية الفترة).</p></div>
<div class="card"><h2>رأس المال والمطابقة (حتى {{ end }})</h2><table>
<tr><td>رأس المال المبدئي</td><td class="n">{{ cap.initial|money }}</td></tr><tr><td>إضافات رأس المال</td><td class="n">{{ cap.added|money }}</td></tr>
<tr><td>مسحوبات المالك</td><td class="n neg">−{{ cap.drawn|money }}</td></tr><tr><td>صافي الأرباح التراكمي</td><td class="n">{{ cap.net|money }}</td></tr>
<tr class="tot"><td>حقوق الملكية</td><td class="n">{{ cap.equity|money }}</td></tr>
{% for n,v in cap.composition %}<tr><td class="mut">{{ n }}</td><td class="n mut">{{ v|money }}</td></tr>{% endfor %}
<tr class="tot"><td>إجمالي الموجودات</td><td class="n">{{ cap.assets|money }}</td></tr>
<tr><td>الفرق (لازم صفر)</td><td class="n"><span class="pill {{ 'ok' if cap.balanced else 'bad' }}">{{ cap.diff|money }}</span></td></tr>
{% if cap.roi is not none %}<tr><td>العائد على رأس المال المدفوع</td><td class="n">{{ '%.1f'|format(cap.roi) }}%</td></tr>{% endif %}</table>
{% if cap.over_draw %}<p class="neg">⚠️ المسحوبات تجاوزت الأرباح بمقدار {{ cap.over_draw|money }}: السحب يؤكل من رأس المال.</p>{% endif %}</div></div>
<div class="card"><h2>فحوصات سلامة الحسابات</h2><table>{% for l,ok,det in integ %}<tr><td>{{ l }}</td><td><span class="pill {{ 'ok' if ok else 'bad' }}">{{ 'سليم ✔' if ok else 'خلل ✖' }}</span></td><td class="mut">{{ det }}</td></tr>{% endfor %}</table></div>
<div class="card"><h2>ميزان المراجعة</h2><div class="scroll"><table><tr><th>الرمز</th><th>الحساب</th><th class="n">مدين</th><th class="n">دائن</th><th class="n">الرصيد</th><th></th></tr>
{% for r in tb if r.debit or r.credit %}<tr><td>{{ r.code }}</td><td>{{ r.name }}</td><td class="n">{{ r.debit|money }}</td><td class="n">{{ r.credit|money }}</td><td class="n">{{ r.balance|money }}</td><td><a href="{{ url_for('statement',code=r.code) }}">كشف</a></td></tr>{% endfor %}
<tr class="tot"><td colspan="2">المجموع</td><td class="n">{{ tb|sum(attribute='debit')|money }}</td><td class="n">{{ tb|sum(attribute='credit')|money }}</td><td colspan="2"></td></tr></table></div></div>
<div class="grid g2" style="align-items:start">
{% for pt,t in (('shop','الشوبات'),('agent','المندوبين'),('line','الخطوط'),('card','الكروت'),('employee','سلف الموظفين')) %}
<div class="card"><h2>{{ t }}</h2><table><tr><th>الاسم</th>{% if pt=='card' %}<th class="n">الكمية</th>{% endif %}<th class="n">الرصيد</th></tr>
{% for p in parties[pt] if p.balance or p.qty %}<tr><td><a href="{{ url_for('statement',party=p.id) }}">{{ p.name }}</a></td>{% if pt=='card' %}<td class="n">{{ p.qty|money }}</td>{% endif %}<td class="n">{{ p.balance|money }}</td></tr>{% else %}<tr><td class="mut">لا أرصدة</td></tr>{% endfor %}</table></div>{% endfor %}</div>{% endblock %}"""

CLOSING = r"""{% extends "base.html" %}{% block body %}
<div class="top"><div><h1>المطابقة والجرد — {{ day }}</h1><div class="sub">أدخل الرصيد الفعلي، والنظام يقارنه برصيد الدفاتر ويرحّل الفروقات.</div></div>
<form method="get" class="noprint" style="display:flex;gap:8px;align-items:end"><div><label>اليوم</label><input type="date" name="date" value="{{ day }}" max="{{ today }}"></div><button class="btn sec">عرض</button></form></div>
{% if unclosed %}<div class="flash" style="background:#2b2410;border-color:#6b5320;color:#f6d98a">أيام لم تُقفل: {% for x in unclosed %}<a href="{{ url_for('closing',date=x) }}">{{ x }}</a> {% endfor %}</div>{% endif %}
<div class="grid g4"><div class="kpi"><div class="l">ربح اليوم قبل الجرد</div><div class="v">{{ preview.net|money }}</div></div></div><br>
{% if done %}
<div class="card"><h2>اليوم مُقفل <span class="pill {{ 'ok' if done.total_variance==0 else 'warn' }}">{{ 'مطابق بالكامل ✔' if done.total_variance==0 else 'فرق إجمالي '+(done.total_variance|signed) }}</span></h2>
<p class="mut">أقفله {{ done.closed_by }} — {{ done.closed_at }}. لا يمكن تعديل عمليات هذا اليوم.</p>
<table><tr><th>الحساب</th><th class="n">رصيد النظام</th><th class="n">الفعلي</th><th class="n">الفرق</th><th>السبب</th></tr>
{% for i in items %}<tr><td>{{ i.label }}</td><td class="n">{{ i.expected|money }}</td><td class="n">{{ i.actual|money }}</td><td class="n {{ 'neg' if i.variance<0 else 'pos' if i.variance>0 }}">{{ i.variance|signed }}{{ ' كارت' if i.unit=='qty' and i.variance }}</td><td>{{ i.reason }}</td></tr>{% endfor %}</table>
{% if user.role=='admin' %}<form method="post" action="{{ url_for('closing_reopen',date=day) }}" class="fg noprint" style="margin-top:14px"><input type="hidden" name="_csrf" value="{{ csrf() }}"><div><label>سبب إعادة الفتح</label><input name="reason" required></div><div><button class="btn red" onclick="return confirm('إعادة فتح اليوم تلغي قيود التسوية. متأكد؟')">إعادة فتح اليوم</button></div></form>{% endif %}</div>
{% else %}
<form method="post" class="card"><input type="hidden" name="_csrf" value="{{ csrf() }}">
<details class="op noprint" style="margin-bottom:14px"><summary>عدّاد الكاش بالفئات (يملأ حقل الصندوق الرئيسي)</summary><div style="padding:12px"><div class="fg" id="den">
{% for d in (50000,25000,10000,5000,1000,500,250) %}<div><label>{{ d|money }}</label><input type="number" min="0" data-d="{{ d }}" placeholder="العدد"></div>{% endfor %}</div>
<p>المجموع: <b id="dsum">0</b> <button type="button" class="btn sm" onclick="useDen()">استخدمه للصندوق الرئيسي</button></p></div></details>
<table><tr><th>الحساب</th><th class="n">رصيد النظام</th><th>الرصيد الفعلي</th><th class="n">الفرق</th><th>سبب الفرق</th></tr>
{% for r in sheet %}<tr><td>{{ r.label }}{% if not r.required %} <span class="mut">(اختياري)</span>{% endif %}</td><td class="n" data-exp="{{ r.expected }}">{{ r.expected|money }}{{ ' كارت' if r.unit=='qty' }}</td>
<td><input name="a_{{ r.key }}" data-key="{{ r.key }}" inputmode="numeric" value="{{ form.get('a_'+r.key,'') }}" autocomplete="off" {{ 'required' if r.required }} oninput="diff(this)"></td>
<td class="n" id="d_{{ loop.index0 }}">—</td><td><input name="r_{{ r.key }}" value="{{ form.get('r_'+r.key,'') }}" placeholder="مطلوب عند وجود فرق"></td></tr>{% endfor %}</table>
<p><label>ملاحظة عامة</label><input name="note"></p>
<button class="btn" onclick="return confirm('إقفال اليوم سيمنع تعديل عملياته. متأكد؟')">مطابقة وإقفال اليوم</button></form>
<script>
function diff(el){var td=el.closest('tr').querySelector('[data-exp]');var e=+td.dataset.exp;var v=el.value.replace(/[,\s]/g,'');var out=el.closest('tr').children[3];
if(v===''){out.textContent='—';out.className='n';return}var d=(+v)-e;out.textContent=(d>0?'+':'')+d.toLocaleString('en');out.className='n '+(d<0?'neg':d>0?'pos':'')}
document.querySelectorAll('#den input').forEach(i=>i.addEventListener('input',()=>{var s=0;document.querySelectorAll('#den input').forEach(x=>s+=(+x.value||0)*(+x.dataset.d));document.getElementById('dsum').textContent=s.toLocaleString('en')}));
function useDen(){var s=0;document.querySelectorAll('#den input').forEach(x=>s+=(+x.value||0)*(+x.dataset.d));var f=document.querySelector('[data-key="acct:1010"]');f.value=s;diff(f)}
document.querySelectorAll('[data-key]').forEach(diff)
</script>{% endif %}
<div class="card"><h2>سجل الإقفالات</h2><table><tr><th>التاريخ</th><th>الحالة</th><th class="n">الفرق</th><th>بواسطة</th><th></th></tr>
{% for h in hist %}<tr><td>{{ h.date }}</td><td>{{ 'مُقفل' if h.status=='closed' else 'أُعيد فتحه: '+(h.reopen_reason or '') }}</td><td class="n">{{ h.total_variance|signed }}</td><td>{{ h.closed_by }}</td><td><a href="{{ url_for('closing',date=h.date) }}">عرض</a></td></tr>{% else %}<tr><td colspan="5" class="mut">لا يوجد</td></tr>{% endfor %}</table></div>{% endblock %}"""

AUDIT = r"""{% extends "base.html" %}{% block body %}<h1>سجل التدقيق</h1><div class="card"><div class="scroll"><table><tr><th>الوقت</th><th>المستخدم</th><th>الإجراء</th><th>التفاصيل</th></tr>
{% for r in rows %}<tr><td class="n">{{ r.ts }}</td><td>{{ r.user }}</td><td>{{ r.action }}</td><td>{{ r.detail }}</td></tr>{% endfor %}</table></div></div>{% endblock %}"""

SETTINGS = r"""{% extends "base.html" %}{% block body %}<h1>الإعدادات</h1>
<div class="grid g2" style="align-items:start"><div class="card"><h2>عام</h2><form method="post"><input type="hidden" name="_csrf" value="{{ csrf() }}"><input type="hidden" name="action" value="settings"><div class="fg" style="grid-template-columns:1fr">
<div><label>اسم النشاط</label><input name="business_name" value="{{ s.business_name }}"></div>
<div><label>تنبيه عند دين مندوب أكثر من</label><input name="agent_alert" value="{{ s.agent_alert }}"></div>
<div><label>تنبيه عند رصيد خط أقل من</label><input name="line_low" value="{{ s.line_low }}"></div>
<div><label><input type="checkbox" name="block_negative" style="width:auto" {{ 'checked' if s.block_negative=='1' }}> منع السحب أكثر من الرصيد المتوفر (صندوق/محفظة/خط)</label></div></div><p><button class="btn">حفظ</button></p></form></div>
<div class="card"><h2>النسخ الاحتياطي</h2><p class="mut">قاعدة البيانات الحالية: <b>{{ db }}</b>. تُؤخذ نسخة تلقائياً عند كل إقفال يوم (تُحفظ آخر 40).</p>
<form method="post" style="display:inline"><input type="hidden" name="_csrf" value="{{ csrf() }}"><input type="hidden" name="action" value="backup"><button class="btn sec">نسخة الآن</button></form> <a class="btn" href="{{ url_for('backup_download') }}">تحميل نسخة</a></div></div>
<div class="card"><h2>المستخدمون</h2><table><tr><th>المستخدم</th><th>الاسم</th><th>الصلاحية</th><th>الحالة</th><th></th></tr>
{% for u in users %}<tr><td>{{ u.username }}</td><td>{{ u.full_name }}</td><td>{{ 'مدير' if u.role=='admin' else 'موظف' }}</td><td>{{ 'فعّال' if u.active else 'معطّل' }}</td><td style="display:flex;gap:6px;flex-wrap:wrap">
<form method="post"><input type="hidden" name="_csrf" value="{{ csrf() }}"><input type="hidden" name="action" value="active"><input type="hidden" name="uid" value="{{ u.id }}"><input type="hidden" name="active" value="{{ 0 if u.active else 1 }}"><button class="btn sm sec">{{ 'تعطيل' if u.active else 'تفعيل' }}</button></form>
<form method="post" style="display:flex;gap:4px"><input type="hidden" name="_csrf" value="{{ csrf() }}"><input type="hidden" name="action" value="pw"><input type="hidden" name="uid" value="{{ u.id }}"><input type="password" name="password" placeholder="كلمة مرور جديدة" style="padding:3px 6px;width:140px"><button class="btn sm sec">تغيير</button></form></td></tr>{% endfor %}</table>
<h3 style="margin-top:16px">إضافة مستخدم</h3><form method="post"><input type="hidden" name="_csrf" value="{{ csrf() }}"><input type="hidden" name="action" value="user"><div class="fg">
<div><label>اسم المستخدم</label><input name="username" required></div><div><label>الاسم</label><input name="full_name"></div><div><label>كلمة المرور</label><input type="password" name="password" required></div>
<div><label>الصلاحية</label><select name="role"><option value="staff">موظف</option><option value="admin">مدير</option></select></div><div><button class="btn">إضافة</button></div></div></form></div>{% endblock %}"""

TEMPLATES = {"base.html": BASE, "setup.html": SETUP, "login.html": LOGIN, "msg.html": MSG, "dashboard.html": DASH,
             "group.html": GROUP, "statement.html": STATEMENT, "reports.html": REPORTS, "closing.html": CLOSING,
             "audit.html": AUDIT, "settings.html": SETTINGS}
