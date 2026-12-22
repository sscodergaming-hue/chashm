# چشم (Chashm) 2.0 — حساب کاربری، اشتراک و نسخه‌های اندروید و ویندوز

نسخهٔ ۲.۰ چشم حالا یک سرویس کامل است: حساب کاربری، طرح‌های اشتراک، پرداخت کارت‌به‌کارت با تایید مدیر، پنل مدیریت و پنل وب مدرن — به‌همراه برنامهٔ دسکتاپ برای لینوکس و ویندوز و برنامهٔ اندروید.

## فایل‌های این انتشار

| فایل | برای | راهنما |
|---|---|---|
| `Chashm-Linux.tar.gz` | لینوکس (Hyprland/Omarchy) + سورس کامل سرور | `./install.sh` را اجرا کنید؛ راه‌اندازی سرور در `docs/DEPLOYMENT.fa.md` |
| `Chashm-Windows-x64.zip` | ویندوز ۱۰/۱۱ (۶۴ بیتی) | فایل را باز کنید و `Chashm.exe` را اجرا کنید — بدون نیاز به پایتون |
| `Chashm-Android.apk` | اندروید ۷.۰ به بالا | نصب کنید و در نخستین اجرا آدرس سرور چشم را وارد کنید |

> **مهم:** برای استفاده از حساب کاربری، اشتراک و پرداخت‌ها باید سرور چشم را روی سرور خودتان (یا یک VPS با HTTPS) راه‌اندازی کنید. برنامه‌ها هیچ کلید هوش مصنوعی یا اطلاعات پرداختی در خود ندارند. راهنمای گام‌به‌گام: [`docs/DEPLOYMENT.fa.md`](https://github.com/sscodergaming-hue/chashm/blob/main/docs/DEPLOYMENT.fa.md) و [`docs/DEPLOYMENT.md`](https://github.com/sscodergaming-hue/chashm/blob/main/docs/DEPLOYMENT.md).
>
> حالت **BYOK** (کلید API خودتان) مثل گذشته و بدون سرور کار می‌کند.

## تازه‌ها در ۲.۰

- **حساب کاربری و ورود:** ثبت‌نام، ورود امن با scrypt، نشست وب با کوکی HttpOnly + CSRF، توکن Bearer برای دسکتاپ/موبایل، محدودیت نرخ تلاش ورود، مدیریت نشست‌ها و تغییر گذرواژه.
- **طرح‌ها:** رایگان (۲ جست‌وجو در هفته)، پلاس ماهانه (۳۰۰ جست‌وجو) و پرو ماهانه (۲۰۰۰ جست‌وجو با مدل حرفه‌ای)؛ قیمت‌ها، سهمیه‌ها و امکانات را مدیر تنظیم می‌کند.
- **پرداخت کارت‌به‌کارت:** مدیر شماره کارت، صاحب کارت، بانک و متن راهنما را وارد می‌کند؛ کاربر مبلغ را واریز می‌کند و تصویر رسید، تاریخ واریز و شمارهٔ پیگیری را می‌فرستد؛ مدیر در پنل مدیریت رسید را می‌بیند و تایید یا رد می‌کند. تایید طرح را فعال یا تمدید می‌کند؛ رد نیازمند یادداشت است و کاربر می‌تواند رسید تازه بفرستد.
- **پنل مدیریت:** نمای کلی، صف پرداخت‌ها با نمایشگر رسید، مدیریت کاربران (طرح، سهمیه، فعال/غیرفعال، نقش)، ویرایش طرح‌ها و قیمت‌ها، تنظیمات کارت و هوش مصنوعی، گزارش رویدادها.
- **پنل کاربر و PWA:** لنز هوشمند در مرورگر، نمایش سهمیه، ارتقای طرح، ارسال رسید با کشیدن و رها کردن یا انتخاب فایل، تاریخچهٔ پرداخت‌ها، حساب کاربری؛ قابل نصب روی صفحهٔ اصلی گوشی و دسکتاپ با پوستهٔ آفلاین.
- **لنز دسکتاپ:** حالت جدید **«حساب چشم (اشتراک)»** در تنظیمات، نمایش طرح/سهمیه/مدل در سرصفحه، خطای واضح برای پایان سهمیه یا انقضای نشست؛ اجرای بومی روی ویندوز (اسکرین‌شات با Qt، کلیپ‌بورد سیستم) در کنار لینوکس.
- **اندروید:** پوستهٔ WebView سبک و بدون وابستگی اضافه با انتخابگر فایل برای رسید، مدیریت سرور، پشتیبانی RTL و تم تیره.
- **سرور:** Flask + SQLite + Pillow، پراکسی استریم هوش مصنوعی با کنترل سهمیه و بازگشت خودکار سهمیه در خطای بالادست، Docker/Compose و نمونه‌تنظیمات Caddy/Nginx.

## نکات نصب

- **ویندوز:** فایل zip را باز کنید و `Chashm.exe` را اجرا کنید. در نخستین اجرا در تنظیمات، روش اتصال و آدرس سرور را وارد کنید. SmartScreen ممکن است برای فایل امضانشده هشدار دهد؛ **More info → Run anyway** را بزنید یا خودتان از سورس بسازید.
- **اندروید:** نصب از منابع ناشناس را در صورت پرسش اجازه دهید. APK با کلید دیباگ امضا شده و برای نصب مستقیم مناسب است (برای Google Play کلید خودتان را جایگزین کنید). آدرس سرور را در نخستین اجرا وارد کنید. برای تغییر سرور، در صفحهٔ اول دکمهٔ Back را بزنید و **Change server** را انتخاب کنید.
- **لینوکس:** مثل قبل `./install.sh`؛ برای میزبانی سرور `cp .env.example .env` و `docker compose up -d --build` و سپس Caddy/Nginx برای HTTPS.
- **مدیر:** پس از بالا آمدن سرور، در `/admin` وارد شوید و اطلاعات کارت، کلید سرویس هوش مصنوعی و طرح‌ها را تنظیم کنید.

## English summary

Chashm 2.0 adds accounts, Free/Plus/Pro plans with quotas, admin-approved card-to-card payments with receipt upload, a bilingual fa/en web panel + PWA, an admin panel, and a quota-enforcing AI proxy. The desktop overlay now supports a **Chashm account (subscription)** mode alongside BYOK and runs on Linux and Windows. A dependency-free Android WebView app connects to the same server.

**Downloads:** `Chashm-Linux.tar.gz` (full source + `./install.sh`), `Chashm-Windows-x64.zip` (`Chashm.exe`, Windows 10/11 x64), `Chashm-Android.apk` (Android 7.0+). Subscriptions require deploying the server in `server/` — see [`docs/DEPLOYMENT.md`](https://github.com/sscodergaming-hue/chashm/blob/main/docs/DEPLOYMENT.md). BYOK mode still works with no server. The Android APK is debug-signed for sideloading; the Windows exe is unsigned (SmartScreen → More info → Run anyway, or build from source).
