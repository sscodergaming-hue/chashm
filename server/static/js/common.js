/* Chashm web app — shared helpers, icons, i18n (fa/en) and API client. */
(function () {
  "use strict";

  /* ------------------------------------------------------------------ icons */
  const ICONS = {
    eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3.1"/>',
    home: '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V20a1 1 0 0 0 1 1h4v-6h4v6h4a1 1 0 0 0 1-1V9.5"/>',
    sparkles: '<path d="m12 3 1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3Z"/><path d="m19 15 .8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8L19 15Z"/><path d="m5 15 .7 1.8L7.5 17.5l-1.8.7L5 20l-.7-1.8L2.5 17.5l1.8-.7L5 15Z"/>',
    crown: '<path d="M3 7.5 7.5 12 12 4l4.5 8L21 7.5 19 19H5L3 7.5Z"/><path d="M5 19h14"/>',
    receipt: '<path d="M6 3h12a1 1 0 0 1 1 1v17l-3-2-2 2-2-2-2 2-2-2-3 2V4a1 1 0 0 1 1-1Z"/><path d="M9 8h6M9 12h6M9 16h3"/>',
    shield: '<path d="M12 3 4.5 6v5.5c0 4.6 3.1 8.3 7.5 9.5 4.4-1.2 7.5-4.9 7.5-9.5V6L12 3Z"/><path d="m9 12 2.2 2.2L15.2 10"/>',
    users: '<circle cx="9" cy="8" r="3.3"/><path d="M2.5 20c.6-3.5 3.2-5.5 6.5-5.5s5.9 2 6.5 5.5"/><path d="M16 5.2a3.2 3.2 0 0 1 0 5.9M18 14.7c2 .7 3.2 2.5 3.5 5.3"/>',
    settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.2a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.9.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.9 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.2a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.9l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.9.3h.1a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.2a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.9-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.9v.1a1.7 1.7 0 0 0 1.5 1h.2a2 2 0 1 1 0 4h-.2a1.7 1.7 0 0 0-1.5 1Z"/>',
    chart: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="m16 17 5-5-5-5"/><path d="M21 12H9"/>',
    login: '<path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4"/><path d="m10 17 5-5-5-5"/><path d="M15 12H3"/>',
    check: '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    x: '<path d="M6 6l12 12M18 6 6 18"/>',
    copy: '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    upload: '<path d="M12 16V4"/><path d="m7 9 5-5 5 5"/><path d="M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/>',
    image: '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9.5" r="1.6"/><path d="m21 15-5-4.5L5 20"/>',
    send: '<path d="M21 3 10 14"/><path d="M21 3 14.5 21l-4.5-7-7-4.5L21 3Z"/>',
    trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/><path d="M10 11v5M14 11v5"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    lock: '<rect x="4" y="10" width="16" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
    mail: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3.5 7 8.5 6 8.5-6"/>',
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c.8-4 4-6 8-6s7.2 2 8 6"/>',
    globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.6 2.6 3.8 5.6 3.8 9s-1.2 6.4-3.8 9c-2.6-2.6-3.8-5.6-3.8-9S9.4 5.6 12 3Z"/>',
    menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
    refresh: '<path d="M20 11a8 8 0 0 0-14.6-3.5L4 9"/><path d="M4 4v5h5"/><path d="M4 13a8 8 0 0 0 14.6 3.5L20 15"/><path d="M20 20v-5h-5"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.2 2"/>',
    card: '<rect x="2.5" y="5" width="19" height="14" rx="2.5"/><path d="M2.5 10h19"/><path d="M6.5 15h4"/>',
    bank: '<path d="M3 9.5 12 4l9 5.5"/><path d="M5 10v8M9.5 10v8M14.5 10v8M19 10v8"/><path d="M3 20h18"/>',
    alert: '<path d="M12 3.5 2.8 19.5h18.4L12 3.5Z"/><path d="M12 10v4.5M12 17.3v.2"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 7.7v.2"/>',
    zap: '<path d="M13 2 4 14h6l-1 8 9-12h-6l1-8Z"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.8-3.8"/>',
    key: '<circle cx="8" cy="15" r="4"/><path d="m10.8 12.2 8.7-8.7M16 7l3 3M13.5 9.5l2 2"/>',
    edit: '<path d="M4 20h4l10.5-10.5a2.1 2.1 0 0 0-3-3L5 17v3Z"/><path d="m13.5 7.5 3 3"/>',
    ban: '<circle cx="12" cy="12" r="9"/><path d="m5.6 5.6 12.8 12.8"/>',
    external: '<path d="M14 4h6v6"/><path d="M20 4 11 13"/><path d="M18 14v4a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4"/>',
    star: '<path d="m12 3 2.7 5.6 6.1.8-4.4 4.3 1.1 6.1L12 16.9 6.5 19.8l1.1-6.1L3.2 9.4l6.1-.8L12 3Z"/>',
    scan: '<path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/><path d="M4 12h16"/>',
    translate: '<path d="M4 5h8M8 3v2M5.5 12c2.5-1.6 4.2-4.2 4.8-7M4 9c1.4 2.6 3.6 4.6 6 5.6"/><path d="m12 20 4-9 4 9M13.6 17h4.8"/>',
    layers: '<path d="m12 3 9 5-9 5-9-5 9-5Z"/><path d="m3 13 9 5 9-5"/><path d="m3 17 9 5 9-5"/>',
    smartphone: '<rect x="6" y="2.5" width="12" height="19" rx="2.5"/><path d="M10.5 18.5h3"/>',
    monitor: '<rect x="2.5" y="4" width="19" height="13" rx="2"/><path d="M8 21h8M12 17v4"/>',
    chevron: '<path d="m9 6 6 6-6 6"/>',
    wallet: '<path d="M3 7a2 2 0 0 1 2-2h13v4"/><path d="M3 7v11a2 2 0 0 0 2 2h15V9H5a2 2 0 0 1-2-2Z"/><circle cx="16.5" cy="14.5" r="1.2" fill="currentColor" stroke="none"/>',
    calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    doc: '<path d="M6 3h8l4 4v14H6V3Z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>',
    camera: '<path d="M4 8h3l1.5-2.5h7L17 8h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1Z"/><circle cx="12" cy="13.2" r="3.3"/>',
    gift: '<rect x="3" y="8" width="18" height="4" rx="1"/><path d="M5 12v8h14v-8M12 8v12"/><path d="M12 8c-1.5-3-5-3.4-5-1.4S9.5 8 12 8Zm0 0c1.5-3 5-3.4 5-1.4S14.5 8 12 8Z"/>',
    bolt: '<path d="M11 2 5 13h6l-1 9 8-12h-6l1-8Z"/>',
    save: '<path d="M5 3h11l4 4v13a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1Z"/><path d="M7 3v5h8V3M7 21v-7h10v7"/>',
    arrow: '<path d="M19 12H5"/><path d="m11 18-6-6 6-6"/>',
    question: '<circle cx="12" cy="12" r="9"/><path d="M9.2 9.2a2.9 2.9 0 0 1 5.6 1c0 1.9-2.8 2.5-2.8 4.1M12 17.2v.2"/>',
  };

  function icon(name, extraClass) {
    const body = ICONS[name] || ICONS.info;
    return `<svg class="icon${extraClass ? " " + extraClass : ""}" viewBox="0 0 24 24" aria-hidden="true">${body}</svg>`;
  }

  /* -------------------------------------------------------------------- i18n */
  const I18N = {
    fa: {
      "meta.title": "چشم | دستیار بینایی هوشمند",
      "brand.tag": "دستیار بینایی",
      "common.loading": "در حال بارگذاری…",
      "common.error": "خطایی رخ داد",
      "common.retry": "تلاش دوباره",
      "common.save": "ذخیره",
      "common.cancel": "انصراف",
      "common.close": "بستن",
      "common.confirm": "تایید",
      "common.search": "جستجو",
      "common.copy": "کپی",
      "common.copied": "کپی شد",
      "common.logout": "خروج",
      "common.login": "ورود",
      "common.register": "ثبت‌نام",
      "common.email": "ایمیل",
      "common.phone": "شماره موبایل",
      "common.phoneHint": "مثال: 09123456789",
      "profile.title": "پروفایل و امنیت",
      "profile.username": "نام کاربری جدید",
      "profile.save": "ذخیره تغییرات",
      "profile.saved": "پروفایل ذخیره شد.",
      "profile.currentPassword": "رمز عبور فعلی (برای تایید)",
      "tickets.title": "پشتیبانی / تیکت",
      "tickets.new": "تیکت جدید",
      "tickets.subject": "موضوع",
      "tickets.message": "پیام",
      "tickets.priority": "اولویت",
      "tickets.priority.low": "کم",
      "tickets.priority.normal": "عادی",
      "tickets.priority.medium": "متوسط",
      "tickets.priority.critical": "ضروری",
      "tickets.send": "ارسال",
      "tickets.empty": "هنوز تیکتی ثبت نشده.",
      "tickets.created": "تیکت ثبت شد.",
      "tickets.reply": "پاسخ",
      "tickets.close": "بستن تیکت",
      "tickets.status.open": "باز",
      "tickets.status.answered": "پاسخ داده شده",
      "tickets.status.closed": "بسته",
      "common.password": "رمز عبور",
      "common.username": "نام کاربری",
      "common.optional": "اختیاری",
      "common.yes": "بله",
      "common.no": "خیر",
      "common.all": "همه",
      "common.actions": "عملیات",
      "common.status": "وضعیت",
      "common.date": "تاریخ",
      "common.amount": "مبلغ",
      "common.plan": "اشتراک",
      "common.user": "کاربر",
      "common.none": "موردی نیست",
      "common.send": "ارسال",
      "common.delete": "حذف",
      "common.edit": "ویرایش",
      "common.view": "مشاهده",
      "common.download": "دانلود",
      "common.time": "زمان",
      "common.status": "وضعیت",
      "common.refresh": "به‌روزرسانی",
      "common.unknownError": "خطای ناشناخته",
      "common.networkError": "ارتباط با سرور برقرار نشد. اتصال اینترنت را بررسی کنید.",
      "common.sessionExpired": "نشست شما منقضی شده است. لطفاً دوباره وارد شوید.",
      "common.saved": "تغییرات ذخیره شد.",
      "common.required": "لطفاً همهٔ فیلدهای لازم را کامل کنید.",
      "common.days": "روز",
      "common.quota": "سهمیه",
      "common.plan.free": "رایگان",
      "common.plan.plus": "پلاس",
      "common.plan.pro": "پرو",
      "common.langName": "English",
      "common.toman": "تومان",
      "status.pending_receipt": "در انتظار رسید",
      "status.pending_review": "در انتظار تایید مدیر",
      "status.approved": "تایید شده",
      "status.rejected": "رد شده",
      "status.cancelled": "لغو شده",

      /* landing */
      "nav.features": "امکانات",
      "nav.pricing": "تعرفه‌ها",
      "nav.how": "چطور کار می‌کند",
      "nav.faq": "پرسش‌ها",
      "nav.login": "ورود",
      "nav.start": "شروع رایگان",
      "nav.dashboard": "داشبورد",
      "nav.admin": "پنل مدیریت",
      "hero.badge": "کلاینت چشم را دانلود کنید",
      "hero.title1": "دنیا را با یک",
      "hero.titleGrad": "نگاه",
      "hero.title2": "ببین.",
      "hero.lead": "چشم را روی دستگاه خود نصب کنید. این صفحه فقط برای دانلود کلاینت است؛ برنامه داخل خود کلاینت اجرا می‌شود (نه داخل مرورگر). پس از نصب، آدرس همین سرور را وارد کنید و وارد حساب خود شوید.",
      "hero.cta1": "دانلود اندروید",
      "hero.cta2": "دانلود ویندوز",
      "hero.cta3": "ورود به پنل",
      "dl.section": "دانلود کلاینت",
      "dl.sectionLead": "کلاینت مناسب دستگاه خود را انتخاب کنید. برنامه داخل خود کلاینت اجرا می‌شود.",
      "dl.android": "اندروید (APK)",
      "dl.androidDesc": "برای گوشی و تبلت اندروید. فایل APK را دانلود و نصب کنید.",
      "dl.windows": "ویندوز (x64)",
      "dl.windowsDesc": "نسخهٔ پرتابل برای ویندوز ۱۰/۱۱ — بدون نیاز به نصب پایتون.",
      "dl.linux": "لینوکس",
      "dl.linuxDesc": "نصب با یک دستور (برای Hyprland / Omarchy).",
      "dl.downloadBtn": "دانلود",
      "dl.copyCmd": "کپی دستور",
      "dl.copied": "کپی شد",
      "dl.openPanel": "ورود / پنل وب",
       "dl.openPanelDesc": "بعد از نصب کلاینت، این آدرس سرور را داخل برنامه وارد کنید.",
      "dl.serverHint": "آدرس این سرور:",
      "hero.trust1": "۲ جستجوی رایگان در هفته",
      "hero.trust2": "۴۲ زبان پاسخ",
      "hero.trust3": "پرداخت امن با تایید مدیر",
      "demo.title": "پنجرهٔ چشم",
      "demo.selected": "ناحیهٔ انتخابی: رسید پرداخت — تحلیل کن",
      "demo.chip1": "پاسخ در ۲ ثانیه",
      "demo.chip2": "۴۲ زبان",
      "features.eyebrow": "چرا چشم؟",
      "features.title": "یک دستیار، همهٔ نگاه‌ها",
      "features.lead": "هر چیزی که روی صفحه می‌بینید، یک سؤال است. چشم آن را می‌فهمد.",
      "f1.t": "اسکن فوری صفحه",
      "f1.d": "با یک میان‌بر، ناحیهٔ دلخواه صفحه را انتخاب کنید؛ چشم تصویر را می‌خواند و در همان لحظه تحلیل می‌کند.",
      "f2.t": "۴۲ زبان پاسخ",
      "f2.d": "پاسخ را به زبان دلخواه خود بگیرید؛ از فارسی و انگلیسی تا عربی، ژاپنی، آلمانی و روسی.",
      "f3.t": "ترجمه و OCR دقیق",
      "f3.d": "متن‌های داخل تصویر، تابلوها، منوها و اسناد را استخراج، ترجمه و خلاصه کنید.",
      "f4.t": "تحلیل تصویر و نمودار",
      "f4.d": "نمودارها، جدول‌ها، کدها و اسکرین‌شات‌ها را کاوش کنید و توضیح ساده و دقیق بگیرید.",
      "f5.t": "حریم خصوصی واقعی",
      "f5.d": "کلید سرویس هوش مصنوعی روی سرور می‌ماند؛ سهمیهٔ شما شفاف شمرده می‌شود و رسیدها فقط برای مدیر قابل مشاهده‌اند.",
      "f6.t": "همه‌جا همراه شما",
      "f6.d": "روی دسکتاپ لینوکس و ویندوز، موبایل اندروید و مرورگر وب؛ حساب واحد و سهمیهٔ هماهنگ.",
      "pricing.eyebrow": "تعرفه‌ها",
      "pricing.title": "ساده، شفاف، منصفانه",
      "pricing.lead": "رایگان شروع کنید؛ هر وقت خواستید با پرداخت کارت‌به‌کارت و تایید مدیر ارتقا بگیرید.",
      "pricing.popular": "پیشنهاد ما",
      "pricing.perMonth": "در ماه",
      "pricing.perWeek": "در هفته",
      "pricing.choose": "انتخاب و پرداخت",
      "pricing.start": "شروع رایگان",
      "pricing.loading": "در حال دریافت تعرفه‌ها…",
      "pricing.note": "پرداخت‌ها کارت‌به‌کارت هستند؛ پس از ارسال تصویر رسید، مدیر آن را بررسی و اشتراک را فعال می‌کند.",
      "pricing.cta.login": "برای خرید وارد شوید",
      "how.eyebrow": "در سه قدم",
      "how.title": "چطور شروع می‌کنید؟",
      "s1.t": "حساب بسازید",
      "s1.d": "در چند ثانیه ثبت‌نام کنید و ۲ جستجوی رایگان هفتگی بگیرید.",
      "s2.t": "اشتراک را انتخاب کنید",
      "s2.d": "پلاس یا پرو را انتخاب کنید و مبلغ را به کارت اعلام‌شده کارت‌به‌کارت کنید.",
      "s3.t": "رسید را بفرستید",
      "s3.d": "تصویر رسید و تاریخ واریز را بارگذاری کنید تا برای بررسی مدیر ارسال شود.",
      "s4.t": "فعال‌سازی خودکار",
      "s4.d": "به محض تایید مدیر، اشتراک و سهمیهٔ شما بلافاصله فعال می‌شود.",
      "faq.eyebrow": "پرسش‌های پرتکرار",
      "faq.title": "هر چه لازم است بدانید",
      "q1.q": "اشتراک رایگان چه امکاناتی دارد؟",
      "q1.a": "با حساب رایگان ۲ جستجوی هوشمند در هفته دارید که شامل تحلیل تصویر، OCR، ترجمه و پاسخ به ۴۲ زبان می‌شود. سقف رایگان در ابتدای هر هفتهٔ جدید (دوشنبه) از نو شروع می‌شود.",
      "q2.q": "پرداخت چطور انجام می‌شود؟",
      "q2.a": "پس از انتخاب پلاس یا پرو، شمارهٔ کارت، نام صاحب کارت و نام بانک نمایش داده می‌شود. مبلغ را کارت‌به‌کارت کنید، سپس تصویر رسید، تاریخ واریز و کد پیگیری را ارسال کنید. مدیر رسید را بررسی می‌کند و پس از تایید، اشتراک فعال می‌شود.",
      "q3.q": "اگر رسید رد شود چه می‌شود؟",
      "q3.a": "دلیل رد شدن نمایش داده می‌شود و می‌توانید رسید صحیح را دوباره ارسال کنید. تا زمان تایید، اشتراک قبلی شما بدون تغییر باقی می‌ماند.",
      "q4.q": "آیا می‌توانم بدون حساب از کلید هوش مصنوعی خودم استفاده کنم؟",
      "q4.a": "بله. نسخهٔ دسکتاپ حالت «کلید شخصی» را دارد که در آن کلید شما فقط روی دستگاه خودتان ذخیره می‌شود. حالت «حساب چشم» کلید را روی سرور نگه می‌دارد و سهمیه و پرداخت را مدیریت می‌کند.",
      "q5.q": "روی چه دستگاه‌هایی کار می‌کند؟",
      "q5.a": "دسکتاپ لینوکس (Hyprland / Omarchy)، ویندوز، اندروید و هر مرورگر مدرن از طریق وب. حساب شما در همهٔ آن‌ها مشترک است.",
      "cta.title": "همین حالا دنیا را با یک نگاه ببینید",
      "cta.lead": "ثبت‌نام رایگان است و اولین ۲ جستجوی هفتهٔ شما آماده است.",
      "cta.btn": "ساخت حساب رایگان",
      "footer.tag": "چشم؛ دستیار بینایی هوشمند متن‌باز با پشتیبانی از ۴۲ زبان.",
      "footer.docs": "مستندات و سورس",
      "footer.payment": "پرداخت کارت‌به‌کارت با تایید مدیر",
      "footer.rights": "همهٔ حقوق محفوظ است.",

      /* auth */
      "auth.loginTitle": "خوش آمدید",
      "auth.loginLead": "برای دسترسی به داشبورد و سهمیهٔ خود وارد شوید.",
      "auth.registerTitle": "ساخت حساب چشم",
      "auth.registerLead": "رایگان شروع کنید و ۲ جستجو در هفته بگیرید.",
      "auth.tabLogin": "ورود",
      "auth.tabRegister": "ثبت‌نام",
      "auth.identifier": "نام کاربری یا ایمیل",
      "auth.identifierPh": "مثلاً ali یا ali@example.com",
      "auth.usernamePh": "حروف انگلیسی، عدد، نقطه، خط تیره (۳ تا ۳۲)",
      "auth.emailPh": "name@example.com",
      "auth.passwordPh": "حداقل ۸ کاراکتر، شامل حرف بزرگ، حرف کوچک و عدد",
      "auth.passwordPh2": "تکرار رمز عبور",
      "auth.remember": "مرا به خاطر بسپار",
      "auth.loginBtn": "ورود به حساب",
      "auth.registerBtn": "ساخت حساب",
      "auth.toRegister": "حساب ندارید؟ ثبت‌نام کنید",
      "auth.toLogin": "حساب دارید؟ وارد شوید",
      "auth.emailOptional": "برای بازیابی حساب توصیه می‌شود",
      "auth.pwHint": "حداقل ۸ کاراکتر، شامل حرف بزرگ، حرف کوچک و عدد",
      "auth.loginOk": "خوش آمدید!",
      "auth.registerOk": "حساب شما ساخته شد. خوش آمدید!",
      "auth.agree": "با ثبت‌نام، قوانین استفادهٔ منصفانه و حریم خصوصی را می‌پذیرید.",
      "auth.needFields": "نام کاربری و رمز عبور را وارد کنید.",
      "auth.passwordMismatch": "دو رمز عبور یکسان نیستند.",
      "auth.showPw": "نمایش رمز عبور",
      "auth.backHome": "بازگشت به صفحهٔ اصلی",
      "auth.err.password_length": "رمز عبور باید بین ۸ تا ۱۲۸ کاراکتر باشد.",
      "auth.err.password_weak": "رمز عبور باید حداقل یک حرف بزرگ، یک حرف کوچک و یک عدد داشته باشد.",
      "auth.totpHint": "اگر احراز هویت دومرحله‌ای فعال است، کد ۶ رقمی را وارد کنید.",
      "auth.err.totp_required": "کد تأیید دومرحله‌ای لازم است.",
      "auth.err.totp_invalid": "کد تأیید دومرحله‌ای نامعتبر است.",
      "auth.err.totp_setup_required": "ابتدا راه‌اندازی احراز هویت دومرحله‌ای را انجام دهید.",
      "auth.err.totp_already_enabled": "احراز هویت دومرحله‌ای قبلاً فعال شده است.",
      "auth.err.totp_not_enabled": "احراز هویت دومرحله‌ای فعال نیست.",
      "auth.err.rate_limited": "درخواست‌های زیادی در زمان کوتاه ارسال شد. کمی صبر کنید و دوباره تلاش کنید.",
      "auth.err.username_invalid": "نام کاربری باید ۳ تا ۳۲ کاراکتر و شامل حروف انگلیسی، عدد، نقطه، خط تیره یا زیرخط باشد.",
      "auth.err.email_invalid": "ایمیل معتبر نیست.",
      "auth.err.username_taken": "این نام کاربری قبلاً گرفته شده است.",
      "auth.err.email_taken": "این ایمیل قبلاً ثبت شده است.",
      "auth.err.invalid_credentials": "نام کاربری/ایمیل یا رمز عبور اشتباه است.",
      "auth.err.too_many_attempts": "تلاش‌های ناموفق زیاد بود. چند دقیقه صبر کنید و دوباره تلاش کنید.",
      "auth.err.account_disabled": "این حساب غیرفعال شده است. با پشتیبانی تماس بگیرید.",

      /* app shell */
      "app.nav.dashboard": "داشبورد",
      "app.nav.lens": "چشم من",
      "app.nav.plans": "تعرفه‌ها",
      "app.nav.payments": "پرداخت‌ها",
      "app.nav.security": "امنیت",
      "app.nav.home": "خانه",
      "app.top.dashboard": "داشبورد",
      "app.top.dashboardSub": "خلاصهٔ حساب و سهمیهٔ شما",
      "app.top.lens": "چشم من",
      "app.top.lensSub": "تصویر یا متن را تحلیل کنید",
      "app.top.plans": "تعرفه‌ها و ارتقا",
      "app.top.plansSub": "پلن مناسب را انتخاب و پرداخت کنید",
      "app.top.payments": "پرداخت‌های من",
      "app.top.paymentsSub": "تاریخچهٔ سفارش‌ها و وضعیت بررسی رسید",
      "app.top.security": "امنیت حساب",
      "app.top.securitySub": "رمز عبور و دستگاه‌های فعال",

      "dash.hello": "سلام {name} 👋",
      "dash.sub": "امروز چه چیزی را نگاه کنیم؟",
      "dash.newSearch": "جستجوی جدید با چشم",
      "dash.upgrade": "ارتقای اشتراک",
      "dash.manage": "مدیریت پرداخت‌ها",
      "dash.quotaTitle": "سهمیهٔ جستجو",
      "dash.plan": "اشتراک فعلی",
      "dash.used": "مصرف‌شده",
      "dash.remaining": "باقی‌مانده",
      "dash.periodEnd": "پایان دورهٔ جاری",
      "dash.expires": "انقضای اشتراک",
      "dash.ringOf": "از {n}",
      "dash.searchLeft": "جستجو مانده",
      "dash.usedOf": "استفاده‌شده",
      "dash.lowQuota": "سهمیهٔ شما رو به پایان است. برای ادامهٔ بدون وقفه ارتقا دهید.",
      "dash.zeroQuota": "سهمیهٔ شما تمام شده است. برای ادامه اشتراک را ارتقا دهید.",
      "dash.recentPayments": "پرداخت‌های اخیر",
      "dash.noPayments": "هنوز پرداختی ثبت نکرده‌اید. از بخش تعرفه‌ها شروع کنید.",
      "dash.tips": "نکته‌های چشم",
      "dash.tip1": "تصویر را در کادر جستجو بچسبانید (Ctrl+V) یا رها کنید تا سریع تحلیل شود.",
      "dash.tip2": "برای پاسخ دقیق‌تر بنویسید: «این جدول را خلاصه کن و ستون‌هایش را توضیح بده».",
      "dash.tip3": "پاسخ‌ها را می‌توانید کپی یا به‌صورت فایل Markdown ذخیره کنید.",
      "dash.tip4": "پرداخت‌های در انتظار بررسی معمولاً کمتر از ۳۰ دقیقه تایید می‌شوند.",
      "dash.history": "تاریخچهٔ سفارش‌ها",
      "dash.viewAll": "مشاهدهٔ همه",

      "lens.title": "میز کار چشم",
      "lens.sub": "یک تصویر بفرستید یا سؤالی بپرسید؛ چشم تحلیل می‌کند.",
      "lens.placeholder": "سؤال خود را بنویسید… مثلاً: «این رسید را خلاصه کن» یا «این خطا را توضیح بده»",
      "lens.attach": "افزودن تصویر",
      "lens.removeImage": "حذف تصویر",
      "lens.send": "ارسال",
      "lens.newChat": "گفتگوی جدید",
      "lens.you": "شما",
      "lens.ai": "چشم",
      "lens.copy": "کپی پاسخ",
      "lens.save": "ذخیرهٔ پاسخ",
      "lens.regenerate": "پاسخ دوباره",
      "lens.analyze": "تحلیل کن",
      "lens.translate": "ترجمه کن",
      "lens.extract": "متن را استخراج کن",
      "lens.explain": "ساده توضیح بده",
      "lens.emptyTitle": "چه چیزی را نگاه کنیم؟",
      "lens.emptySub": "می‌توانید یک اسکرین‌شات، عکس رسید، نمودار یا هر تصویری را بارگذاری کنید — یا فقط بنویسید.",
      "lens.quotaLeft": "{n} جستجو باقی‌مانده",
      "lens.needInput": "لطفاً یک پیام یا تصویر ارسال کنید.",
      "lens.imageOnly": "این تصویر را تحلیل کن و نکات مهمش را به زبان ساده بگو.",
      "lens.copyOk": "پاسخ کپی شد.",
      "lens.saveOk": "فایل پاسخ ذخیره شد.",
      "lens.error": "ارسال پیام ناموفق بود: {msg}",
      "lens.quotaTitle": "سهمیهٔ جستجو تمام شد",
      "lens.quotaBody": "برای ادامه، یکی از پلن‌های پلاس یا پرو را انتخاب کنید. اشتراک شما بلافاصله پس از تایید مدیر فعال می‌شود.",
      "lens.seePlans": "مشاهدهٔ تعرفه‌ها",
      "lens.tooBig": "حجم تصویر نباید بیشتر از ۵ مگابایت باشد.",
      "lens.badType": "فقط تصویر JPG، PNG یا WebP پشتیبانی می‌شود.",
      "lens.imageLimit": "حداکثر ۲ تصویر می‌توانید ضمیمه کنید.",
      "lens.thinking": "چشم در حال نگاه کردن است…",
      "lens.plan": "پلن {plan}",
      "lens.privacy": "تصویر شما فقط برای پاسخ به همین درخواست به سرویس هوش مصنوعی ارسال می‌شود و روی سرور چشم ذخیره نمی‌شود.",
      "lens.stopped": "پاسخ متوقف شد.",
      "lens.pasteHint": "Ctrl+V برای چسباندن تصویر · Enter برای ارسال",
      "lens.quickTitle": "درخواست‌های سریع",
      "lens.autoLang": "زبان خودکار (مثل پیام)",
      "lens.stop": "توقف",
      "lens.emptyAnswer": "پاسخی دریافت نشد. لطفاً دوباره تلاش کنید.",
      "lens.prompt.analyze": "این تصویر را کامل تحلیل کن و نکات مهمش را به زبان ساده بگو.",
      "lens.prompt.translate": "متن داخل تصویر را استخراج و به زبانی که در بالا انتخاب کرده‌ام ترجمه کن.",
      "lens.prompt.extract": "متن داخل تصویر را دقیق استخراج کن و ساختارش را حفظ کن.",
      "lens.prompt.explain": "این تصویر را خیلی ساده و قدم‌به‌قدم توضیح بده.",
      "dash.periodLabel": "دورهٔ سهمیه",
      "dash.renew": "تمدید اشتراک",
      "pricing.amountFmt": "{n} تومان",
      "pricing.unitFree": "برای همیشه رایگان",
      "pricing.none": "تعرفه‌ای برای نمایش نیست.",
      "pricing.quotaUnit": "جستجو",
      "pricing.freeSub": "۲ جستجوی هوشمند در هفته",
      "plans.start": "شروع رایگان",
      "plans.renew": "تمدید اشتراک",
      "pay.orderNo": "سفارش #{id}",
      "app.nav.menu": "منو",

      "plans.title": "ارتقای اشتراک",
      "plans.sub": "پلن دلخواه را انتخاب کنید؛ پرداخت کارت‌به‌کارت است و مدیر آن را تایید می‌کند.",
      "plans.current": "اشتراک فعلی شما",
      "plans.choose": "انتخاب و پرداخت",
      "plans.freeNow": "اشتراک فعلی",
      "plans.unavailable": "غیرفعال",
      "plans.confirmTitle": "ساخت سفارش پرداخت",
      "plans.confirmBody": "سفارش برای پلن «{plan}» به مبلغ {amount} تومان ساخته می‌شود. پس از آن اطلاعات کارت و فرم ارسال رسید نمایش داده می‌شود.",
      "plans.confirmBtn": "ساخت سفارش",
      "plans.created": "سفارش ساخته شد. لطفاً مبلغ را کارت‌به‌کارت کنید و رسید را ارسال کنید.",
      "plans.notConfigured": "مدیر هنوز اطلاعات کارت بانکی را ثبت نکرده است. لطفاً کمی بعد دوباره تلاش کنید.",
      "plans.paymentHistory": "سفارش‌های من",
      "plans.freeFeatures": "امکانات رایگان",

      "pay.infoTitle": "اطلاعات پرداخت کارت‌به‌کارت",
      "pay.refCode": "کد پیگیری سفارش",
      "pay.payable": "مبلغ قابل پرداخت",
      "pay.transferTo": "مبلغ را به شماره کارت زیر واریز کنید",
      "pay.holder": "صاحب کارت",
      "pay.bank": "بانک",
      "pay.copyCard": "کپی شماره کارت",
      "pay.cardCopied": "شماره کارت کپی شد.",
      "pay.amountCopied": "مبلغ کپی شد.",
      "pay.instructions": "راهنمای پرداخت",
      "pay.uploadTitle": "ارسال رسید پرداخت",
      "pay.uploadHint": "تصویر رسید را اینجا بکشید یا کلیک کنید",
      "pay.uploadTypes": "JPG، PNG یا WebP — حداکثر ۸ مگابایت",
      "pay.transferDate": "تاریخ واریز",
      "pay.tracking": "کد پیگیری / شماره ارجاع",
      "pay.trackingPh": "اختیاری — مثلاً ۱۲۳۴۵۶۷۸۹",
      "pay.note": "توضیح برای مدیر",
      "pay.notePh": "اختیاری — مثلاً از کارت به نام … واریز شد",
      "pay.submit": "ارسال رسید برای بررسی",
      "pay.submitting": "در حال ارسال…",
      "pay.needReceipt": "لطفاً تصویر رسید را انتخاب کنید.",
      "pay.needDate": "تاریخ واریز را وارد کنید.",
      "pay.needTransfer": "لطفاً تصویر رسید و تاریخ واریز را وارد کنید.",
      "pay.submitted": "رسید شما ارسال شد و در انتظار تایید مدیر است.",
      "pay.waitingTitle": "در انتظار تایید مدیر",
      "pay.waitingBody": "رسید شما دریافت شد. به محض تایید مدیر، اشتراک «{plan}» به‌طور خودکار فعال می‌شود و همین صفحه به‌روز خواهد شد.",
      "pay.refresh": "بررسی وضعیت",
      "pay.rejectedTitle": "رسید شما رد شد",
      "pay.rejectedBody": "لطفاً دلیل را بخوانید و رسید صحیح را دوباره ارسال کنید.",
      "pay.approvedTitle": "اشتراک فعال شد 🎉",
      "pay.approvedBody": "پرداخت شما تایید و پلن «{plan}» فعال شد. از بخش «چشم من» شروع به استفاده کنید.",
      "pay.cancelledTitle": "سفارش لغو شده",
      "pay.cancelledBody": "این سفارش لغو شده است. می‌توانید سفارش جدیدی بسازید.",
      "pay.pendingReceiptBody": "برای تکمیل سفارش، مبلغ را به کارت زیر واریز کنید و تصویر رسید را بارگذاری نمایید.",
      "pay.cancel": "لغو سفارش",
      "pay.cancelConfirm": "آیا مطمئن هستید که می‌خواهید این سفارش را لغو کنید؟",
      "pay.cancelledToast": "سفارش لغو شد.",
      "pay.resubmit": "ارسال رسید جدید",
      "pay.timeline": "روند سفارش",
      "pay.event.pending_receipt": "سفارش ساخته شد — در انتظار رسید",
      "pay.event.pending_review": "رسید ارسال شد — در انتظار بررسی مدیر",
      "pay.event.approved": "تایید شد و اشتراک فعال شد",
      "pay.event.rejected": "رسید رد شد",
      "pay.event.cancelled": "سفارش لغو شد",
      "pay.byUser": "توسط شما",
      "pay.byAdmin": "توسط مدیر",
      "pay.adminNote": "پیام مدیر",
      "pay.userNote": "یادداشت شما",
      "pay.transferDateLabel": "تاریخ واریز",
      "pay.trackingLabel": "کد پیگیری",
      "pay.receiptLabel": "تصویر رسید",
      "pay.viewReceipt": "مشاهدهٔ رسید",
      "pay.noPayments": "هنوز سفارشی ندارید.",
      "pay.details": "جزئیات سفارش",
      "pay.updated": "آخرین به‌روزرسانی",
      "pay.createdAt": "تاریخ ساخت",
      "pay.fetchError": "دریافت اطلاعات سفارش ناموفق بود.",
      "pay.err.receipt_missing": "تصویر رسید انتخاب نشده است.",
      "pay.err.receipt_too_large": "حجم تصویر رسید بیشتر از ۸ مگابایت است.",
      "pay.err.receipt_type_invalid": "فرمت رسید باید JPG، PNG یا WebP باشد.",
      "pay.err.receipt_invalid": "فایل انتخابی یک تصویر معتبر نیست.",
      "pay.err.transfer_date_invalid": "تاریخ واریز نامعتبر است. فرمت YYYY-MM-DD را وارد کنید.",
      "pay.err.receipt_locked": "رسید این سفارش در حال بررسی است و قابل تغییر نیست.",
      "pay.err.invalid_payment_status": "این عملیات در وضعیت فعلی سفارش مجاز نیست.",
      "pay.err.payment_not_configured": "اطلاعات کارت هنوز توسط مدیر ثبت نشده است.",
      "pay.err.too_many_pending_payments": "شما ۳ سفارش باز دارید. ابتدا یکی را تکمیل یا لغو کنید.",
      "pay.err.plan_inactive": "این پلن در حال حاضر فعال نیست.",
      "pay.err.plan_not_purchasable": "این پلن قابل خرید نیست.",
      "pay.err.plan_invalid": "پلن انتخاب‌شده معتبر نیست.",

      "sec.title": "امنیت حساب",
      "sec.sub": "رمز عبور و نشست‌های فعال خود را مدیریت کنید.",
      "sec.profile": "مشخصات حساب",
      "sec.joined": "تاریخ عضویت",
      "sec.lastLogin": "آخرین ورود",
      "sec.role": "نقش",
      "sec.roleUser": "کاربر",
      "sec.roleAdmin": "مدیر",
      "sec.changePw": "تغییر رمز عبور",
      "sec.currentPw": "رمز عبور فعلی",
      "sec.newPw": "رمز عبور جدید",
      "sec.confirmPw": "تکرار رمز عبور جدید",
      "sec.changePwBtn": "تغییر رمز عبور",
      "sec.pwChanged": "رمز عبور با موفقیت تغییر کرد و سایر دستگاه‌ها خارج شدند.",
      "sec.pwMismatch": "رمز عبور جدید و تکرار آن یکسان نیستند.",
      "sec.err.current_password_wrong": "رمز عبور فعلی اشتباه است.",
      "sec.err.password_same": "رمز عبور جدید باید با رمز فعلی متفاوت باشد.",
      "sec.sessions": "دستگاه‌ها و نشست‌های فعال",
      "sec.logoutAll": "خروج از همهٔ دستگاه‌ها",
      "sec.logoutAllDone": "از همهٔ دستگاه‌ها خارج شدید.",
      "sec.logoutAllConfirm": "همهٔ نشست‌های فعال (از جمله این دستگاه) خارج می‌شوند. ادامه می‌دهید؟",
      "sec.usage": "سابقهٔ مصرف",
      "sec.usageSub": "آخرین جستجوهای انجام‌شده با حساب شما.",
      "sec.exportCsv": "خروجی CSV",
      "sec.usageEmpty": "هنوز جستجویی ثبت نشده است.",
      "sec.usageOk": "موفق",
      "sec.usageRefunded": "بازگشت خورده",
      "sec.usageModel": "مدل",
      "sec.usagePeriod": "دوره",
      "sec.usageSummary": "{ok} موفق · {refunded} بازگشت خورده",
      "sec.2fa": "احراز هویت دومرحله‌ای",
      "sec.2faSub": "با کد ۶ رقمی اپ احراز هویت (مانند Google Authenticator) ورود را امن‌تر کنید.",
      "sec.2faStatusOn": "فعال",
      "sec.2faStatusOff": "غیرفعال",
      "sec.2faSetup": "راه‌اندازی ۲FA",
      "sec.2faEnable": "فعال‌سازی",
      "sec.2faDisable": "غیرفعال‌سازی",
      "sec.2faCode": "کد ۶ رقمی",
      "sec.2faCodePh": "123456",
      "sec.2faPassword": "رمز عبور برای تأیید",
      "sec.2faSecret": "کلید پشتیبان (دستی وارد کنید)",
      "sec.2faUri": "لینک otpauth",
      "sec.2faScan": "این کلید را در اپ احراز هویت اضافه کنید، سپس کد ۶ رقمی را وارد کنید.",
      "sec.2faEnabled": "احراز هویت دومرحله‌ای فعال شد.",
      "sec.2faDisabled": "احراز هویت دومرحله‌ای غیرفعال شد.",
      "sec.2faNeedPassword": "رمز عبور فعلی را وارد کنید.",
      "sec.sessionCurrent": "همین دستگاه",
      "sec.sessionRevoke": "خارج کردن",
      "sec.sessionRevoked": "نشست خارج شد.",
      "sec.sessionCreated": "شروع نشست",
      "sec.sessionSeen": "آخرین فعالیت",
      "sec.sessionExpires": "انقضا",
      "sec.sessionKindWeb": "مرورگر",
      "sec.sessionKindNative": "اپلیکیشن",
      "sec.noSessions": "نشست فعالی یافت نشد.",
      "sec.revokeSelfWarn": "با خارج کردن این نشست از حساب خود خارج می‌شوید.",
      "sec.err.session_not_found": "نشست پیدا نشد.",

      /* admin */
      "admin.title": "پنل مدیریت چشم",
      "admin.badge": "مدیر",
      "admin.nav.overview": "نمای کلی",
      "admin.nav.payments": "پرداخت‌ها",
      "admin.nav.users": "کاربران",
      "admin.nav.plans": "تعرفه‌ها",
      "admin.nav.settings": "تنظیمات",
      "admin.nav.audit": "گزارش فعالیت",
      "admin.top.overview": "نمای کلی",
      "admin.top.overviewSub": "آمار و وضعیت سامانه",
      "admin.top.payments": "بررسی پرداخت‌ها",
      "admin.top.paymentsSub": "تایید یا رد رسیدهای کارت‌به‌کارت",
      "admin.top.users": "مدیریت کاربران",
      "admin.top.usersSub": "پلن، تمدید و غیرفعال‌سازی حساب‌ها",
      "admin.top.plans": "مدیریت تعرفه‌ها",
      "admin.top.plansSub": "قیمت، سهمیه و امکانات هر پلن",
      "admin.top.settings": "تنظیمات سامانه",
      "admin.top.settingsSub": "کارت بانکی، سرویس هوش مصنوعی و اطلاعات تماس",
      "admin.top.audit": "گزارش فعالیت",
      "admin.top.auditSub": "همهٔ رویدادهای مدیریتی و کاربری",
      "admin.deniedTitle": "دسترسی محدود",
      "admin.deniedBody": "این بخش فقط برای مدیران سامانه قابل دسترسی است.",
      "admin.backApp": "بازگشت به داشبورد",
      "admin.backSite": "صفحهٔ اصلی",
      "admin.st.users": "کل کاربران",
      "admin.st.paid": "کاربران اشتراکی",
      "admin.st.pending": "در انتظار بررسی",
      "admin.st.revenue": "درآمد تاییدشده",
      "admin.st.searchesToday": "جستجوهای امروز",
      "admin.st.searchesWeek": "جستجوهای این هفته",
      "admin.st.newWeek": "کاربران جدید (۷ روز)",
      "admin.st.toman": "تومان",
      "admin.warnPayment": "اطلاعات کارت بانکی هنوز کامل نیست؛ کاربران نمی‌توانند سفارش جدید بسازند.",
      "admin.warnUpstream": "سرویس هوش مصنوعی (کلید، آدرس یا مدل) هنوز تنظیم نشده است؛ پاسخ‌ها کار نمی‌کنند.",
      "admin.goSettings": "رفتن به تنظیمات",
      "admin.pendingQueue": "صف بررسی رسیدها",
      "admin.noPending": "رسیدی در انتظار بررسی نیست. 🎉",
      "admin.recentAudit": "فعالیت‌های اخیر",
      "admin.searchPayments": "جستجو با کد پیگیری، نام کاربری یا ایمیل…",
      "admin.searchUsers": "جستجوی کاربر…",
      "admin.th.id": "شناسه",
      "admin.th.user": "کاربر",
      "admin.th.plan": "پلن",
      "admin.th.amount": "مبلغ",
      "admin.th.ref": "کد پیگیری",
      "admin.th.status": "وضعیت",
      "admin.th.transfer": "تاریخ واریز",
      "admin.th.created": "تاریخ ساخت",
      "admin.th.role": "نقش",
      "admin.th.expires": "انقضا",
      "admin.th.quota": "سهمیه",
      "admin.th.disabled": "وضعیت",
      "admin.th.action": "عملیات",
      "admin.noPayments": "پرداختی با این فیلتر یافت نشد.",
      "admin.noUsers": "کاربری یافت نشد.",
      "admin.review": "بررسی رسید",
      "admin.reviewTitle": "بررسی پرداخت #{id}",
      "admin.approve": "تایید و فعال‌سازی اشتراک",
      "admin.reject": "رد رسید",
      "admin.approveNote": "پیام تایید (اختیاری)",
      "admin.approveNotePh": "مثلاً رسید بررسی و تایید شد",
      "admin.rejectNote": "دلیل رد کردن (الزامی)",
      "admin.rejectNotePh": "مثلاً مبلغ واریزی با مبلغ سفارش یکسان نیست",
      "admin.approved": "پرداخت تایید شد و اشتراک کاربر فعال شد.",
      "admin.rejected": "رسید رد شد و به کاربر اطلاع داده شد.",
      "admin.alreadyApproved": "این پرداخت قبلاً تایید شده بود.",
      "admin.rejectNeedNote": "لطفاً دلیل رد را بنویسید (حداقل ۳ کاراکتر).",
      "admin.receiptLoading": "در حال دریافت تصویر رسید…",
      "admin.receiptMissing": "تصویری برای این پرداخت بارگذاری نشده است.",
      "admin.receiptError": "دریافت تصویر رسید ناموفق بود.",
      "admin.receiptZoom": "برای بزرگ‌نمایی کلیک کنید",
      "admin.paymentInfo": "اطلاعات پرداخت",
      "admin.userInfo": "اطلاعات کاربر",
      "admin.orderInfo": "جزئیات سفارش",
      "admin.cardSnapshot": "کارت مقصد در زمان سفارش",
      "admin.userPlanNow": "پلن فعلی کاربر",
      "admin.quickApprove": "تایید",
      "admin.quickReview": "بررسی",
      "admin.usersDetail": "مدیریت کاربر",
      "admin.editUser": "ویرایش کاربر {name}",
      "admin.planSelect": "پلن",
      "admin.planFree": "رایگان",
      "admin.planPlus": "پلاس",
      "admin.planPro": "پرو",
      "admin.extendDays": "تمدید (روز)",
      "admin.extendHint": "فقط برای پلن‌های پولی؛ به تاریخ انقضای فعلی اضافه می‌شود.",
      "admin.disabledLabel": "حساب غیرفعال باشد",
      "admin.noteLabel": "یادداشت داخلی (در گزارش ثبت می‌شود)",
      "admin.saveUser": "ذخیرهٔ تغییرات",
      "admin.userSaved": "تغییرات کاربر ذخیره شد.",
      "admin.selfEditWarn": "برای حفظ امنیت، پلن و وضعیت حساب خودتان را نمی‌توانید از اینجا تغییر دهید.",
      "admin.cannotModifySelf": "نمی‌توانید پلن یا وضعیت حساب خودتان را تغییر دهید.",
      "admin.lastAdmin": "آخرین مدیر فعال را نمی‌توان غیرفعال کرد.",
      "admin.extendInvalid": "تعداد روز تمدید باید بین ۱ تا ۳۶۵۰ باشد.",
      "admin.extendNeedPaid": "تمدید فقط برای پلن‌های پولی امکان‌پذیر است.",
      "admin.nothingToUpdate": "هیچ تغییری برای ذخیره وجود ندارد.",
      "admin.planUpdated": "پلن «{name}» ذخیره شد.",
      "admin.planFeaturesFa": "امکانات (فارسی) — هر خط یک مورد",
      "admin.planFeaturesEn": "امکانات (انگلیسی) — هر خط یک مورد",
      "admin.planNameFa": "نام فارسی",
      "admin.planNameEn": "نام انگلیسی",
      "admin.planPrice": "قیمت (تومان)",
      "admin.planQuota": "سهمیهٔ جستجو",
      "admin.planPeriod": "دورهٔ سهمیه",
      "admin.periodWeek": "هفتگی",
      "admin.periodMonth": "ماهانه",
      "admin.planDuration": "مدت اشتراک (روز)",
      "admin.planSort": "ترتیب نمایش",
      "admin.planActive": "فعال (قابل نمایش و خرید)",
      "admin.planFreeNote": "پلن رایگان باید قیمت صفر و بدون تاریخ انقضا باشد؛ سهمیهٔ آن قابل تغییر است.",
      "admin.savePlan": "ذخیرهٔ پلن",
      "admin.settingsPayment": "پرداخت کارت‌به‌کارت",
      "admin.settingsPaymentSub": "این اطلاعات به کاربران در صفحهٔ پرداخت نمایش داده می‌شود.",
      "admin.cardNumber": "شماره کارت (۱۶ رقم)",
      "admin.cardNumberPh": "6037-9977-1234-5678",
      "admin.cardHolder": "نام صاحب کارت",
      "admin.bankName": "نام بانک",
      "admin.paymentNoteFa": "راهنمای پرداخت (فارسی)",
      "admin.paymentNoteEn": "راهنمای پرداخت (انگلیسی)",
      "admin.supportContact": "راه ارتباطی پشتیبانی",
      "admin.supportPh": "مثلاً @chashm_support یا ایمیل",
      "admin.siteName": "نام سایت",
      "admin.settingsUpstream": "سرویس هوش مصنوعی",
      "admin.settingsUpstreamSub": "سرویس سازگار با OpenAI (chat completions). کلید فقط روی سرور نگهداری می‌شود.",
      "admin.upstreamBase": "آدرس پایهٔ سرویس",
      "admin.upstreamBasePh": "https://api.example.com/v1",
      "admin.upstreamModel": "مدل پیش‌فرض (پشتیبان)",
      "admin.upstreamModelFree": "مدل پلن رایگان",
      "admin.upstreamModelPlus": "مدل پلن پلاس",
      "admin.upstreamModelFreePh": "خالی = مدل پیش‌فرض",
      "admin.upstreamModelPlusPh": "خالی = مدل پیش‌فرض",
      "admin.upstreamModelPro": "مدل ویژهٔ پرو",
      "admin.upstreamModelProPh": "خالی = همان مدل پیش‌فرض",
      "admin.upstreamMaxTokens": "حداکثر توکن خروجی",
      "admin.upstreamMaxTokensHint": "کمتر = مصرف کمتر و پاسخ کوتاه‌تر (۶۴ تا ۸۱۹۲).",
      "admin.upstreamHistory": "تعداد پیام‌های ارسالی (زمینه)",
      "admin.upstreamHistoryHint": "کمتر = مصرف کمتر (۲ تا ۶۴ پیام غیرسیستمی).",
      "admin.fetchModels": "دریافت مدل‌ها",
      "admin.testConnection": "تست اتصال",
      "admin.modelsFetched": "{n} مدل دریافت شد.",
      "admin.modelsEmpty": "مدلی از سرویس دریافت نشد.",
      "admin.testOk": "اتصال موفق بود ({ms} میلی‌ثانیه).",
      "admin.testFail": "اتصال ناموفق بود.",
      "admin.exportUsers": "خروجی کاربران (CSV)",
      "admin.exportPayments": "خروجی پرداخت‌ها (CSV)",
      "admin.resetPassword": "بازنشانی رمز عبور",
      "admin.resetPasswordConfirm": "رمز عبور کاربر بازنشانی و همهٔ نشست‌های او خارج می‌شود. ادامه می‌دهید؟",
      "admin.resetPasswordDone": "رمز عبور بازنشانی شد.",
      "admin.tempPassword": "رمز عبور موقت (یک‌بار نشان داده می‌شود)",
      "admin.copyTempPassword": "کپی رمز موقت",
      "admin.err.upstream_not_configured": "ابتدا آدرس سرویس و کلید API را ذخیره کنید.",
      "admin.err.upstream_error": "خطا در ارتباط با سرویس هوش مصنوعی.",
      "admin.upstreamKey": "کلید API",
      "admin.upstreamKeyPh": "برای تغییر، کلید جدید را وارد کنید",
      "admin.upstreamKeyKeep": "کلید فعلی حفظ می‌شود؛ برای تغییر کلید جدید وارد کنید.",
      "admin.upstreamKeyNotSet": "هنوز کلیدی تنظیم نشده است.",
      "admin.upstreamKeyEnv": "کلید از متغیر محیطی خوانده می‌شود (CHASHM_UPSTREAM_API_KEY) و از اینجا قابل تغییر نیست.",
      "admin.upstreamKeyDb": "کلید در دیتابیس ذخیره شده است.",
      "admin.clearKey": "حذف کلید ذخیره‌شده",
      "admin.clearKeyConfirm": "کلید ذخیره‌شده در دیتابیس حذف شود؟",
      "admin.envOverride": "این مقدار از متغیر محیطی خوانده می‌شود و تغییر آن در اینجا بی‌اثر است.",
      "admin.env.model_free": "این مقدار از متغیر محیطی CHASHM_UPSTREAM_MODEL_FREE خوانده می‌شود.",
      "admin.env.model_plus": "این مقدار از متغیر محیطی CHASHM_UPSTREAM_MODEL_PLUS خوانده می‌شود.",
      "admin.saveSettings": "ذخیرهٔ تنظیمات",
      "admin.settingsSaved": "تنظیمات ذخیره شد.",
      "admin.savePayment": "ذخیرهٔ اطلاعات پرداخت",
      "admin.saveUpstream": "ذخیرهٔ تنظیمات هوش مصنوعی",
      "admin.cardSaved": "اطلاعات کارت ذخیره شد.",
      "admin.upstreamSaved": "تنظیمات هوش مصنوعی ذخیره شد.",
      "admin.configOk": "پیکربندی کامل است",
      "admin.configMissing": "پیکربندی ناقص است",
      "admin.auditTime": "زمان",
      "admin.auditActor": "انجام‌دهنده",
      "admin.auditAction": "رویداد",
      "admin.auditTarget": "هدف",
      "admin.auditDetail": "جزئیات",
      "admin.auditIp": "IP",
      "admin.auditEmpty": "گزارشی ثبت نشده است.",
      "admin.event.payment.approved": "تایید پرداخت",
      "admin.event.payment.rejected": "رد پرداخت",
      "admin.event.payment.created": "ساخت سفارش",
      "admin.event.payment.receipt_submitted": "ارسال رسید",
      "admin.event.payment.cancelled": "لغو سفارش",
      "admin.event.user.register": "ثبت‌نام کاربر",
      "admin.event.user.updated": "ویرایش کاربر",
      "admin.event.plan.updated": "ویرایش تعرفه",
      "admin.event.settings.updated": "ویرایش تنظیمات",
      "admin.event.auth.password_changed": "تغییر رمز عبور",
      "admin.event.auth.session_revoked": "خروج نشست",
      "admin.event.auth.login": "ورود",
      "admin.event.auth.logout": "خروج",
      "admin.event.auth.logout_all": "خروج از همه دستگاه‌ها",
      "admin.event.auth.2fa_setup": "شروع راه‌اندازی ۲FA",
      "admin.event.auth.2fa_enabled": "فعال‌سازی ۲FA",
      "admin.event.auth.2fa_disabled": "غیرفعال‌سازی ۲FA",
      "admin.event.admin.created": "ساخت مدیر",
      "admin.event.admin.password_reset": "بازنشانی رمز توسط مدیر",
      "admin.err.admin_required": "دسترسی مدیر لازم است.",
      "admin.err.cannot_modify_self": "نمی‌توانید پلن یا وضعیت حساب خودتان را تغییر دهید.",
      "admin.err.note_required": "نوشتن دلیل رد (۳ تا ۵۰۰ کاراکتر) الزامی است.",
      "admin.err.card_number_invalid": "شماره کارت باید دقیقاً ۱۶ رقم باشد.",
      "admin.err.setting_invalid": "یکی از مقادیر تنظیمات نامعتبر است.",
      "admin.err.plan_invalid": "مقادیر پلن نامعتبر است.",
      "admin.err.user_not_found": "کاربر پیدا نشد.",
      "admin.err.payment_not_found": "پرداخت پیدا نشد.",
      "admin.err.last_admin": "آخرین مدیر فعال را نمی‌توان غیرفعال کرد.",
      "admin.err.extend_days_invalid": "تعداد روز تمدید نامعتبر است.",
      "admin.err.invalid_payment_status": "این عملیات در وضعیت فعلی پرداخت مجاز نیست.",
      "admin.err.receipt_missing": "این پرداخت رسیدی برای بررسی ندارد.",
      "admin.filter.all": "همه",
    },

    en: {
      "meta.title": "Chashm | Your intelligent vision assistant",
      "brand.tag": "Vision assistant",
      "common.loading": "Loading…",
      "common.error": "Something went wrong",
      "common.retry": "Try again",
      "common.save": "Save",
      "common.cancel": "Cancel",
      "common.close": "Close",
      "common.confirm": "Confirm",
      "common.search": "Search",
      "common.copy": "Copy",
      "common.copied": "Copied",
      "common.logout": "Sign out",
      "common.login": "Sign in",
      "common.register": "Sign up",
      "common.email": "Email",
      "common.phone": "Mobile number",
      "common.phoneHint": "Example: 09123456789",
      "profile.title": "Profile & Security",
      "profile.username": "New username",
      "profile.save": "Save changes",
      "profile.saved": "Profile saved.",
      "profile.currentPassword": "Current password (to confirm)",
      "tickets.title": "Support / Tickets",
      "tickets.new": "New ticket",
      "tickets.subject": "Subject",
      "tickets.message": "Message",
      "tickets.priority": "Priority",
      "tickets.priority.low": "Low",
      "tickets.priority.normal": "Normal",
      "tickets.priority.medium": "Medium",
      "tickets.priority.critical": "Critical",
      "tickets.send": "Send",
      "tickets.empty": "No tickets yet.",
      "tickets.created": "Ticket created.",
      "tickets.reply": "Reply",
      "tickets.close": "Close ticket",
      "tickets.status.open": "Open",
      "tickets.status.answered": "Answered",
      "tickets.status.closed": "Closed",
      "common.password": "Password",
      "common.username": "Username",
      "common.optional": "optional",
      "common.yes": "Yes",
      "common.no": "No",
      "common.all": "All",
      "common.actions": "Actions",
      "common.status": "Status",
      "common.date": "Date",
      "common.amount": "Amount",
      "common.plan": "Plan",
      "common.user": "User",
      "common.none": "Nothing here",
      "common.send": "Send",
      "common.delete": "Delete",
      "common.edit": "Edit",
      "common.view": "View",
      "common.download": "Download",
      "common.time": "Time",
      "common.status": "Status",
      "common.refresh": "Refresh",
      "common.unknownError": "Unknown error",
      "common.networkError": "Could not reach the server. Check your connection.",
      "common.sessionExpired": "Your session has expired. Please sign in again.",
      "common.saved": "Changes saved.",
      "common.required": "Please fill in all required fields.",
      "common.days": "days",
      "common.quota": "Quota",
      "common.plan.free": "Free",
      "common.plan.plus": "Plus",
      "common.plan.pro": "Pro",
      "common.langName": "فارسی",
      "common.toman": "Toman",
      "status.pending_receipt": "Awaiting receipt",
      "status.pending_review": "Awaiting admin review",
      "status.approved": "Approved",
      "status.rejected": "Rejected",
      "status.cancelled": "Cancelled",

      "nav.features": "Features",
      "nav.pricing": "Pricing",
      "nav.how": "How it works",
      "nav.faq": "FAQ",
      "nav.login": "Sign in",
      "nav.start": "Start free",
      "nav.dashboard": "Dashboard",
      "nav.admin": "Admin panel",
      "hero.badge": "Download the Chashm client",
      "hero.title1": "See the world in a",
      "hero.titleGrad": "glance",
      "hero.title2": ".",
      "hero.lead": "Install Chashm on your device. This page is for downloading the client; the app runs inside the client (not in the browser). After installing, enter this server address and sign in.",
      "hero.cta1": "Download Android",
      "hero.cta2": "Download Windows",
      "hero.cta3": "Open panel",
      "dl.section": "Download the client",
      "dl.sectionLead": "Pick the client for your device. The app runs inside the client.",
      "dl.android": "Android (APK)",
      "dl.androidDesc": "For Android phones and tablets. Download and install the APK.",
      "dl.windows": "Windows (x64)",
      "dl.windowsDesc": "Portable build for Windows 10/11 — no Python required.",
      "dl.linux": "Linux",
      "dl.linuxDesc": "Install with one command (for Hyprland / Omarchy).",
      "dl.downloadBtn": "Download",
      "dl.copyCmd": "Copy command",
      "dl.copied": "Copied",
      "dl.openPanel": "Sign in / Web panel",
       "dl.openPanelDesc": "After installing the client, enter this server address inside the app.",
      "dl.serverHint": "This server address:",
      "hero.trust1": "2 free searches every week",
      "hero.trust2": "Answers in 42 languages",
      "hero.trust3": "Secure card-to-card payment with admin approval",
      "demo.title": "Chashm overlay",
      "demo.selected": "Selected area: payment receipt — analyse this",
      "demo.chip1": "Answers in 2 seconds",
      "demo.chip2": "42 languages",
      "features.eyebrow": "Why Chashm?",
      "features.title": "One assistant, every glance",
      "features.lead": "Anything you see on screen is a question. Chashm understands it.",
      "f1.t": "Instant screen scan",
      "f1.d": "With one shortcut, pick any region of your screen; Chashm reads the image and analyses it on the spot.",
      "f2.t": "Answers in 42 languages",
      "f2.d": "Get answers in the language you want — from Persian and English to Arabic, Japanese, German and Russian.",
      "f3.t": "Accurate OCR & translation",
      "f3.d": "Extract, translate and summarise text inside images, signs, menus and documents.",
      "f4.t": "Image & chart analysis",
      "f4.d": "Explore charts, tables, code and screenshots and get clear, precise explanations.",
      "f5.t": "Real privacy",
      "f5.d": "The AI service key stays on the server, your quota is counted transparently and receipts are visible only to admins.",
      "f6.t": "With you everywhere",
      "f6.d": "On Linux and Windows desktop, Android and any modern browser; one account with a synced quota.",
      "pricing.eyebrow": "Pricing",
      "pricing.title": "Simple, transparent, fair",
      "pricing.lead": "Start free, then upgrade whenever you like with card-to-card payment approved by an admin.",
      "pricing.popular": "Most popular",
      "pricing.perMonth": "per month",
      "pricing.perWeek": "per week",
      "pricing.choose": "Choose & pay",
      "pricing.start": "Start free",
      "pricing.loading": "Loading plans…",
      "pricing.note": "Payments are card-to-card; once you upload your receipt, an admin reviews it and activates your plan.",
      "pricing.cta.login": "Sign in to purchase",
      "how.eyebrow": "Three steps",
      "how.title": "How do you start?",
      "s1.t": "Create an account",
      "s1.d": "Sign up in seconds and get 2 free searches every week.",
      "s2.t": "Pick a plan",
      "s2.d": "Choose Plus or Pro and transfer the amount card-to-card to the announced card.",
      "s3.t": "Send your receipt",
      "s3.d": "Upload the receipt photo and transfer date so an admin can review it.",
      "s4.t": "Instant activation",
      "s4.d": "As soon as the admin approves, your plan and quota are activated immediately.",
      "faq.eyebrow": "FAQ",
      "faq.title": "Everything you need to know",
      "q1.q": "What does the free plan include?",
      "q1.a": "A free account gets 2 smart searches per week, including image analysis, OCR, translation and answers in 42 languages. The free limit resets every Monday.",
      "q2.q": "How does payment work?",
      "q2.a": "After choosing Plus or Pro, you'll see the card number, holder name and bank. Transfer the amount card-to-card, then submit the receipt photo, transfer date and tracking code. An admin reviews the receipt and activates your plan on approval.",
      "q3.q": "What if my receipt is rejected?",
      "q3.a": "You'll see the reason and can upload a corrected receipt. Your existing plan stays untouched until approval.",
      "q4.q": "Can I use my own AI key without an account?",
      "q4.a": "Yes. The desktop app has a \"personal key\" mode where your key is stored only on your device. \"Chashm account\" mode keeps the key on the server and manages quota and payments.",
      "q5.q": "Which devices are supported?",
      "q5.a": "Linux desktop (Hyprland / Omarchy), Windows, Android and any modern browser via the web. One account works across all of them.",
      "cta.title": "See the world in a glance, right now",
      "cta.lead": "Sign-up is free and your first 2 searches this week are ready.",
      "cta.btn": "Create a free account",
      "footer.tag": "Chashm; an open-source intelligent vision assistant supporting 42 languages.",
      "footer.docs": "Docs & source",
      "footer.payment": "Card-to-card payment with admin approval",
      "footer.rights": "All rights reserved.",

      "auth.loginTitle": "Welcome back",
      "auth.loginLead": "Sign in to access your dashboard and quota.",
      "auth.registerTitle": "Create your Chashm account",
      "auth.registerLead": "Start free and get 2 searches every week.",
      "auth.tabLogin": "Sign in",
      "auth.tabRegister": "Sign up",
      "auth.identifier": "Username or email",
      "auth.identifierPh": "e.g. ali or ali@example.com",
      "auth.usernamePh": "Letters, digits, dot, dash (3–32)",
      "auth.emailPh": "name@example.com",
      "auth.passwordPh": "At least 8 chars, with upper/lowercase letters and a digit",
      "auth.passwordPh2": "Repeat password",
      "auth.remember": "Remember me",
      "auth.loginBtn": "Sign in",
      "auth.registerBtn": "Create account",
      "auth.toRegister": "No account? Sign up",
      "auth.toLogin": "Have an account? Sign in",
      "auth.emailOptional": "Recommended for account recovery",
      "auth.pwHint": "At least 8 characters with uppercase/lowercase letters and a digit",
      "auth.loginOk": "Welcome back!",
      "auth.registerOk": "Your account is ready. Welcome!",
      "auth.agree": "By signing up you accept the fair-use and privacy policy.",
      "auth.needFields": "Enter your username and password.",
      "auth.passwordMismatch": "The two passwords do not match.",
      "auth.showPw": "Show password",
      "auth.backHome": "Back to home",
      "auth.err.password_length": "Password must be between 8 and 128 characters.",
      "auth.err.password_weak": "Password must contain an uppercase letter, a lowercase letter, and a digit.",
      "auth.totpHint": "If two-factor authentication is enabled, enter the 6-digit code.",
      "auth.err.totp_required": "A two-factor authentication code is required.",
      "auth.err.totp_invalid": "The two-factor authentication code is invalid.",
      "auth.err.totp_setup_required": "Start two-factor setup first.",
      "auth.err.totp_already_enabled": "Two-factor authentication is already enabled.",
      "auth.err.totp_not_enabled": "Two-factor authentication is not enabled.",
      "auth.err.rate_limited": "Too many requests in a short time. Please wait and try again.",
      "auth.err.username_invalid": "Username must be 3–32 characters: Latin letters, digits, dot, dash or underscore.",
      "auth.err.email_invalid": "Please enter a valid email address.",
      "auth.err.username_taken": "This username is already taken.",
      "auth.err.email_taken": "This email is already registered.",
      "auth.err.invalid_credentials": "Incorrect username/email or password.",
      "auth.err.too_many_attempts": "Too many failed attempts. Please wait a few minutes and try again.",
      "auth.err.account_disabled": "This account has been disabled. Contact support.",

      "app.nav.dashboard": "Dashboard",
      "app.nav.lens": "My Lens",
      "app.nav.plans": "Plans",
      "app.nav.payments": "Payments",
      "app.nav.security": "Security",
      "app.nav.home": "Home",
      "app.top.dashboard": "Dashboard",
      "app.top.dashboardSub": "Your account and quota at a glance",
      "app.top.lens": "My Lens",
      "app.top.lensSub": "Analyse an image or ask anything",
      "app.top.plans": "Plans & upgrade",
      "app.top.plansSub": "Pick a plan and pay",
      "app.top.payments": "My payments",
      "app.top.paymentsSub": "Order history and receipt review status",
      "app.top.security": "Account security",
      "app.top.securitySub": "Password and active devices",

      "dash.hello": "Hello {name} 👋",
      "dash.sub": "What shall we look at today?",
      "dash.newSearch": "New search with Chashm",
      "dash.upgrade": "Upgrade plan",
      "dash.manage": "Manage payments",
      "dash.quotaTitle": "Search quota",
      "dash.plan": "Current plan",
      "dash.used": "Used",
      "dash.remaining": "Remaining",
      "dash.periodEnd": "Current period ends",
      "dash.expires": "Plan expires",
      "dash.ringOf": "of {n}",
      "dash.searchLeft": "searches left",
      "dash.usedOf": "used",
      "dash.lowQuota": "Your quota is running low. Upgrade to keep going without interruption.",
      "dash.zeroQuota": "Your quota is finished. Upgrade your plan to continue.",
      "dash.recentPayments": "Recent payments",
      "dash.noPayments": "No payments yet. Start from the Plans section.",
      "dash.tips": "Chashm tips",
      "dash.tip1": "Paste (Ctrl+V) or drop an image into the composer for a quick analysis.",
      "dash.tip2": "For sharper answers write: \"Summarise this table and explain its columns\".",
      "dash.tip3": "You can copy answers or save them as a Markdown file.",
      "dash.tip4": "Payments waiting for review are usually approved in under 30 minutes.",
      "dash.history": "Order history",
      "dash.viewAll": "View all",

      "lens.title": "Chashm workspace",
      "lens.sub": "Send an image or ask a question; Chashm does the rest.",
      "lens.placeholder": "Write your question… e.g. \"Summarise this receipt\" or \"Explain this error\"",
      "lens.attach": "Add image",
      "lens.removeImage": "Remove image",
      "lens.send": "Send",
      "lens.newChat": "New chat",
      "lens.you": "You",
      "lens.ai": "Chashm",
      "lens.copy": "Copy answer",
      "lens.save": "Save answer",
      "lens.regenerate": "Regenerate",
      "lens.analyze": "Analyse",
      "lens.translate": "Translate",
      "lens.extract": "Extract text",
      "lens.explain": "Explain simply",
      "lens.emptyTitle": "What shall we look at?",
      "lens.emptySub": "Upload a screenshot, receipt photo, chart or any image — or just type.",
      "lens.quotaLeft": "{n} searches left",
      "lens.needInput": "Please send a message or an image.",
      "lens.imageOnly": "Analyse this image and explain the important points simply.",
      "lens.copyOk": "Answer copied.",
      "lens.saveOk": "Answer file saved.",
      "lens.error": "Could not send the message: {msg}",
      "lens.quotaTitle": "Search quota finished",
      "lens.quotaBody": "Choose a Plus or Pro plan to continue. Your plan activates as soon as an admin approves the payment.",
      "lens.seePlans": "See plans",
      "lens.tooBig": "Image size must be 5 MB or less.",
      "lens.badType": "Only JPG, PNG or WebP images are supported.",
      "lens.imageLimit": "You can attach at most 2 images.",
      "lens.thinking": "Chashm is looking…",
      "lens.plan": "{plan} plan",
      "lens.privacy": "Your image is only sent to the AI service to answer this request and is not stored on the Chashm server.",
      "lens.stopped": "Response stopped.",
      "lens.pasteHint": "Ctrl+V to paste an image · Enter to send",
      "lens.quickTitle": "Quick prompts",
      "lens.autoLang": "Auto (match message)",
      "lens.stop": "Stop",
      "lens.emptyAnswer": "No answer was received. Please try again.",
      "lens.prompt.analyze": "Analyse this image thoroughly and explain the key points simply.",
      "lens.prompt.translate": "Extract the text in this image and translate it into the language selected above.",
      "lens.prompt.extract": "Extract the text in the image accurately, preserving its structure.",
      "lens.prompt.explain": "Explain this image very simply, step by step.",
      "dash.periodLabel": "Quota period",
      "dash.renew": "Renew plan",
      "pricing.amountFmt": "{n} Toman",
      "pricing.unitFree": "Free forever",
      "pricing.none": "No plans to show.",
      "pricing.quotaUnit": "searches",
      "pricing.freeSub": "2 smart searches per week",
      "plans.start": "Start free",
      "plans.renew": "Renew plan",
      "pay.orderNo": "Order #{id}",
      "app.nav.menu": "Menu",

      "plans.title": "Upgrade your plan",
      "plans.sub": "Pick the plan you want; payment is card-to-card and approved by an admin.",
      "plans.current": "Your current plan",
      "plans.choose": "Choose & pay",
      "plans.freeNow": "Current plan",
      "plans.unavailable": "Inactive",
      "plans.confirmTitle": "Create payment order",
      "plans.confirmBody": "An order for the \"{plan}\" plan ({amount} Toman) will be created. Card details and the receipt upload form appear next.",
      "plans.confirmBtn": "Create order",
      "plans.created": "Order created. Transfer the amount card-to-card and upload your receipt.",
      "plans.notConfigured": "The administrator hasn't configured the bank card yet. Please try again a little later.",
      "plans.paymentHistory": "My orders",
      "plans.freeFeatures": "Free features",

      "pay.infoTitle": "Card-to-card payment details",
      "pay.refCode": "Order reference",
      "pay.payable": "Amount to pay",
      "pay.transferTo": "Transfer the amount to the card below",
      "pay.holder": "Card holder",
      "pay.bank": "Bank",
      "pay.copyCard": "Copy card number",
      "pay.cardCopied": "Card number copied.",
      "pay.amountCopied": "Amount copied.",
      "pay.instructions": "Payment instructions",
      "pay.uploadTitle": "Submit payment receipt",
      "pay.uploadHint": "Drop the receipt image here or click to choose",
      "pay.uploadTypes": "JPG, PNG or WebP — up to 8 MB",
      "pay.transferDate": "Transfer date",
      "pay.tracking": "Tracking / reference code",
      "pay.trackingPh": "Optional — e.g. 123456789",
      "pay.note": "Note for the admin",
      "pay.notePh": "Optional — e.g. paid from the card in the name of …",
      "pay.submit": "Submit receipt for review",
      "pay.submitting": "Submitting…",
      "pay.needReceipt": "Please choose a receipt image.",
      "pay.needDate": "Please enter the transfer date.",
      "pay.needTransfer": "Please add a receipt image and the transfer date.",
      "pay.submitted": "Your receipt was submitted and is awaiting admin approval.",
      "pay.waitingTitle": "Awaiting admin approval",
      "pay.waitingBody": "We received your receipt. As soon as the admin approves it, the \"{plan}\" plan activates automatically and this page refreshes.",
      "pay.refresh": "Check status",
      "pay.rejectedTitle": "Your receipt was rejected",
      "pay.rejectedBody": "Please read the reason and upload a corrected receipt.",
      "pay.approvedTitle": "Your plan is active 🎉",
      "pay.approvedBody": "Your payment was approved and the \"{plan}\" plan is active. Head to My Lens to start using it.",
      "pay.cancelledTitle": "Order cancelled",
      "pay.cancelledBody": "This order has been cancelled. You can create a new order.",
      "pay.pendingReceiptBody": "To complete this order, transfer the amount to the card below and upload the receipt photo.",
      "pay.cancel": "Cancel order",
      "pay.cancelConfirm": "Are you sure you want to cancel this order?",
      "pay.cancelledToast": "Order cancelled.",
      "pay.resubmit": "Submit a new receipt",
      "pay.timeline": "Order timeline",
      "pay.event.pending_receipt": "Order created — awaiting receipt",
      "pay.event.pending_review": "Receipt submitted — awaiting admin review",
      "pay.event.approved": "Approved and plan activated",
      "pay.event.rejected": "Receipt rejected",
      "pay.event.cancelled": "Order cancelled",
      "pay.byUser": "by you",
      "pay.byAdmin": "by admin",
      "pay.adminNote": "Admin message",
      "pay.userNote": "Your note",
      "pay.transferDateLabel": "Transfer date",
      "pay.trackingLabel": "Tracking code",
      "pay.receiptLabel": "Receipt image",
      "pay.viewReceipt": "View receipt",
      "pay.noPayments": "You have no orders yet.",
      "pay.details": "Order details",
      "pay.updated": "Last update",
      "pay.createdAt": "Created",
      "pay.fetchError": "Could not load the order.",
      "pay.err.receipt_missing": "No receipt image was selected.",
      "pay.err.receipt_too_large": "The receipt image is larger than 8 MB.",
      "pay.err.receipt_type_invalid": "Receipt must be a JPG, PNG or WebP image.",
      "pay.err.receipt_invalid": "The selected file is not a valid image.",
      "pay.err.transfer_date_invalid": "The transfer date is invalid.",
      "pay.err.receipt_locked": "This receipt is being reviewed and cannot be changed.",
      "pay.err.invalid_payment_status": "This action is not allowed in the order's current state.",
      "pay.err.payment_not_configured": "Card details have not been configured by the admin yet.",
      "pay.err.too_many_pending_payments": "You already have 3 open orders. Complete or cancel one first.",
      "pay.err.plan_inactive": "This plan is not available right now.",
      "pay.err.plan_not_purchasable": "This plan cannot be purchased.",
      "pay.err.plan_invalid": "The selected plan is not valid.",

      "sec.title": "Account security",
      "sec.sub": "Manage your password and active sessions.",
      "sec.profile": "Account profile",
      "sec.joined": "Joined",
      "sec.lastLogin": "Last sign-in",
      "sec.role": "Role",
      "sec.roleUser": "User",
      "sec.roleAdmin": "Administrator",
      "sec.changePw": "Change password",
      "sec.currentPw": "Current password",
      "sec.newPw": "New password",
      "sec.confirmPw": "Repeat new password",
      "sec.changePwBtn": "Change password",
      "sec.pwChanged": "Password changed and other devices were signed out.",
      "sec.pwMismatch": "The new password and its confirmation do not match.",
      "sec.err.current_password_wrong": "Your current password is incorrect.",
      "sec.err.password_same": "The new password must differ from the current one.",
      "sec.sessions": "Active devices & sessions",
      "sec.logoutAll": "Sign out all devices",
      "sec.logoutAllDone": "All devices were signed out.",
      "sec.logoutAllConfirm": "This will sign out every active session, including this one. Continue?",
      "sec.usage": "Usage history",
      "sec.usageSub": "Your recent searches and token usage events.",
      "sec.exportCsv": "Export CSV",
      "sec.usageEmpty": "No usage recorded yet.",
      "sec.usageOk": "OK",
      "sec.usageRefunded": "Refunded",
      "sec.usageModel": "Model",
      "sec.usagePeriod": "Period",
      "sec.usageSummary": "{ok} ok · {refunded} refunded",
      "sec.2fa": "Two-factor authentication",
      "sec.2faSub": "Protect sign-in with a 6-digit authenticator app code (Google Authenticator, etc.).",
      "sec.2faStatusOn": "Enabled",
      "sec.2faStatusOff": "Disabled",
      "sec.2faSetup": "Set up 2FA",
      "sec.2faEnable": "Enable",
      "sec.2faDisable": "Disable",
      "sec.2faCode": "6-digit code",
      "sec.2faCodePh": "123456",
      "sec.2faPassword": "Current password (for confirmation)",
      "sec.2faSecret": "Backup key (manual entry)",
      "sec.2faUri": "otpauth link",
      "sec.2faScan": "Add this key to your authenticator app, then enter the 6-digit code.",
      "sec.2faEnabled": "Two-factor authentication is enabled.",
      "sec.2faDisabled": "Two-factor authentication is disabled.",
      "sec.2faNeedPassword": "Enter your current password.",
      "sec.sessionCurrent": "This device",
      "sec.sessionRevoke": "Sign out",
      "sec.sessionRevoked": "Session signed out.",
      "sec.sessionCreated": "Started",
      "sec.sessionSeen": "Last active",
      "sec.sessionExpires": "Expires",
      "sec.sessionKindWeb": "Browser",
      "sec.sessionKindNative": "App",
      "sec.noSessions": "No active sessions found.",
      "sec.revokeSelfWarn": "Signing out this session will sign you out of your account.",
      "sec.err.session_not_found": "Session not found.",

      "admin.title": "Chashm admin panel",
      "admin.badge": "Admin",
      "admin.nav.overview": "Overview",
      "admin.nav.payments": "Payments",
      "admin.nav.users": "Users",
      "admin.nav.plans": "Plans",
      "admin.nav.settings": "Settings",
      "admin.nav.audit": "Audit log",
      "admin.top.overview": "Overview",
      "admin.top.overviewSub": "System stats and health",
      "admin.top.payments": "Review payments",
      "admin.top.paymentsSub": "Approve or reject card-to-card receipts",
      "admin.top.users": "Manage users",
      "admin.top.usersSub": "Plans, extensions and account status",
      "admin.top.plans": "Manage plans",
      "admin.top.plansSub": "Price, quota and features of each plan",
      "admin.top.settings": "System settings",
      "admin.top.settingsSub": "Bank card, AI service and contact details",
      "admin.top.audit": "Audit log",
      "admin.top.auditSub": "All administrative and user events",
      "admin.deniedTitle": "Access restricted",
      "admin.deniedBody": "This area is available to administrators only.",
      "admin.backApp": "Back to dashboard",
      "admin.backSite": "Home page",
      "admin.st.users": "Total users",
      "admin.st.paid": "Paying users",
      "admin.st.pending": "Awaiting review",
      "admin.st.revenue": "Approved revenue",
      "admin.st.searchesToday": "Searches today",
      "admin.st.searchesWeek": "Searches this week",
      "admin.st.newWeek": "New users (7 days)",
      "admin.st.toman": "Toman",
      "admin.warnPayment": "Bank card details are incomplete; users cannot create new orders.",
      "admin.warnUpstream": "The AI service (key, URL or model) is not configured yet; answers won't work.",
      "admin.goSettings": "Go to settings",
      "admin.pendingQueue": "Receipts waiting for review",
      "admin.noPending": "No receipts waiting for review. 🎉",
      "admin.recentAudit": "Recent activity",
      "admin.searchPayments": "Search by reference, username or email…",
      "admin.searchUsers": "Search users…",
      "admin.th.id": "ID",
      "admin.th.user": "User",
      "admin.th.plan": "Plan",
      "admin.th.amount": "Amount",
      "admin.th.ref": "Reference",
      "admin.th.status": "Status",
      "admin.th.transfer": "Transfer date",
      "admin.th.created": "Created",
      "admin.th.role": "Role",
      "admin.th.expires": "Expires",
      "admin.th.quota": "Quota",
      "admin.th.disabled": "Status",
      "admin.th.action": "Actions",
      "admin.noPayments": "No payments match this filter.",
      "admin.noUsers": "No users found.",
      "admin.review": "Review receipt",
      "admin.reviewTitle": "Review payment #{id}",
      "admin.approve": "Approve & activate plan",
      "admin.reject": "Reject receipt",
      "admin.approveNote": "Approval note (optional)",
      "admin.approveNotePh": "e.g. Receipt verified and approved",
      "admin.rejectNote": "Reason for rejection (required)",
      "admin.rejectNotePh": "e.g. The transferred amount does not match the order",
      "admin.approved": "Payment approved and the user's plan is now active.",
      "admin.rejected": "Receipt rejected and the user has been notified.",
      "admin.alreadyApproved": "This payment was already approved.",
      "admin.rejectNeedNote": "Please write a rejection reason (at least 3 characters).",
      "admin.receiptLoading": "Loading receipt image…",
      "admin.receiptMissing": "No receipt was uploaded for this payment.",
      "admin.receiptError": "Could not load the receipt image.",
      "admin.receiptZoom": "Click to enlarge",
      "admin.paymentInfo": "Payment details",
      "admin.userInfo": "User details",
      "admin.orderInfo": "Order details",
      "admin.cardSnapshot": "Destination card at order time",
      "admin.userPlanNow": "User's current plan",
      "admin.quickApprove": "Approve",
      "admin.quickReview": "Review",
      "admin.usersDetail": "Manage user",
      "admin.editUser": "Edit user {name}",
      "admin.planSelect": "Plan",
      "admin.planFree": "Free",
      "admin.planPlus": "Plus",
      "admin.planPro": "Pro",
      "admin.extendDays": "Extend (days)",
      "admin.extendHint": "Paid plans only; added to the current expiry date.",
      "admin.disabledLabel": "Disable this account",
      "admin.noteLabel": "Internal note (recorded in audit log)",
      "admin.saveUser": "Save changes",
      "admin.userSaved": "User changes saved.",
      "admin.selfEditWarn": "For safety you cannot change your own plan or account status here.",
      "admin.cannotModifySelf": "You cannot change your own plan or account status.",
      "admin.lastAdmin": "The last active administrator cannot be disabled.",
      "admin.extendInvalid": "Extension days must be between 1 and 3650.",
      "admin.extendNeedPaid": "Extension is only available for paid plans.",
      "admin.nothingToUpdate": "There are no changes to save.",
      "admin.planUpdated": "Plan \"{name}\" saved.",
      "admin.planFeaturesFa": "Features (Persian) — one per line",
      "admin.planFeaturesEn": "Features (English) — one per line",
      "admin.planNameFa": "Persian name",
      "admin.planNameEn": "English name",
      "admin.planPrice": "Price (Toman)",
      "admin.planQuota": "Search quota",
      "admin.planPeriod": "Quota period",
      "admin.periodWeek": "Weekly",
      "admin.periodMonth": "Monthly",
      "admin.planDuration": "Plan duration (days)",
      "admin.planSort": "Display order",
      "admin.planActive": "Active (visible and purchasable)",
      "admin.planFreeNote": "The free plan must cost 0 and never expires; its quota is editable.",
      "admin.savePlan": "Save plan",
      "admin.settingsPayment": "Card-to-card payments",
      "admin.settingsPaymentSub": "This is shown to users on the payment page.",
      "admin.cardNumber": "Card number (16 digits)",
      "admin.cardNumberPh": "6037-9977-1234-5678",
      "admin.cardHolder": "Card holder name",
      "admin.bankName": "Bank name",
      "admin.paymentNoteFa": "Payment instructions (Persian)",
      "admin.paymentNoteEn": "Payment instructions (English)",
      "admin.supportContact": "Support contact",
      "admin.supportPh": "e.g. @chashm_support or an email",
      "admin.siteName": "Site name",
      "admin.settingsUpstream": "AI service",
      "admin.settingsUpstreamSub": "OpenAI-compatible service (chat completions). The key stays on the server only.",
      "admin.upstreamBase": "Base URL",
      "admin.upstreamBasePh": "https://api.example.com/v1",
      "admin.upstreamModel": "Default model (fallback)",
      "admin.upstreamModelFree": "Free plan model",
      "admin.upstreamModelPlus": "Plus plan model",
      "admin.upstreamModelFreePh": "Empty = default model",
      "admin.upstreamModelPlusPh": "Empty = default model",
      "admin.upstreamModelPro": "Pro model",
      "admin.upstreamModelProPh": "Empty = same as default model",
      "admin.upstreamMaxTokens": "Max output tokens",
      "admin.upstreamMaxTokensHint": "Lower = lower cost/shorter answers (64–8192).",
      "admin.upstreamHistory": "History messages sent",
      "admin.upstreamHistoryHint": "Lower = lower token usage (2–64 non-system messages).",
      "admin.fetchModels": "Fetch models",
      "admin.testConnection": "Test connection",
      "admin.modelsFetched": "Fetched {n} models.",
      "admin.modelsEmpty": "No models were returned by the service.",
      "admin.testOk": "Connection OK ({ms} ms).",
      "admin.testFail": "Connection failed.",
      "admin.exportUsers": "Export users (CSV)",
      "admin.exportPayments": "Export payments (CSV)",
      "admin.resetPassword": "Reset password",
      "admin.resetPasswordConfirm": "This will reset the user's password and sign out all their sessions. Continue?",
      "admin.resetPasswordDone": "Password reset.",
      "admin.tempPassword": "Temporary password (shown once)",
      "admin.copyTempPassword": "Copy temp password",
      "admin.err.upstream_not_configured": "Save the AI service URL and API key first.",
      "admin.err.upstream_error": "Could not reach the AI service.",
      "admin.upstreamKey": "API key",
      "admin.upstreamKeyPh": "Enter a new key to replace the current one",
      "admin.upstreamKeyKeep": "The current key is kept; enter a new one to replace it.",
      "admin.upstreamKeyNotSet": "No key is configured yet.",
      "admin.upstreamKeyEnv": "The key comes from the environment (CHASHM_UPSTREAM_API_KEY) and cannot be changed here.",
      "admin.upstreamKeyDb": "The key is stored in the database.",
      "admin.clearKey": "Remove stored key",
      "admin.clearKeyConfirm": "Remove the key stored in the database?",
      "admin.envOverride": "This value comes from an environment variable and cannot be changed here.",
      "admin.env.model_free": "This value comes from CHASHM_UPSTREAM_MODEL_FREE env var.",
      "admin.env.model_plus": "This value comes from CHASHM_UPSTREAM_MODEL_PLUS env var.",
      "admin.saveSettings": "Save settings",
      "admin.settingsSaved": "Settings saved.",
      "admin.savePayment": "Save payment details",
      "admin.saveUpstream": "Save AI settings",
      "admin.cardSaved": "Card details saved.",
      "admin.upstreamSaved": "AI settings saved.",
      "admin.configOk": "Fully configured",
      "admin.configMissing": "Incomplete configuration",
      "admin.auditTime": "Time",
      "admin.auditActor": "Actor",
      "admin.auditAction": "Event",
      "admin.auditTarget": "Target",
      "admin.auditDetail": "Details",
      "admin.auditIp": "IP",
      "admin.auditEmpty": "No events recorded yet.",
      "admin.event.payment.approved": "Payment approved",
      "admin.event.payment.rejected": "Payment rejected",
      "admin.event.payment.created": "Order created",
      "admin.event.payment.receipt_submitted": "Receipt submitted",
      "admin.event.payment.cancelled": "Order cancelled",
      "admin.event.user.register": "User registered",
      "admin.event.user.updated": "User updated",
      "admin.event.plan.updated": "Plan updated",
      "admin.event.settings.updated": "Settings updated",
      "admin.event.auth.password_changed": "Password changed",
      "admin.event.auth.session_revoked": "Session signed out",
      "admin.event.auth.login": "Sign-in",
      "admin.event.auth.logout": "Sign-out",
      "admin.event.auth.logout_all": "Signed out all devices",
      "admin.event.auth.2fa_setup": "2FA setup started",
      "admin.event.auth.2fa_enabled": "2FA enabled",
      "admin.event.auth.2fa_disabled": "2FA disabled",
      "admin.event.admin.created": "Admin created",
      "admin.event.admin.password_reset": "Password reset by admin",
      "admin.err.admin_required": "Administrator access is required.",
      "admin.err.cannot_modify_self": "You cannot change your own plan or account status.",
      "admin.err.note_required": "A rejection reason is required (3–500 characters).",
      "admin.err.card_number_invalid": "Card number must contain exactly 16 digits.",
      "admin.err.setting_invalid": "One of the settings values is invalid.",
      "admin.err.plan_invalid": "Plan values are invalid.",
      "admin.err.user_not_found": "User not found.",
      "admin.err.payment_not_found": "Payment not found.",
      "admin.err.last_admin": "The last active administrator cannot be disabled.",
      "admin.err.extend_days_invalid": "Extension days are invalid.",
      "admin.err.invalid_payment_status": "This action is not allowed in the payment's current state.",
      "admin.err.receipt_missing": "This payment has no receipt to review.",
      "admin.filter.all": "All",
    },
  };

  /* ------------------------------------------------------------------ state */
  const LS_LANG = "chashm_lang";
  function detectLang() {
    try {
      const saved = localStorage.getItem(LS_LANG);
      if (saved === "fa" || saved === "en") return saved;
    } catch (e) { /* ignore */ }
    const nav = (navigator.language || "fa").toLowerCase();
    return nav.startsWith("fa") ? "fa" : (nav.startsWith("en") ? "en" : "fa");
  }

  const state = {
    lang: detectLang(),
    csrf: "",
    user: null,
    isAdmin: false,
  };

  function locale() { return state.lang === "fa" ? "fa-IR" : "en-US"; }

  function t(key, vars) {
    const table = I18N[state.lang] || I18N.fa;
    let text = table[key];
    if (text === undefined) text = I18N.fa[key];
    if (text === undefined) text = key;
    if (vars) {
      text = String(text).replace(/\{(\w+)\}/g, (m, k) => (vars[k] !== undefined && vars[k] !== null ? String(vars[k]) : m));
    }
    return text;
  }

  function escapeHtml(value) {
    return String(value === undefined || value === null ? "" : value)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  function applyI18n(root) {
    const scope = root || document;
    scope.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.getAttribute("data-i18n")); });
    scope.querySelectorAll("[data-i18n-html]").forEach((el) => { el.innerHTML = t(el.getAttribute("data-i18n-html")); });
    scope.querySelectorAll("[data-i18n-placeholder]").forEach((el) => { el.setAttribute("placeholder", t(el.getAttribute("data-i18n-placeholder"))); });
    scope.querySelectorAll("[data-i18n-title]").forEach((el) => { el.setAttribute("title", t(el.getAttribute("data-i18n-title"))); });
    scope.querySelectorAll("[data-i18n-aria-label]").forEach((el) => { el.setAttribute("aria-label", t(el.getAttribute("data-i18n-aria-label"))); });
    document.title = t("meta.title");
  }

  function applyDir() {
    const html = document.documentElement;
    html.lang = state.lang;
    html.dir = state.lang === "fa" ? "rtl" : "ltr";
    document.querySelectorAll("[data-lang-toggle]").forEach((btn) => {
      const label = btn.querySelector("[data-lang-label]");
      if (label) label.textContent = t("common.langName");
      else btn.textContent = t("common.langName");
    });
    document.querySelectorAll("[data-plan-name]").forEach((el) => {
      const id = el.getAttribute("data-plan-name");
      el.textContent = t("common.plan." + id);
    });
  }

  function setLang(lang) {
    if (lang !== "fa" && lang !== "en") return;
    state.lang = lang;
    try { localStorage.setItem(LS_LANG, lang); } catch (e) { /* ignore */ }
    applyDir();
    applyI18n(document);
    document.dispatchEvent(new CustomEvent("chashm:lang", { detail: { lang } }));
  }

  function toggleLang() { setLang(state.lang === "fa" ? "en" : "fa"); }

  function hydrateIcons(root) {
    (root || document).querySelectorAll("[data-icon]").forEach((el) => {
      if (el.getAttribute("data-icon-done") === "1") return;
      const name = el.getAttribute("data-icon");
      el.innerHTML = icon(name);
      el.setAttribute("data-icon-done", "1");
      el.classList.add("icon-host");
    });
  }

  /* -------------------------------------------------------------- formatting */
  function formatNumber(n) {
    const value = Number(n) || 0;
    try { return new Intl.NumberFormat(locale()).format(value); } catch (e) { return String(value); }
  }

  function formatPrice(n) {
    return t("pricing.amountFmt", { n: formatNumber(n) }) !== "pricing.amountFmt"
      ? t("pricing.amountFmt", { n: formatNumber(n) })
      : formatNumber(n);
  }

  function fmtDateTime(isoValue) {
    if (!isoValue) return "—";
    const d = new Date(isoValue);
    if (isNaN(d.getTime())) return "—";
    try {
      return new Intl.DateTimeFormat(locale(), state.lang === "fa"
        ? { calendar: "persian", year: "numeric", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }
        : { year: "numeric", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }
      ).format(d);
    } catch (e) { return d.toLocaleString(); }
  }

  function fmtDate(isoValue) {
    if (!isoValue) return "—";
    const d = isoValue.length <= 10 ? new Date(isoValue + "T00:00:00") : new Date(isoValue);
    if (isNaN(d.getTime())) return String(isoValue);
    try {
      return new Intl.DateTimeFormat(locale(), state.lang === "fa"
        ? { calendar: "persian", year: "numeric", month: "long", day: "numeric" }
        : { year: "numeric", month: "long", day: "numeric" }
      ).format(d);
    } catch (e) { return d.toLocaleDateString(); }
  }

  function fmtRelative(isoValue) {
    if (!isoValue) return "—";
    const d = new Date(isoValue);
    if (isNaN(d.getTime())) return "—";
    const diff = (Date.now() - d.getTime()) / 1000;
    const rtf = (() => { try { return new Intl.RelativeTimeFormat(locale(), { numeric: "auto" }); } catch (e) { return null; } })();
    if (!rtf) return fmtDateTime(isoValue);
    const abs = Math.abs(diff);
    if (abs < 60) return rtf.format(-Math.round(diff), "second");
    if (abs < 3600) return rtf.format(-Math.round(diff / 60), "minute");
    if (abs < 86400) return rtf.format(-Math.round(diff / 3600), "hour");
    if (abs < 86400 * 30) return rtf.format(-Math.round(diff / 86400), "day");
    return fmtDate(isoValue);
  }

  function todayIso() {
    const d = new Date();
    const p = (x) => String(x).padStart(2, "0");
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
  }

  function planName(planId) {
    return t("common.plan." + planId);
  }

  function statusInfo(status) {
    const map = {
      pending_receipt: { cls: "badge-warn", icon: "clock" },
      pending_review: { cls: "badge-info", icon: "clock" },
      approved: { cls: "badge-ok", icon: "check" },
      rejected: { cls: "badge-danger", icon: "x" },
      cancelled: { cls: "badge", icon: "ban" },
    };
    return map[status] || { cls: "badge", icon: "info" };
  }

  function statusBadge(status) {
    const info = statusInfo(status);
    return `<span class="badge ${info.cls}">${icon(info.icon)}${escapeHtml(t("status." + status))}</span>`;
  }

  function errText(err) {
    if (!err) return t("common.unknownError");
    const code = err.code || "";
    const mapKey = "pay.err." + code;
    const adminKey = "admin.err." + code;
    const authKey = "auth.err." + code;
    const table = I18N[state.lang] || I18N.fa;
    const faTable = I18N.fa;
    if (table[mapKey] !== undefined) return t(mapKey);
    if (table[adminKey] !== undefined) return t(adminKey);
    if (table[authKey] !== undefined) return t(authKey);
    if (faTable[mapKey] !== undefined) return t(mapKey);
    if (faTable[adminKey] !== undefined) return t(adminKey);
    if (faTable[authKey] !== undefined) return t(authKey);
    if (code === "not_authenticated" || code === "session_expired") return t("common.sessionExpired");
    return (err && err.message) || t("common.unknownError");
  }

  /* -------------------------------------------------------------------- api */
  async function parseError(res) {
    let data = null;
    try { data = await res.json(); } catch (e) { data = null; }
    const err = new Error((data && (data.error || data.message)) || ("HTTP " + res.status));
    err.status = res.status;
    err.code = (data && data.code) || "http_" + res.status;
    err.data = data || {};
    return err;
  }

  async function api(path, opts) {
    const options = opts || {};
    const method = (options.method || "GET").toUpperCase();
    const headers = Object.assign({ "Accept": "application/json" }, options.headers || {});
    const init = { method, headers, credentials: "same-origin" };
    if (options.form) {
      init.body = options.form;
    } else if (options.body !== undefined) {
      headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(options.body);
    }
    if (method !== "GET" && method !== "HEAD" && state.csrf) headers["X-CSRF-Token"] = state.csrf;
    let res;
    try {
      res = await fetch(path, init);
    } catch (e) {
      const err = new Error(t("common.networkError"));
      err.code = "network_error";
      err.status = 0;
      throw err;
    }
    if (!res.ok) {
      const err = await parseError(res);
      if (res.status === 401 && options.redirectOn401 !== false) {
        state.user = null; state.isAdmin = false; state.csrf = "";
        // Panel pages are client-only; never bounce them to the public landing page.
        const p = location.pathname || "/";
        if (p !== "/" && p !== "/app" && p !== "/admin") {
          location.href = "/?next=" + encodeURIComponent(location.pathname + location.hash);
        } else if (p === "/admin") {
          location.href = "/app";
        }
        // On /app we let the app show its own auth flow.
      }
      throw err;
    }
    if (options.raw) return res;
    if (res.status === 204) return null;
    try { return await res.json(); } catch (e) { return null; }
  }

  function handleAuthError(err, fallbackMsg) {
    if (err && err.status === 401) return;
    toast(errText(err) || fallbackMsg || t("common.error"), "err");
  }

  /* ------------------------------------------------------------------ toast */
  function toast(message, type) {
    let wrap = document.querySelector(".toast-wrap");
    if (!wrap) {
      wrap = document.createElement("div");
      wrap.className = "toast-wrap";
      wrap.setAttribute("role", "status");
      document.body.appendChild(wrap);
    }
    const el = document.createElement("div");
    el.className = "toast " + (type === "err" ? "err" : "ok");
    el.innerHTML = icon(type === "err" ? "alert" : "check") + "<span>" + escapeHtml(message) + "</span>";
    wrap.appendChild(el);
    setTimeout(() => { el.style.opacity = "0"; el.style.transition = "opacity .25s"; setTimeout(() => el.remove(), 280); }, type === "err" ? 5200 : 3200);
  }

  /* ------------------------------------------------------------------ modal */
  const modalStack = [];
  function openModal(opts) {
    const o = opts || {};
    const backdrop = document.createElement("div");
    backdrop.className = "modal-backdrop";
    backdrop.innerHTML = `<div class="modal${o.wide ? " modal-wide" : ""}" role="dialog" aria-modal="true">
      <div class="modal-head"><h3>${escapeHtml(o.title || "")}</h3><button type="button" class="modal-close" aria-label="${escapeHtml(t("common.close"))}">${icon("x")}</button></div>
      <div class="modal-body"></div>
      ${o.footer === false ? "" : '<div class="modal-foot"></div>'}
    </div>`;
    const body = backdrop.querySelector(".modal-body");
    if (o.html) body.innerHTML = o.html;
    const close = () => closeModal(backdrop);
    backdrop.querySelector(".modal-close").addEventListener("click", close);
    backdrop.addEventListener("mousedown", (e) => { if (e.target === backdrop && o.dismissable !== false) close(); });
    document.body.appendChild(backdrop);
    document.body.style.overflow = "hidden";
    modalStack.push(backdrop);
    if (o.onMount) o.onMount({ root: body, modal: backdrop.querySelector(".modal"), close });
    return { backdrop, body, close, footer: backdrop.querySelector(".modal-foot") };
  }

  function closeModal(target) {
    const el = target || modalStack[modalStack.length - 1];
    if (!el) return;
    const i = modalStack.indexOf(el);
    if (i >= 0) modalStack.splice(i, 1);
    el.remove();
    if (!modalStack.length) document.body.style.overflow = "";
  }

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && modalStack.length) closeModal();
  });

  function confirmDialog(opts) {
    return new Promise((resolve) => {
      const o = opts || {};
      let resolved = false;
      const done = (value) => { if (resolved) return; resolved = true; m.close(); resolve(value); };
      const m = openModal({
        title: o.title || t("common.confirm"),
        html: `<p class="muted" style="margin:0">${escapeHtml(o.body || "")}</p>`,
        onMount: ({ footer, close }) => {
          const cancel = document.createElement("button");
          cancel.type = "button"; cancel.className = "btn btn-ghost"; cancel.textContent = t("common.cancel");
          cancel.addEventListener("click", () => done(false));
          const ok = document.createElement("button");
          ok.type = "button"; ok.className = "btn " + (o.danger ? "btn-danger" : "btn-primary"); ok.textContent = o.confirmText || t("common.confirm");
          ok.addEventListener("click", () => done(true));
          footer.append(cancel, ok);
          close.__orig = close;
        },
      });
      m.backdrop.addEventListener("mousedown", (e) => { if (e.target === m.backdrop) done(false); });
    });
  }

  /* ----------------------------------------------------------------- copy */
  async function copyText(text, okMsg) {
    const value = String(text === undefined || text === null ? "" : text);
    let ok = false;
    try {
      if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(value); ok = true; }
    } catch (e) { ok = false; }
    if (!ok) {
      try {
        const ta = document.createElement("textarea");
        ta.value = value; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0";
        document.body.appendChild(ta); ta.select(); ok = document.execCommand("copy"); ta.remove();
      } catch (e) { ok = false; }
    }
    toast(ok ? (okMsg || t("common.copied")) : t("common.error"), ok ? "ok" : "err");
    return ok;
  }

  function downloadText(filename, text, mime) {
    const blob = new Blob([text], { type: mime || "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = filename; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
  }

  /* --------------------------------------------------------------- markdown */
  function markdown(src) {
    let text = String(src || "").replace(/\r\n?/g, "\n");
    const blocks = [];
    text = text.replace(/```([\w+#.-]*)\n?([\s\S]*?)```/g, (m, lang, code) => {
      blocks.push({ lang: lang || "", code: code.replace(/\n$/, "") });
      return "\u0000PRE" + (blocks.length - 1) + "\u0000";
    });
    let safe = escapeHtml(text);
    const inline = [];
    safe = safe.replace(/`([^`\n]+)`/g, (m, code) => { inline.push(code); return "\u0000IC" + (inline.length - 1) + "\u0000"; });
    safe = safe.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
    safe = safe.replace(/(^|[\s(])(https?:\/\/[^\s<)]+)/g, '$1<a href="$2" target="_blank" rel="noopener noreferrer">$2</a>');
    safe = safe.replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>");
    safe = safe.replace(/(^|[\s(؟،.!:])\*([^*\n]+)\*/g, "$1<em>$2</em>");
    safe = safe.replace(/~~([^~\n]+)~~/g, "<del>$1</del>");

    const lines = safe.split("\n");
    const out = [];
    let list = null;
    function closeList() { if (list) { out.push("</" + list + ">"); list = null; } }
    function inlineFmt(s) {
      return s;
    }
    for (const rawLine of lines) {
      const line = rawLine.trim();
      const pre = line.match(/^\u0000PRE(\d+)\u0000$/);
      if (pre) { closeList(); out.push("\u0000PRE" + pre[1] + "\u0000"); continue; }
      if (!line) { closeList(); out.push(""); continue; }
      const h = line.match(/^(#{1,4})\s+(.*)$/);
      if (h) { closeList(); const lvl = Math.min(h[1].length + 1, 4); out.push(`<h${lvl}>${h[2]}</h${lvl}>`); continue; }
      if (/^([-*_]\s*){3,}$/.test(line)) { closeList(); out.push("<hr>"); continue; }
      const ul = line.match(/^[-*•]\s+(.*)$/);
      if (ul) { if (list !== "ul") { closeList(); out.push("<ul>"); list = "ul"; } out.push("<li>" + ul[1] + "</li>"); continue; }
      const ol = line.match(/^\d+[.)]\s+(.*)$/);
      if (ol) { if (list !== "ol") { closeList(); out.push("<ol>"); list = "ol"; } out.push("<li>" + ol[1] + "</li>"); continue; }
      const bq = line.match(/^&gt;\s?(.*)$/);
      if (bq) { closeList(); out.push("<blockquote>" + (bq[1] || " ") + "</blockquote>"); continue; }
      closeList();
      if (/^<h[1-4]>/.test(line) || /^<hr>$/.test(line) || /^<blockquote>/.test(line)) { out.push(line); continue; }
      out.push("<p>" + line + "</p>");
    }
    closeList();
    let html = out.join("\n");
    // merge consecutive list items into single list markup (handled by open/close above) and paragraphs
    html = html.replace(/<\/p>\n<p>/g, "<br>");
    html = html.replace(/<p>(\u0000PRE\d+\u0000)<\/p>/g, "$1");
    html = html.replace(/<p>(<h[1-4]>.*?<\/h[1-4]>)<\/p>/g, "$1");
    html = html.replace(/<p>(<blockquote>.*?<\/blockquote>)<\/p>/g, "$1");
    html = html.replace(/<p>(<hr>)<\/p>/g, "$1");
    html = html.replace(/\u0000PRE(\d+)\u0000/g, (m, i) => {
      const b = blocks[Number(i)];
      if (!b) return "";
      return `<pre><code${b.lang ? ' class="lang-' + escapeHtml(b.lang) + '"' : ""}>${escapeHtml(b.code)}</code></pre>`;
    });
    html = html.replace(/\u0000IC(\d+)\u0000/g, (m, i) => "<code>" + escapeHtml(inline[Number(i)] || "") + "</code>");
    return html;
  }

  function debounce(fn, ms) {
    let timer = null;
    return function () { const args = arguments; clearTimeout(timer); timer = setTimeout(() => fn.apply(this, args), ms || 300); };
  }

  /* --------------------------------------------------------------- bootstrap */
  function initCommon() {
    applyDir();
    hydrateIcons();
    applyI18n();
    document.addEventListener("click", (e) => {
      const langBtn = e.target.closest("[data-lang-toggle]");
      if (langBtn) { e.preventDefault(); toggleLang(); }
    });
    document.addEventListener("chashm:lang", () => { hydrateIcons(); });
    if ("serviceWorker" in navigator) {
      window.addEventListener("load", () => {
        navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => { /* PWA is optional */ });
      });
    }
  }

  window.Chashm = {
    state, t, icon, applyI18n, applyDir, setLang, toggleLang, hydrateIcons,
    escapeHtml, api, toast, openModal, closeModal, confirmDialog, copyText, downloadText,
    formatNumber, formatPrice, fmtDateTime, fmtDate, fmtRelative, todayIso,
    planName, statusInfo, statusBadge, errText, handleAuthError, markdown, debounce,
    I18N,
  };
  window.t = t; window.icon = icon; window.api = api;

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initCommon);
  else initCommon();
})();
