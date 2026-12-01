نظام المحفظة المحاسبي
=====================
تشغيل سريع (SQLite، بدون أي إعداد):
  1) pip install -r requirements.txt
  2) python app.py
  3) افتح http://127.0.0.1:5000   (أول مرة يطلب إنشاء حساب المدير)

للدخول من موبايل أو جهاز ثاني بنفس الشبكة:
  WALLET_HOST=0.0.0.0 python app.py     (ويندوز:  set WALLET_HOST=0.0.0.0  ثم  python app.py)
  وافتح  http://<ايبي-الجهاز>:5000

─────────────────────────────────────────
العمل على PostgreSQL (لأكثر من موظف أو سيرفر)
─────────────────────────────────────────
1) ثبّت المكتبة:            pip install -r requirements-postgres.txt
2) أنشئ القاعدة (مرة وحدة، من حساب مدير PostgreSQL):
     CREATE USER wallet_user WITH PASSWORD 'كلمة_سر_قوية';
     CREATE DATABASE wallet OWNER wallet_user;
3) انسخ database.txt.example باسم database.txt وعدّل الرابط فيه
   (أو استخدم متغير البيئة WALLET_DATABASE_URL).
4) شغّل:  python app.py     وراح يطبع "قاعدة البيانات: PostgreSQL". الجداول تنشأ تلقائياً.

نقل بياناتك القديمة من SQLite إلى PostgreSQL:
     python migrate_to_postgres.py                # ينقل data/wallet.db
     python migrate_to_postgres.py ملف.db --force # لمسح بيانات PG الحالية قبل النقل
   يتأكد من تطابق العدد وتوازن الحسابات، وملف SQLite الأصلي ما يتغير.

النسخ الاحتياطي: PostgreSQL يحتاج أداة pg_dump على نفس جهاز البرنامج (تجي مع PostgreSQL).
إذا غير متوفرة يظهر السبب بسجل التدقيق، ويفضّل اعتماد نسخ السيرفر الاحتياطي.

أمان: لا تشارك database.txt (فيه كلمة السر). وإذا فتحت البرنامج على الشبكة استخدم VPN أو HTTPS عبر Nginx.

الملفات:
  engine.py              المحرك المحاسبي (قيد مزدوج، رأس المال، جرد، تقارير)
  app.py                 الواجهة والصفحات
  templates_data.py      التصميم
  migrate_to_postgres.py نقل SQLite → PostgreSQL
  data/                  قاعدة SQLite + النسخ الاحتياطية + مفتاح الجلسات

ترتيب العمل المقترح:
  1. رأس المال: "رأس مال مبدئي" وتحدد وين انحط (صندوق أو محفظة).
  2. أضف الشوبات، أنواع الكروت، المندوبين، الخطوط، الموظفين.
  3. سجّل العمليات يومياً من صفحات الأقسام.
  4. نهاية اليوم: المطابقة والجرد، تدخل الرصيد الفعلي، ثم إقفال.
