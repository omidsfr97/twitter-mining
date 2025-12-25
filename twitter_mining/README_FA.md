# Twitter Mining — ابزار ماژولار استخراج و تحلیل توییتر (خلاصه)

ابزار پایتون ماژولار برای جمع‌آوری، پیش‌پردازش، تحلیل و مصورسازی داده‌های توییتر. پشتیبانی کامل از زبان‌های انگلیسی و فارسی (فارسی/دری). از `main.py` به‌عنوان رابط خط فرمان استفاده کنید.

نمادها
-------
- Build: N/A  
- Python: >=3.10  
- License: MIT

ویژگی‌های کلیدی
----------------
- پشتیبانی دو زبانه: انگلیسی و فارسی (tokenization، stopwords، تحلیل، مصورسازی)
- تبدیل CSV → JSONL با تشخیص خودکار ستون متن و دیالکت
- توکنیزه کردن، فراوانی واژه، بی‌گرام‌ها، خروجی گراف هم‌رخداد
- تحلیل احساس بر پایه PMI و پشتیبانی از واژه‌های نمونهٔ مثبت/منفی
- خروجی‌های تصویری: نمودارها، wordcloud و گراف شبکه
- خروجی‌های جغرافیایی: GeoJSON و آمادهٔ نمایش در Leaflet

نصب
-----
1. ساخت و فعال‌سازی محیط مجازی:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. (اختیاری) دانلود stopwords برای NLTK:

```bash
python -c "import nltk; nltk.download('stopwords')"
```

شروع سریع
----------
تبدیل CSV به JSONL (تشخیص خودکار ستون متن):

```bash
python main.py csv2jsonl --input tweets.csv --output tweets.jsonl --text-column tweet_text
```

پیش‌پردازش (توکنیزه):

```bash
python main.py preprocess --input tweets.jsonl --output tokens.jsonl --lang fa
```

تحلیل واژه‌ها:

```bash
python main.py analyze --input tokens.jsonl --top 30 --out outputs/
```

مصورسازی (wordcloud):

```bash
python main.py visualize --input tokens.jsonl --wordcloud --out outputs/
```

تحلیل احساس:

```bash
python main.py sentiment --input tokens.jsonl --lang fa --out outputs/
```

ساختار مخزن
-----------
- `main.py` — درگاه CLI
- `modules/` — ماژول‌های اصلی
- `lexicons/` — فهرست‌های توقف و واژه‌های مرجع
- `data/` — داده‌های نمونه
- `tests/` — تست‌ها
- `README_FULL.md` / `README_FULL_FA.md` — مستندات کامل

مشارکت
-------
پیشنهادها و رفع اشکال خوش‌آمد است. لطفاً issue باز کنید یا pull request ارسال کنید. قوانین ساده: کامیت‌های کوچک، تست برای ویژگی‌های جدید، توضیح واضح در PR.


مجوز
-----
MIT LICENSE
