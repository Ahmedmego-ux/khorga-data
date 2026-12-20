# خروجة — مصدر البيانات (Khorga Data)

أماكن حقيقية وخروجات جاهزة لتطبيق «خطة خروجة»: القاهرة، الجيزة، الإسكندرية. التطبيق بيقرأ من هنا مباشرة، فأي إضافة بتظهر للناس من غير تحديث من المتجر.

- الأماكن: 3,837
- الخروجات: 115
- المناطق: 18 منطقة في 3 محافظات
- المصدر: Overture Maps Places، إصدار `2026-12-16.0`، ترخيص CDLA-Permissive-2.0 / Apache-2.0
- التكلفة: صفر. مفيش API مدفوع، مفيش سيرفر، مفيش كارت بنكي.

## الملفات

```
data/manifest.json            الأرقام + الإصدار + sha256 لكل ملف
data/places/cairo.json        921 مكان  (الزمالك، وسط البلد، مصر الجديدة، المعادي)
data/places/giza.json         1,362 مكان (6 أكتوبر، الشيخ زايد، الهرم، فيصل، الدقي، المهندسين)
data/places/alexandria.json   1,554 مكان (المنشية، سيدي جابر، سموحة، ستانلي، كليوباترا، المندرة، المنتزه، العجمي)
data/outings.json             115 خروجة
schema/*.schema.json          JSON Schema لكل نوع ملف
tools/build_seed.py           إعادة بناء الأماكن من Overture (بيسيب الخروجات)
tools/approve.py              CSV من الشيت → خروجات منشورة
tools/validate.py             فحص التكامل والمراجع
.github/workflows/validate.yml فحص تلقائي على أي تعديل
```

الملفات مقسومة محافظة محافظة عشان حجم أي ملف يفضل حوالي 1 ميجا، والتطبيق ينزّل اللي محتاجه بس.

## إزاي التطبيق بيقرأ

1. `data/manifest.json` (الإصدار + الملفات + الـsha).
2. لو الإصدار أحدث: ينزّل ملفات المحافظات اللي بيعرضها + `data/outings.json`.
3. يتحقق من الـsha، يكتب في SQLite، ويشتغل من الكاش لو النت قطع.
4. أول تشغيل أوفلاين: نسخة مبنية في التطبيق (`assets/catalog_seed.json`).

بعد الرفع على GitHub، الرابط المجاني عبر jsDelivr:

```
https://cdn.jsdelivr.net/gh/AhmedMego-ux/khorga-data@main/data/manifest.json
https://cdn.jsdelivr.net/gh/AhmedMego-ux/khorga-data@main/data/places/cairo.json
```

## الحقول المهمة

**Place:** `id`, `name`, `name_ar`, `category`, `district`, `city`, `address`, `lat`, `lng`, `price_band` (1..4), `avg_cost_egp {min,max}`, `duration_min`, `indoor`, `best_time[]`, `tags[]`, `hours`, `hours_verified`, `booking {required,phone,url}`, `links {website,instagram}`, `photos[]`, `geo_source {provider,release,confidence}`, `price_source`, `needs_curation`, `status`.

**Outing:** `id`, `title` (مصري), `district`, `budget_band` (1..4), `total_cost_egp`, `duration_min`, `group {min,max}`, `best_time[]`, `steps[{order,place_id,activity,duration_min,cost_egp}]`, `tags[]`, `created_by`, `approved_at`, `status`.

**التصنيفات:** restaurant, cafe, nightlife, park, culture, cinema, mall, fun, fitness, outdoor.

## إزاي نضيف داتا

- **خروجة من مستخدم**: Google Form → Sheet. بعد المراجعة صدّر CSV فيه `status,title,district,group_min,group_max,best_time,tags,steps`، وشغّل:

```bash
python3 tools/approve.py --csv approved.csv
```

السكربت بيتحقق من المنطقة والأماكن، بيضيف الخروجة، بيحدّث `count`، وبيعيد حساب الـsha والإصدار في المانيفست.
- **مكان جديد**: تعديل ملف المحافظة مباشرة، ثم `python3 tools/validate.py data`.
- **تحديث من Overture**: `python3 tools/build_seed.py` (بيقرأ من S3 مباشرة، وبيعيد بناء الأماكن ويسيب الخروجات).

## قواعد الجودة

- حد الثقة من Overture: 0.65–0.7 للمناطق الكثيفة، 0.6 للمناطق الرقيقة (6 أكتوبر، المعادي، الإسكندرية)، والرقم مسجّل في `geo_source.confidence` لكل مكان. 1,210 مكان تحت 0.8 وده متوقع.
- المقفول مستبعد (`permanently_closed` / `temporarily_closed`).
- تكرار: نفس الاسم في نفس المنطقة في أقل من 150 متر بيتشال، وأي مكانين من نفس النوع في أقل من 40 متر بيتحسبوا واحد.
- شركات ومصانع ومكتبات أدوات مكتبية وسوبر ماركت وأسماء منتجعات خارج النطاق (مراسي، الساحل، الجونة، شرم، الغردقة) مستبعدة.
- الأسعار والمواعيد تقديرية (`price_source: category_default`, `hours: null`)، و`needs_curation: true` لحد المراجعة البشرية.
- مفيش صور في v1.

## الترخيص

- الأماكن: Overture Maps Foundation، CDLA-Permissive-2.0 وApache-2.0. لازم يظهر في التطبيق: `Places data © Overture Maps Foundation`.
- ممنوع نسخ أسماء أو عناوين أو تقييمات من Google Maps (شروطهم 3.2.3 بتمنع ده).
- أي صورة مستخدم تتنشر تحتاج موافقة صريحة + كريدت.

## الرفع

```bash
git init && git add . && git commit -m "data: 3837 places, 115 outings"
git remote add origin git@github.com:AhmedMego-ux/khorga-data.git
git push -u origin main
```
