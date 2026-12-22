#!/usr/bin/env python3
"""چشم — Google-Lens-style screen overlay.

Shortcut → dark translucent veil over the screen → drag a region (with a
magnifier lens) → the crop is sent to an OpenAI-compatible vision API and the
answer streams into a frosted panel, with a live eye that scans while thinking.
"""

import atexit
import html
import http.client
import json
import os
import re
import secrets
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

from PySide6.QtCore import (QByteArray, QBuffer, QEvent, QIODevice, QObject, QPoint,
                            QPointF, QRect, QRectF, QSize, Qt, QTimer, Signal)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor, QFont,
                           QFontDatabase, QFontMetrics, QGuiApplication, QImage,
                           QKeySequence, QLinearGradient, QPainter, QPainterPath,
                           QPen, QPixmap, QRadialGradient, QShortcut)
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QFileDialog,
                               QFormLayout, QFrame, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
                               QMessageBox, QPushButton, QScrollArea, QSizePolicy, QSpinBox,
                               QTableWidget, QTableWidgetItem, QTabWidget, QTextBrowser,
                               QTextEdit, QVBoxLayout, QWidget, QHeaderView)

CONFIG_PATH = Path.home() / ".config" / "lens-eye" / "config.json"
RUNTIME_DIR = Path(os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir())
PID_PATH = RUNTIME_DIR / "lens-eye-overlay.pid"
DEFAULT_BASE_URL = "https://api.gapgpt.ir/v1"
DEFAULT_SERVER_URL = "http://185.94.180.182:8787"

# --------------------------------------------------------------------------
# languages (UI + answer)
# --------------------------------------------------------------------------
# (code, English name, native name, is_rtl)
LANGS = [
    ("fa", "Persian", "فارسی", True),
    ("en", "English", "English", False),
    ("ar", "Arabic", "العربية", True),
    ("tr", "Turkish", "Türkçe", False),
    ("ru", "Russian", "Русский", False),
    ("zh", "Chinese (Simplified)", "简体中文", False),
    ("ja", "Japanese", "日本語", False),
    ("ko", "Korean", "한국어", False),
    ("es", "Spanish", "Español", False),
    ("fr", "French", "Français", False),
    ("de", "German", "Deutsch", False),
    ("it", "Italian", "Italiano", False),
    ("pt", "Portuguese", "Português", False),
    ("hi", "Hindi", "हिन्दी", False),
    ("id", "Indonesian", "Bahasa Indonesia", False),
    ("nl", "Dutch", "Nederlands", False),
    ("uk", "Ukrainian", "Українська", False),
    ("he", "Hebrew", "עברית", True),
    ("ur", "Urdu", "اردو", True),
    ("vi", "Vietnamese", "Tiếng Việt", False),
    ("pl", "Polish", "Polski", False),
    ("sv", "Swedish", "Svenska", False),
    ("da", "Danish", "Dansk", False),
    ("no", "Norwegian", "Norsk", False),
    ("fi", "Finnish", "Suomi", False),
    ("cs", "Czech", "Čeština", False),
    ("sk", "Slovak", "Slovenčina", False),
    ("ro", "Romanian", "Română", False),
    ("hu", "Hungarian", "Magyar", False),
    ("el", "Greek", "Ελληνικά", False),
    ("bg", "Bulgarian", "Български", False),
    ("hr", "Croatian", "Hrvatski", False),
    ("sr", "Serbian", "Српски", False),
    ("ca", "Catalan", "Català", False),
    ("bn", "Bengali", "বাংলা", False),
    ("th", "Thai", "ไทย", False),
    ("ms", "Malay", "Bahasa Melayu", False),
    ("fil", "Filipino", "Filipino", False),
    ("sw", "Swahili", "Kiswahili", False),
    ("az", "Azerbaijani", "Azərbaycanca", False),
    ("ckb", "Kurdish (Sorani)", "کوردی", True),
    ("ps", "Pashto", "پښتو", True),
]
LANG_BY_CODE = {code: (en, native, rtl) for code, en, native, rtl in LANGS}
# Languages with a complete, native-sounding interface translation.
UI_LANGS = ["fa", "en", "ar", "tr", "ru", "zh", "ja", "ko", "es", "fr", "de",
            "it", "pt", "hi", "id", "nl", "uk", "he", "ur"]
RTL_LANGS = {code for code, _en, _native, rtl in LANGS if rtl}
# Font family that gives crisp glyphs for each script (system Noto fallbacks).
FONT_BY_LANG = {
    "fa": "Noto Sans Arabic UI",
    "ar": "Noto Sans Arabic UI",
    "ur": "Noto Sans Arabic UI",
    "ckb": "Noto Sans Arabic UI",
    "ps": "Noto Sans Arabic UI",
    "hi": "Noto Sans Devanagari",
    "bn": "Noto Sans Bengali",
    "zh": "Noto Sans CJK SC",
    "ja": "Noto Sans CJK JP",
    "ko": "Noto Sans CJK KR",
    "he": "Noto Sans Hebrew",
    "th": "Noto Sans Thai",
}
UI_LANG = "fa"
ANSWER_LANG = "auto"

TRANSLATIONS = {
    "en": {
        "settings_title": "Chashm Settings",
        "settings_hint": "Works with any OpenAI-compatible vision API, e.g. GapGPT. Your key is stored only on this computer.",
        "lbl_base_url": "API Base URL",
        "lbl_api_key": "API Key",
        "lbl_model": "Model",
        "lbl_ui_lang": "Interface language",
        "lbl_answer_lang": "Answer language",
        "lang_auto": "Auto (match my message)",
        "key_saved_prefix": "Saved: ",
        "model_placeholder": "e.g. gpt-4o-mini",
        "fetch_models": "Fetch models",
        "save": "Save",
        "status_enter_key_first": "Enter your API key first.",
        "status_invalid_url": "Invalid API URL.",
        "status_url_scheme": "URL must start with http:// or https://",
        "status_fetching": "Fetching models…",
        "status_models_count": "{n} models fetched",
        "status_no_models": "No models returned; you can type the model name manually.",
        "status_pick_model": "Pick a model.",
        "status_enter_key": "Enter your API key.",
        "app_name": "Chashm",
        "chip_what": "What's this?",
        "chip_read": "Read text",
        "chip_translate": "Translate",
        "chip_details": "Details",
        "chip_summarize": "Summarize",
        "input_placeholder": "Ask your question…",
        "send": "Send",
        "rescan": "New selection",
        "settings": "Settings",
        "copy_answer": "Copy answer",
        "copy_image": "Copy image",
        "retry": "Try again",
        "copied": "Copied ✓",
        "copied_img": "Image copied ✓",
        "waiting": "Chashm is looking…",
        "no_answer": "(No response received)",
        "error_prefix": "Error: ",
        "prompt_initial": "Analyze this image: what is it and what do you see?",
        "prompt_what": "What is this? Describe it clearly.",
        "prompt_read": "Read and transcribe all text in the image verbatim.",
        "prompt_translate": "Translate all text in the image into {lang}. Keep quoted text accurate.",
        "prompt_details": "Explain this image in full detail: everything important in it and any unusual details.",
        "prompt_summarize": "Summarize what is in this image in a few clear bullet points.",
        "topbar_sub": "Select an area of the screen",
        "hint_selecting": "Release to let Chashm analyze…",
        "hint_analyzing": "Analyzing the selected area…",
        "hint_idle": "Drag to analyze  •  Ctrl+A full screen  •  Ctrl+V paste image  •  Esc cancel",
        "err_invalid_url": "Invalid API address. Fix it in Settings.",
        "err_empty": "Empty response from server.",
        "err_invalid_response": "Invalid response from server:",
        "err_connection": "Connection error: {err}",
        "err_unexpected": "Unexpected error: {err}",
        "server_error_prefix": "Server error: ",
    },
    "fa": {
        "settings_title": "تنظیمات چشم",
        "settings_hint": "با هر API سازگار با OpenAI Vision کار می‌کند؛ مثلاً GapGPT. کلید فقط روی همین کامپیوتر ذخیره می‌شود.",
        "lbl_base_url": "آدرس API (Base URL)",
        "lbl_api_key": "کلید API",
        "lbl_model": "مدل",
        "lbl_ui_lang": "زبان رابط",
        "lbl_answer_lang": "زبان پاسخ",
        "lang_auto": "خودکار (هم‌زبان پیام من)",
        "key_saved_prefix": "ذخیره شده: ",
        "model_placeholder": "مثلاً gpt-4o-mini",
        "fetch_models": "دریافت مدل‌ها",
        "save": "ذخیره",
        "status_enter_key_first": "اول کلید API را وارد کن.",
        "status_invalid_url": "آدرس API نامعتبر است.",
        "status_url_scheme": "آدرس باید با http:// یا https:// شروع شود.",
        "status_fetching": "در حال دریافت مدل‌ها…",
        "status_models_count": "{n} مدل دریافت شد",
        "status_no_models": "مدلی از سرور دریافت نشد؛ می‌توانی نام مدل را دستی وارد کنی.",
        "status_pick_model": "یک مدل انتخاب کن.",
        "status_enter_key": "کلید API را وارد کن.",
        "app_name": "چشم",
        "chip_what": "این چیه؟",
        "chip_read": "متنش را بخوان",
        "chip_translate": "ترجمه کن",
        "chip_details": "توضیح کامل",
        "chip_summarize": "خلاصه کن",
        "input_placeholder": "سؤالت را بپرس…",
        "send": "ارسال",
        "rescan": "انتخاب دوباره",
        "settings": "تنظیمات",
        "copy_answer": "کپی پاسخ",
        "copy_image": "کپی تصویر",
        "retry": "تلاش دوباره",
        "copied": "کپی شد ✓",
        "copied_img": "تصویر کپی شد ✓",
        "waiting": "چشم در حال بررسی…",
        "no_answer": "(پاسخی دریافت نشد)",
        "error_prefix": "خطا: ",
        "prompt_initial": "این تصویر را تحلیل کن؛ چیست و چه چیزی در آن می‌بینی؟",
        "prompt_what": "این چیست؟ واضح توضیح بده.",
        "prompt_read": "متن داخل تصویر را بخوان و عیناً بنویس.",
        "prompt_translate": "متن تصویر را به زبان {lang} ترجمه کن.",
        "prompt_details": "جزئیات و هر چیز مهم این تصویر را کامل توضیح بده.",
        "prompt_summarize": "آنچه در این تصویر هست را در چند نکتهٔ روشن خلاصه کن.",
        "topbar_sub": "ناحیه‌ای از صفحه را انتخاب کن",
        "hint_selecting": "رها کن تا چشم تحلیلش کند…",
        "hint_analyzing": "در حال تحلیل ناحیهٔ انتخابی…",
        "hint_idle": "با موس بکش تا تحلیل کند  •  Ctrl+A کل صفحه  •  Ctrl+V چسباندن عکس  •  Esc لغو",
        "err_invalid_url": "آدرس API نامعتبر است. آن را در تنظیمات اصلاح کن.",
        "err_empty": "پاسخ خالی از سرور دریافت شد.",
        "err_invalid_response": "پاسخ نامعتبر از سرور:",
        "err_connection": "خطای اتصال: {err}",
        "err_unexpected": "خطای غیرمنتظره: {err}",
        "server_error_prefix": "خطای سرور: ",
    },
    "ar": {
        "settings_title": "إعدادات «چشم»",
        "settings_hint": "يعمل مع أي واجهة API متوافقة مع OpenAI Vision، مثل GapGPT. يُحفظ المفتاح على هذا الجهاز فقط.",
        "lbl_base_url": "عنوان API ‏(Base URL)",
        "lbl_api_key": "مفتاح API",
        "lbl_model": "الطراز",
        "lbl_ui_lang": "لغة الواجهة",
        "lbl_answer_lang": "لغة الإجابة",
        "lang_auto": "تلقائي (بلغة رسالتي)",
        "key_saved_prefix": "المحفوظ: ",
        "model_placeholder": "مثال: gpt-4o-mini",
        "fetch_models": "جلب الطرازات",
        "save": "حفظ",
        "status_enter_key_first": "أدخل مفتاح API أولاً.",
        "status_invalid_url": "عنوان API غير صالح.",
        "status_url_scheme": "يجب أن يبدأ العنوان بـ http:// أو https://",
        "status_fetching": "جارٍ جلب الطرازات…",
        "status_models_count": "تم جلب {n} طرازًا",
        "status_no_models": "لم تُرجع أي طرازات؛ يمكنك كتابة اسم الطراز يدويًا.",
        "status_pick_model": "اختر طرازًا.",
        "status_enter_key": "أدخل مفتاح API.",
        "app_name": "چشم",
        "chip_what": "ما هذا؟",
        "chip_read": "اقرأ النص",
        "chip_translate": "ترجم",
        "chip_details": "تفاصيل كاملة",
        "chip_summarize": "لخّص",
        "input_placeholder": "اكتب سؤالك…",
        "send": "إرسال",
        "rescan": "اختيار جديد",
        "settings": "الإعدادات",
        "copy_answer": "نسخ الإجابة",
        "copy_image": "نسخ الصورة",
        "retry": "حاول مجددًا",
        "copied": "تم النسخ ✓",
        "copied_img": "تم نسخ الصورة ✓",
        "waiting": "چشم يفحص الصورة…",
        "no_answer": "(لم يُستلم رد)",
        "error_prefix": "خطأ: ",
        "prompt_initial": "حلّل هذه الصورة: ما هي وما الذي تراه فيها؟",
        "prompt_what": "ما هذا؟ اشرحه بوضوح.",
        "prompt_read": "اقرأ كل النص الموجود في الصورة واكتبه حرفيًا.",
        "prompt_translate": "ترجم كل النص الموجود في الصورة إلى {lang}.",
        "prompt_details": "اشرح هذه الصورة بتفصيل كامل: كل شيء مهم فيها وأي تفاصيل غير عادية.",
        "prompt_summarize": "لخّص ما في هذه الصورة في عدة نقاط واضحة.",
        "topbar_sub": "اختر منطقة من الشاشة",
        "hint_selecting": "أفلت ليحلّلها چشم…",
        "hint_analyzing": "جارٍ تحليل المنطقة المختارة…",
        "hint_idle": "اسحب بالماوس للتحليل  •  Ctrl+A الشاشة كاملة  •  Ctrl+V لصق صورة  •  Esc إلغاء",
        "err_invalid_url": "عنوان API غير صالح. صحّحه في الإعدادات.",
        "err_empty": "رد فارغ من الخادم.",
        "err_invalid_response": "رد غير صالح من الخادم:",
        "err_connection": "خطأ في الاتصال: {err}",
        "err_unexpected": "خطأ غير متوقع: {err}",
        "server_error_prefix": "خطأ من الخادم: ",
    },
}

TRANSLATIONS.update({
    "tr": {
        "settings_title": "Chashm Ayarları",
        "settings_hint": "OpenAI uyumlu her görüntü API'siyle çalışır, ör. GapGPT. Anahtarınız yalnızca bu bilgisayarda saklanır.",
        "lbl_base_url": "API Temel URL'si",
        "lbl_api_key": "API Anahtarı",
        "lbl_model": "Model",
        "lbl_ui_lang": "Arayüz dili",
        "lbl_answer_lang": "Yanıt dili",
        "lang_auto": "Otomatik (mesajımla aynı dil)",
        "key_saved_prefix": "Kayıtlı: ",
        "model_placeholder": "ör. gpt-4o-mini",
        "fetch_models": "Modelleri getir",
        "save": "Kaydet",
        "status_enter_key_first": "Önce API anahtarını gir.",
        "status_invalid_url": "Geçersiz API adresi.",
        "status_url_scheme": "Adres http:// veya https:// ile başlamalı.",
        "status_fetching": "Modeller getiriliyor…",
        "status_models_count": "{n} model getirildi",
        "status_no_models": "Model dönmedi; model adını elle yazabilirsin.",
        "status_pick_model": "Bir model seç.",
        "status_enter_key": "API anahtarını gir.",
        "app_name": "Chashm",
        "chip_what": "Bu nedir?",
        "chip_read": "Metni oku",
        "chip_translate": "Çevir",
        "chip_details": "Tam açıklama",
        "chip_summarize": "Özetle",
        "input_placeholder": "Sorunu yaz…",
        "send": "Gönder",
        "rescan": "Yeni seçim",
        "settings": "Ayarlar",
        "copy_answer": "Yanıtı kopyala",
        "copy_image": "Görseli kopyala",
        "retry": "Tekrar dene",
        "copied": "Kopyalandı ✓",
        "copied_img": "Görsel kopyalandı ✓",
        "waiting": "Chashm inceliyor…",
        "no_answer": "(Yanıt alınamadı)",
        "error_prefix": "Hata: ",
        "prompt_initial": "Bu görseli analiz et: nedir ve neler görüyorsun?",
        "prompt_what": "Bu nedir? Açıkça anlat.",
        "prompt_read": "Görseldeki tüm metni oku ve aynen yaz.",
        "prompt_translate": "Görseldeki tüm metni {lang} diline çevir.",
        "prompt_details": "Bu görseli tüm ayrıntılarıyla açıkla: içindeki her önemli şeyi ve sıra dışı ayrıntıları.",
        "prompt_summarize": "Bu görseldekileri birkaç net madde halinde özetle.",
        "topbar_sub": "Ekrandan bir alan seç",
        "hint_selecting": "Bırak, Chashm analiz etsin…",
        "hint_analyzing": "Seçilen alan analiz ediliyor…",
        "hint_idle": "Analiz için sürükle  •  Ctrl+A tüm ekran  •  Ctrl+V görsel yapıştır  •  Esc iptal",
        "err_invalid_url": "Geçersiz API adresi. Ayarlar'dan düzelt.",
        "err_empty": "Sunucudan boş yanıt geldi.",
        "err_invalid_response": "Sunucudan geçersiz yanıt:",
        "err_connection": "Bağlantı hatası: {err}",
        "err_unexpected": "Beklenmeyen hata: {err}",
        "server_error_prefix": "Sunucu hatası: ",
    },
    "ru": {
        "settings_title": "Настройки Chashm",
        "settings_hint": "Работает с любым API зрения, совместимым с OpenAI, например GapGPT. Ключ хранится только на этом компьютере.",
        "lbl_base_url": "Базовый URL API",
        "lbl_api_key": "API-ключ",
        "lbl_model": "Модель",
        "lbl_ui_lang": "Язык интерфейса",
        "lbl_answer_lang": "Язык ответа",
        "lang_auto": "Авто (как в моём сообщении)",
        "key_saved_prefix": "Сохранено: ",
        "model_placeholder": "например gpt-4o-mini",
        "fetch_models": "Загрузить модели",
        "save": "Сохранить",
        "status_enter_key_first": "Сначала введите API-ключ.",
        "status_invalid_url": "Неверный адрес API.",
        "status_url_scheme": "Адрес должен начинаться с http:// или https://",
        "status_fetching": "Загрузка моделей…",
        "status_models_count": "Загружено моделей: {n}",
        "status_no_models": "Модели не получены; можно ввести название вручную.",
        "status_pick_model": "Выберите модель.",
        "status_enter_key": "Введите API-ключ.",
        "app_name": "Chashm",
        "chip_what": "Что это?",
        "chip_read": "Прочитать текст",
        "chip_translate": "Перевести",
        "chip_details": "Подробно",
        "chip_summarize": "Кратко",
        "input_placeholder": "Задайте вопрос…",
        "send": "Отправить",
        "rescan": "Новая область",
        "settings": "Настройки",
        "copy_answer": "Копировать ответ",
        "copy_image": "Копировать изображение",
        "retry": "Повторить",
        "copied": "Скопировано ✓",
        "copied_img": "Изображение скопировано ✓",
        "waiting": "Chashm анализирует…",
        "no_answer": "(Ответ не получен)",
        "error_prefix": "Ошибка: ",
        "prompt_initial": "Проанализируй это изображение: что это и что на нём видно?",
        "prompt_what": "Что это? Опиши понятно.",
        "prompt_read": "Прочитай и дословно запиши весь текст на изображении.",
        "prompt_translate": "Переведи весь текст на изображении на язык: {lang}.",
        "prompt_details": "Подробно объясни это изображение: всё важное и любые необычные детали.",
        "prompt_summarize": "Кратко опиши, что на изображении, несколькими пунктами.",
        "topbar_sub": "Выберите область экрана",
        "hint_selecting": "Отпустите, чтобы Chashm проанализировал…",
        "hint_analyzing": "Анализ выбранной области…",
        "hint_idle": "Потяните мышью для анализа  •  Ctrl+A весь экран  •  Ctrl+V вставить изображение  •  Esc отмена",
        "err_invalid_url": "Неверный адрес API. Исправьте в настройках.",
        "err_empty": "Пустой ответ от сервера.",
        "err_invalid_response": "Неверный ответ сервера:",
        "err_connection": "Ошибка соединения: {err}",
        "err_unexpected": "Неожиданная ошибка: {err}",
        "server_error_prefix": "Ошибка сервера: ",
    },
    "zh": {
        "settings_title": "Chashm 设置",
        "settings_hint": "支持任何兼容 OpenAI 的视觉 API，例如 GapGPT。密钥仅保存在本机。",
        "lbl_base_url": "API 基础地址 (Base URL)",
        "lbl_api_key": "API 密钥",
        "lbl_model": "模型",
        "lbl_ui_lang": "界面语言",
        "lbl_answer_lang": "回答语言",
        "lang_auto": "自动（跟随我的消息语言）",
        "key_saved_prefix": "已保存：",
        "model_placeholder": "例如 gpt-4o-mini",
        "fetch_models": "获取模型",
        "save": "保存",
        "status_enter_key_first": "请先输入 API 密钥。",
        "status_invalid_url": "API 地址无效。",
        "status_url_scheme": "地址必须以 http:// 或 https:// 开头",
        "status_fetching": "正在获取模型…",
        "status_models_count": "已获取 {n} 个模型",
        "status_no_models": "未返回任何模型；你可以手动输入模型名称。",
        "status_pick_model": "请选择一个模型。",
        "status_enter_key": "请输入 API 密钥。",
        "app_name": "Chashm",
        "chip_what": "这是什么？",
        "chip_read": "读取文字",
        "chip_translate": "翻译",
        "chip_details": "详细解释",
        "chip_summarize": "总结",
        "input_placeholder": "输入你的问题…",
        "send": "发送",
        "rescan": "重新选择",
        "settings": "设置",
        "copy_answer": "复制回答",
        "copy_image": "复制图片",
        "retry": "重试",
        "copied": "已复制 ✓",
        "copied_img": "图片已复制 ✓",
        "waiting": "Chashm 正在分析…",
        "no_answer": "（未收到回答）",
        "error_prefix": "错误：",
        "prompt_initial": "分析这张图片：它是什么，你看到了什么？",
        "prompt_what": "这是什么？请清楚地描述。",
        "prompt_read": "读取并逐字抄录图片中的所有文字。",
        "prompt_translate": "把图片中的所有文字翻译成{lang}。",
        "prompt_details": "详细解释这张图片：其中所有重要内容和任何异常细节。",
        "prompt_summarize": "用几个清晰的要点总结这张图片的内容。",
        "topbar_sub": "在屏幕上选择一个区域",
        "hint_selecting": "松开即可让 Chashm 分析…",
        "hint_analyzing": "正在分析所选区域…",
        "hint_idle": "拖动鼠标进行分析  •  Ctrl+A 全屏  •  Ctrl+V 粘贴图片  •  Esc 取消",
        "err_invalid_url": "API 地址无效，请在设置中修正。",
        "err_empty": "服务器返回了空回答。",
        "err_invalid_response": "服务器返回了无效回答：",
        "err_connection": "连接错误：{err}",
        "err_unexpected": "意外错误：{err}",
        "server_error_prefix": "服务器错误：",
    },
    "ja": {
        "settings_title": "Chashm の設定",
        "settings_hint": "OpenAI 互換の画像 API（GapGPT など）で動作します。キーはこのパソコンにのみ保存されます。",
        "lbl_base_url": "API ベース URL",
        "lbl_api_key": "API キー",
        "lbl_model": "モデル",
        "lbl_ui_lang": "表示言語",
        "lbl_answer_lang": "回答の言語",
        "lang_auto": "自動（メッセージの言語に合わせる）",
        "key_saved_prefix": "保存済み: ",
        "model_placeholder": "例: gpt-4o-mini",
        "fetch_models": "モデルを取得",
        "save": "保存",
        "status_enter_key_first": "先に API キーを入力してください。",
        "status_invalid_url": "API アドレスが無効です。",
        "status_url_scheme": "アドレスは http:// または https:// で始まる必要があります。",
        "status_fetching": "モデルを取得中…",
        "status_models_count": "{n} 件のモデルを取得しました",
        "status_no_models": "モデルが返されませんでした。モデル名は手動で入力できます。",
        "status_pick_model": "モデルを選択してください。",
        "status_enter_key": "API キーを入力してください。",
        "app_name": "Chashm",
        "chip_what": "これは何？",
        "chip_read": "文字を読む",
        "chip_translate": "翻訳",
        "chip_details": "詳しく説明",
        "chip_summarize": "要約",
        "input_placeholder": "質問を入力…",
        "send": "送信",
        "rescan": "範囲を選び直す",
        "settings": "設定",
        "copy_answer": "回答をコピー",
        "copy_image": "画像をコピー",
        "retry": "再試行",
        "copied": "コピーしました ✓",
        "copied_img": "画像をコピーしました ✓",
        "waiting": "Chashm が確認中…",
        "no_answer": "（回答を受信できませんでした）",
        "error_prefix": "エラー: ",
        "prompt_initial": "この画像を分析して：何で、何が見える？",
        "prompt_what": "これは何ですか？わかりやすく説明してください。",
        "prompt_read": "画像内のすべての文字を読み取り、そのまま書き写してください。",
        "prompt_translate": "画像内のすべての文字を{lang}に翻訳してください。",
        "prompt_details": "この画像を詳しく説明してください：重要なものすべてと珍しい点も含めて。",
        "prompt_summarize": "この画像の内容をわかりやすい箇条書きで要約してください。",
        "topbar_sub": "画面の範囲を選択",
        "hint_selecting": "離すと Chashm が分析します…",
        "hint_analyzing": "選択範囲を分析中…",
        "hint_idle": "ドラッグで分析  •  Ctrl+A 全画面  •  Ctrl+V 画像を貼り付け  •  Esc キャンセル",
        "err_invalid_url": "API アドレスが無効です。設定で修正してください。",
        "err_empty": "サーバーから空の回答が返りました。",
        "err_invalid_response": "サーバーからの無効な回答:",
        "err_connection": "接続エラー: {err}",
        "err_unexpected": "予期しないエラー: {err}",
        "server_error_prefix": "サーバーエラー: ",
    },
    "es": {
        "settings_title": "Ajustes de Chashm",
        "settings_hint": "Funciona con cualquier API de visión compatible con OpenAI, p. ej. GapGPT. Tu clave se guarda solo en este equipo.",
        "lbl_base_url": "URL base de la API",
        "lbl_api_key": "Clave de API",
        "lbl_model": "Modelo",
        "lbl_ui_lang": "Idioma de la interfaz",
        "lbl_answer_lang": "Idioma de la respuesta",
        "lang_auto": "Automático (igual que mi mensaje)",
        "key_saved_prefix": "Guardada: ",
        "model_placeholder": "p. ej. gpt-4o-mini",
        "fetch_models": "Obtener modelos",
        "save": "Guardar",
        "status_enter_key_first": "Primero introduce tu clave de API.",
        "status_invalid_url": "URL de API no válida.",
        "status_url_scheme": "La URL debe empezar por http:// o https://",
        "status_fetching": "Obteniendo modelos…",
        "status_models_count": "Se obtuvieron {n} modelos",
        "status_no_models": "No se devolvió ningún modelo; puedes escribir el nombre manualmente.",
        "status_pick_model": "Elige un modelo.",
        "status_enter_key": "Introduce tu clave de API.",
        "app_name": "Chashm",
        "chip_what": "¿Qué es esto?",
        "chip_read": "Leer texto",
        "chip_translate": "Traducir",
        "chip_details": "Detalles",
        "chip_summarize": "Resumir",
        "input_placeholder": "Escribe tu pregunta…",
        "send": "Enviar",
        "rescan": "Nueva selección",
        "settings": "Ajustes",
        "copy_answer": "Copiar respuesta",
        "copy_image": "Copiar imagen",
        "retry": "Reintentar",
        "copied": "Copiado ✓",
        "copied_img": "Imagen copiada ✓",
        "waiting": "Chashm está mirando…",
        "no_answer": "(No se recibió respuesta)",
        "error_prefix": "Error: ",
        "prompt_initial": "Analiza esta imagen: ¿qué es y qué ves?",
        "prompt_what": "¿Qué es esto? Descríbelo con claridad.",
        "prompt_read": "Lee y transcribe literalmente todo el texto de la imagen.",
        "prompt_translate": "Traduce todo el texto de la imagen a {lang}.",
        "prompt_details": "Explica esta imagen con todo detalle: todo lo importante y cualquier detalle inusual.",
        "prompt_summarize": "Resume lo que hay en esta imagen en unas viñetas claras.",
        "topbar_sub": "Selecciona un área de la pantalla",
        "hint_selecting": "Suelta para que Chashm analice…",
        "hint_analyzing": "Analizando el área seleccionada…",
        "hint_idle": "Arrastra para analizar  •  Ctrl+A pantalla completa  •  Ctrl+V pegar imagen  •  Esc cancelar",
        "err_invalid_url": "Dirección de API no válida. Corrígela en Ajustes.",
        "err_empty": "Respuesta vacía del servidor.",
        "err_invalid_response": "Respuesta no válida del servidor:",
        "err_connection": "Error de conexión: {err}",
        "err_unexpected": "Error inesperado: {err}",
        "server_error_prefix": "Error del servidor: ",
    },
    "fr": {
        "settings_title": "Paramètres de Chashm",
        "settings_hint": "Fonctionne avec toute API de vision compatible OpenAI, par ex. GapGPT. Votre clé est stockée uniquement sur cet ordinateur.",
        "lbl_base_url": "URL de base de l'API",
        "lbl_api_key": "Clé API",
        "lbl_model": "Modèle",
        "lbl_ui_lang": "Langue de l'interface",
        "lbl_answer_lang": "Langue de la réponse",
        "lang_auto": "Auto (langue de mon message)",
        "key_saved_prefix": "Enregistrée : ",
        "model_placeholder": "ex. gpt-4o-mini",
        "fetch_models": "Récupérer les modèles",
        "save": "Enregistrer",
        "status_enter_key_first": "Saisissez d'abord votre clé API.",
        "status_invalid_url": "URL d'API invalide.",
        "status_url_scheme": "L'URL doit commencer par http:// ou https://",
        "status_fetching": "Récupération des modèles…",
        "status_models_count": "{n} modèles récupérés",
        "status_no_models": "Aucun modèle renvoyé ; vous pouvez saisir le nom du modèle manuellement.",
        "status_pick_model": "Choisissez un modèle.",
        "status_enter_key": "Saisissez votre clé API.",
        "app_name": "Chashm",
        "chip_what": "Qu'est-ce que c'est ?",
        "chip_read": "Lire le texte",
        "chip_translate": "Traduire",
        "chip_details": "Détails",
        "chip_summarize": "Résumer",
        "input_placeholder": "Posez votre question…",
        "send": "Envoyer",
        "rescan": "Nouvelle sélection",
        "settings": "Paramètres",
        "copy_answer": "Copier la réponse",
        "copy_image": "Copier l'image",
        "retry": "Réessayer",
        "copied": "Copié ✓",
        "copied_img": "Image copiée ✓",
        "waiting": "Chashm examine…",
        "no_answer": "(Aucune réponse reçue)",
        "error_prefix": "Erreur : ",
        "prompt_initial": "Analyse cette image : qu'est-ce que c'est et que voit-on ?",
        "prompt_what": "Qu'est-ce que c'est ? Décris-le clairement.",
        "prompt_read": "Lis et transcris mot pour mot tout le texte de l'image.",
        "prompt_translate": "Traduis tout le texte de l'image en {lang}.",
        "prompt_details": "Explique cette image en détail : tout ce qui est important et les détails inhabituels.",
        "prompt_summarize": "Résume le contenu de cette image en quelques points clairs.",
        "topbar_sub": "Sélectionnez une zone de l'écran",
        "hint_selecting": "Relâchez pour que Chashm analyse…",
        "hint_analyzing": "Analyse de la zone sélectionnée…",
        "hint_idle": "Glissez pour analyser  •  Ctrl+A plein écran  •  Ctrl+V coller une image  •  Esc annuler",
        "err_invalid_url": "Adresse API invalide. Corrigez-la dans les paramètres.",
        "err_empty": "Réponse vide du serveur.",
        "err_invalid_response": "Réponse invalide du serveur :",
        "err_connection": "Erreur de connexion : {err}",
        "err_unexpected": "Erreur inattendue : {err}",
        "server_error_prefix": "Erreur du serveur : ",
    },
    "de": {
        "settings_title": "Chashm-Einstellungen",
        "settings_hint": "Funktioniert mit jeder OpenAI-kompatiblen Vision-API, z. B. GapGPT. Der Schlüssel wird nur auf diesem Computer gespeichert.",
        "lbl_base_url": "API-Basis-URL",
        "lbl_api_key": "API-Schlüssel",
        "lbl_model": "Modell",
        "lbl_ui_lang": "Oberflächensprache",
        "lbl_answer_lang": "Antwortsprache",
        "lang_auto": "Automatisch (wie meine Nachricht)",
        "key_saved_prefix": "Gespeichert: ",
        "model_placeholder": "z. B. gpt-4o-mini",
        "fetch_models": "Modelle abrufen",
        "save": "Speichern",
        "status_enter_key_first": "Gib zuerst deinen API-Schlüssel ein.",
        "status_invalid_url": "Ungültige API-Adresse.",
        "status_url_scheme": "Die URL muss mit http:// oder https:// beginnen",
        "status_fetching": "Modelle werden abgerufen…",
        "status_models_count": "{n} Modelle abgerufen",
        "status_no_models": "Keine Modelle erhalten; du kannst den Modellnamen auch manuell eingeben.",
        "status_pick_model": "Wähle ein Modell.",
        "status_enter_key": "Gib deinen API-Schlüssel ein.",
        "app_name": "Chashm",
        "chip_what": "Was ist das?",
        "chip_read": "Text lesen",
        "chip_translate": "Übersetzen",
        "chip_details": "Details",
        "chip_summarize": "Zusammenfassen",
        "input_placeholder": "Stelle deine Frage…",
        "send": "Senden",
        "rescan": "Neu auswählen",
        "settings": "Einstellungen",
        "copy_answer": "Antwort kopieren",
        "copy_image": "Bild kopieren",
        "retry": "Erneut versuchen",
        "copied": "Kopiert ✓",
        "copied_img": "Bild kopiert ✓",
        "waiting": "Chashm schaut sich das an…",
        "no_answer": "(Keine Antwort erhalten)",
        "error_prefix": "Fehler: ",
        "prompt_initial": "Analysiere dieses Bild: Was ist es und was ist darauf zu sehen?",
        "prompt_what": "Was ist das? Beschreibe es klar.",
        "prompt_read": "Lies den gesamten Text im Bild und schreibe ihn wortgetreu ab.",
        "prompt_translate": "Übersetze den gesamten Text im Bild in die Sprache: {lang}.",
        "prompt_details": "Erkläre dieses Bild ausführlich: alles Wichtige und alle ungewöhnlichen Details.",
        "prompt_summarize": "Fasse den Inhalt dieses Bildes in ein paar klaren Stichpunkten zusammen.",
        "topbar_sub": "Wähle einen Bereich des Bildschirms",
        "hint_selecting": "Loslassen, damit Chashm analysiert…",
        "hint_analyzing": "Ausgewählter Bereich wird analysiert…",
        "hint_idle": "Zum Analysieren ziehen  •  Ctrl+A ganzer Bildschirm  •  Ctrl+V Bild einfügen  •  Esc abbrechen",
        "err_invalid_url": "Ungültige API-Adresse. Korrigiere sie in den Einstellungen.",
        "err_empty": "Leere Antwort vom Server.",
        "err_invalid_response": "Ungültige Antwort vom Server:",
        "err_connection": "Verbindungsfehler: {err}",
        "err_unexpected": "Unerwarteter Fehler: {err}",
        "server_error_prefix": "Serverfehler: ",
    },
})

# Extra strings added with the Prime tools (zoom, clipboard, save, retry…).
_EXTRA_KEYS = {
    "en": {"hint_zoom": "Wheel: zoom", "no_clipboard_image": "No image in the clipboard.", "save_image": "Save image", "saved": "Saved ✓", "err_save": "Could not save"},
    "fa": {"hint_zoom": "چرخ ماوس: بزرگ‌نمایی", "no_clipboard_image": "تصویری در کلیپ‌بورد نیست.", "save_image": "ذخیرهٔ عکس", "saved": "ذخیره شد ✓", "err_save": "ذخیره نشد"},
    "ar": {"hint_zoom": "عجلة الفأرة: تكبير", "no_clipboard_image": "لا توجد صورة في الحافظة.", "save_image": "حفظ الصورة", "saved": "تم الحفظ ✓", "err_save": "تعذّر الحفظ"},
    "tr": {"hint_zoom": "Tekerlek: yakınlaştır", "no_clipboard_image": "Panoda görsel yok.", "save_image": "Görseli kaydet", "saved": "Kaydedildi ✓", "err_save": "Kaydedilemedi"},
    "ru": {"hint_zoom": "Колесо: масштаб", "no_clipboard_image": "В буфере обмена нет изображения.", "save_image": "Сохранить изображение", "saved": "Сохранено ✓", "err_save": "Не удалось сохранить"},
    "zh": {"hint_zoom": "滚轮：缩放", "no_clipboard_image": "剪贴板中没有图片。", "save_image": "保存图片", "saved": "已保存 ✓", "err_save": "保存失败"},
    "ja": {"hint_zoom": "ホイール：ズーム", "no_clipboard_image": "クリップボードに画像がありません。", "save_image": "画像を保存", "saved": "保存しました ✓", "err_save": "保存できませんでした"},
    "es": {"hint_zoom": "Rueda: zoom", "no_clipboard_image": "No hay ninguna imagen en el portapapeles.", "save_image": "Guardar imagen", "saved": "Guardado ✓", "err_save": "No se pudo guardar"},
    "fr": {"hint_zoom": "Molette : zoom", "no_clipboard_image": "Aucune image dans le presse-papiers.", "save_image": "Enregistrer l'image", "saved": "Enregistré ✓", "err_save": "Échec de l'enregistrement"},
    "de": {"hint_zoom": "Mausrad: Zoom", "no_clipboard_image": "Kein Bild in der Zwischenablage.", "save_image": "Bild speichern", "saved": "Gespeichert ✓", "err_save": "Speichern fehlgeschlagen"},
}
for _code, _extra in _EXTRA_KEYS.items():
    TRANSLATIONS[_code].update(_extra)

TRANSLATIONS.update({
    "it": {
        "settings_title": "Impostazioni di Chashm",
        "settings_hint": "Funziona con qualsiasi API di visione compatibile con OpenAI, ad es. GapGPT. La chiave viene salvata solo su questo computer.",
        "lbl_base_url": "URL base API", "lbl_api_key": "Chiave API", "lbl_model": "Modello",
        "lbl_ui_lang": "Lingua dell'interfaccia", "lbl_answer_lang": "Lingua della risposta",
        "lang_auto": "Automatica (come il mio messaggio)", "key_saved_prefix": "Salvata: ",
        "model_placeholder": "es. gpt-4o-mini", "fetch_models": "Recupera modelli", "save": "Salva",
        "status_enter_key_first": "Inserisci prima la chiave API.", "status_invalid_url": "URL API non valido.",
        "status_url_scheme": "L'URL deve iniziare con http:// o https://", "status_fetching": "Recupero dei modelli…",
        "status_models_count": "{n} modelli recuperati",
        "status_no_models": "Nessun modello restituito; puoi digitare il nome manualmente.",
        "status_pick_model": "Scegli un modello.", "status_enter_key": "Inserisci la chiave API.",
        "app_name": "Chashm", "chip_what": "Cos'è?", "chip_read": "Leggi il testo", "chip_translate": "Traduci",
        "chip_details": "Dettagli", "chip_summarize": "Riassumi", "input_placeholder": "Scrivi la tua domanda…",
        "send": "Invia", "rescan": "Nuova selezione", "settings": "Impostazioni",
        "copy_answer": "Copia risposta", "copy_image": "Copia immagine", "retry": "Riprova",
        "copied": "Copiato ✓", "copied_img": "Immagine copiata ✓", "waiting": "Chashm sta osservando…",
        "no_answer": "(Nessuna risposta ricevuta)", "error_prefix": "Errore: ",
        "prompt_initial": "Analizza questa immagine: cos'è e cosa vedi?",
        "prompt_what": "Cos'è questo? Descrivilo chiaramente.",
        "prompt_read": "Leggi e trascrivi alla lettera tutto il testo nell'immagine.",
        "prompt_translate": "Traduci tutto il testo nell'immagine in {lang}.",
        "prompt_details": "Spiega questa immagine in dettaglio: tutto ciò che è importante e ogni dettaglio insolito.",
        "prompt_summarize": "Riassumi il contenuto dell'immagine in alcuni punti chiari.",
        "topbar_sub": "Seleziona un'area dello schermo", "hint_selecting": "Rilascia per far analizzare a Chashm…",
        "hint_analyzing": "Analisi dell'area selezionata…",
        "hint_idle": "Trascina per analizzare  •  Ctrl+A tutto schermo  •  Ctrl+V incolla immagine  •  Esc annulla",
        "err_invalid_url": "Indirizzo API non valido. Correggilo nelle impostazioni.", "err_empty": "Risposta vuota dal server.",
        "err_invalid_response": "Risposta non valida dal server:", "err_connection": "Errore di connessione: {err}",
        "err_unexpected": "Errore imprevisto: {err}", "server_error_prefix": "Errore del server: ",
        "hint_zoom": "Rotella: zoom", "no_clipboard_image": "Nessuna immagine negli appunti.",
        "save_image": "Salva immagine", "saved": "Salvato ✓", "err_save": "Salvataggio non riuscito",
    },
    "pt": {
        "settings_title": "Configurações do Chashm",
        "settings_hint": "Funciona com qualquer API de visão compatível com OpenAI, p. ex. GapGPT. A chave é guardada apenas neste computador.",
        "lbl_base_url": "URL base da API", "lbl_api_key": "Chave da API", "lbl_model": "Modelo",
        "lbl_ui_lang": "Idioma da interface", "lbl_answer_lang": "Idioma da resposta",
        "lang_auto": "Automático (como a minha mensagem)", "key_saved_prefix": "Guardada: ",
        "model_placeholder": "p. ex. gpt-4o-mini", "fetch_models": "Obter modelos", "save": "Guardar",
        "status_enter_key_first": "Introduz a chave da API primeiro.", "status_invalid_url": "URL da API inválido.",
        "status_url_scheme": "O URL deve começar por http:// ou https://", "status_fetching": "A obter modelos…",
        "status_models_count": "{n} modelos obtidos",
        "status_no_models": "Nenhum modelo devolvido; podes escrever o nome manualmente.",
        "status_pick_model": "Escolhe um modelo.", "status_enter_key": "Introduz a chave da API.",
        "app_name": "Chashm", "chip_what": "O que é isto?", "chip_read": "Ler o texto", "chip_translate": "Traduzir",
        "chip_details": "Detalhes", "chip_summarize": "Resumir", "input_placeholder": "Escreve a tua pergunta…",
        "send": "Enviar", "rescan": "Nova seleção", "settings": "Definições",
        "copy_answer": "Copiar resposta", "copy_image": "Copiar imagem", "retry": "Tentar novamente",
        "copied": "Copiado ✓", "copied_img": "Imagem copiada ✓", "waiting": "O Chashm está a observar…",
        "no_answer": "(Nenhuma resposta recebida)", "error_prefix": "Erro: ",
        "prompt_initial": "Analisa esta imagem: o que é e o que vês?",
        "prompt_what": "O que é isto? Descreve claramente.",
        "prompt_read": "Lê e transcreve literalmente todo o texto da imagem.",
        "prompt_translate": "Traduz todo o texto da imagem para {lang}.",
        "prompt_details": "Explica esta imagem em detalhe: tudo o que é importante e qualquer detalhe invulgar.",
        "prompt_summarize": "Resume o que está nesta imagem em alguns pontos claros.",
        "topbar_sub": "Seleciona uma área do ecrã", "hint_selecting": "Larga para o Chashm analisar…",
        "hint_analyzing": "A analisar a área selecionada…",
        "hint_idle": "Arrasta para analisar  •  Ctrl+A ecrã inteiro  •  Ctrl+V colar imagem  •  Esc cancelar",
        "err_invalid_url": "Endereço da API inválido. Corrige-o nas definições.", "err_empty": "Resposta vazia do servidor.",
        "err_invalid_response": "Resposta inválida do servidor:", "err_connection": "Erro de ligação: {err}",
        "err_unexpected": "Erro inesperado: {err}", "server_error_prefix": "Erro do servidor: ",
        "hint_zoom": "Roda: zoom", "no_clipboard_image": "Não há nenhuma imagem na área de transferência.",
        "save_image": "Guardar imagem", "saved": "Guardado ✓", "err_save": "Não foi possível guardar",
    },
    "hi": {
        "settings_title": "Chashm सेटिंग्स",
        "settings_hint": "किसी भी OpenAI-संगत विज़न API (जैसे GapGPT) के साथ काम करता है। कुंजी केवल इसी कंप्यूटर पर सहेजी जाती है।",
        "lbl_base_url": "API बेस URL", "lbl_api_key": "API कुंजी", "lbl_model": "मॉडल",
        "lbl_ui_lang": "इंटरफ़ेस भाषा", "lbl_answer_lang": "उत्तर की भाषा",
        "lang_auto": "स्वचालित (मेरे संदेश जैसी भाषा)", "key_saved_prefix": "सहेजी गई: ",
        "model_placeholder": "जैसे gpt-4o-mini", "fetch_models": "मॉडल लाएँ", "save": "सहेजें",
        "status_enter_key_first": "पहले API कुंजी दर्ज करें।", "status_invalid_url": "API URL अमान्य है।",
        "status_url_scheme": "URL को http:// या https:// से शुरू होना चाहिए", "status_fetching": "मॉडल लाए जा रहे हैं…",
        "status_models_count": "{n} मॉडल मिले",
        "status_no_models": "कोई मॉडल नहीं मिला; आप मॉडल का नाम हाथ से लिख सकते हैं।",
        "status_pick_model": "कोई मॉडल चुनें।", "status_enter_key": "API कुंजी दर्ज करें।",
        "app_name": "Chashm", "chip_what": "यह क्या है?", "chip_read": "टेक्स्ट पढ़ें", "chip_translate": "अनुवाद करें",
        "chip_details": "पूरा विवरण", "chip_summarize": "सारांश", "input_placeholder": "अपना सवाल लिखें…",
        "send": "भेजें", "rescan": "नया चयन", "settings": "सेटिंग्स",
        "copy_answer": "उत्तर कॉपी करें", "copy_image": "चित्र कॉपी करें", "retry": "फिर कोशिश करें",
        "copied": "कॉपी हुआ ✓", "copied_img": "चित्र कॉपी हुआ ✓", "waiting": "Chashm देख रहा है…",
        "no_answer": "(कोई उत्तर नहीं मिला)", "error_prefix": "त्रुटि: ",
        "prompt_initial": "इस चित्र का विश्लेषण करें: यह क्या है और इसमें क्या दिखता है?",
        "prompt_what": "यह क्या है? स्पष्ट रूप से बताएँ।",
        "prompt_read": "चित्र में मौजूद सारा टेक्स्ट पढ़ें और ज्यों का त्यों लिखें।",
        "prompt_translate": "चित्र के सारे टेक्स्ट का {lang} में अनुवाद करें।",
        "prompt_details": "इस चित्र को विस्तार से समझाएँ: हर महत्वपूर्ण चीज़ और कोई भी असामान्य विवरण।",
        "prompt_summarize": "इस चित्र की विषय-वस्तु को कुछ स्पष्ट बिंदुओं में संक्षेप करें।",
        "topbar_sub": "स्क्रीन का एक हिस्सा चुनें", "hint_selecting": "Chashm द्वारा विश्लेषण के लिए छोड़ें…",
        "hint_analyzing": "चुने हुए हिस्से का विश्लेषण हो रहा है…",
        "hint_idle": "विश्लेषण के लिए खींचें  •  Ctrl+A पूरी स्क्रीन  •  Ctrl+V चित्र चिपकाएँ  •  Esc रद्द करें",
        "err_invalid_url": "API पता अमान्य है। सेटिंग्स में ठीक करें।", "err_empty": "सर्वर से खाली उत्तर मिला।",
        "err_invalid_response": "सर्वर से अमान्य उत्तर:", "err_connection": "कनेक्शन त्रुटि: {err}",
        "err_unexpected": "अनपेक्षित त्रुटि: {err}", "server_error_prefix": "सर्वर त्रुटि: ",
        "hint_zoom": "व्हील: ज़ूम", "no_clipboard_image": "क्लिपबोर्ड में कोई चित्र नहीं है।",
        "save_image": "चित्र सहेजें", "saved": "सहेजा गया ✓", "err_save": "सहेजा नहीं जा सका",
    },
    "id": {
        "settings_title": "Pengaturan Chashm",
        "settings_hint": "Berfungsi dengan API visi apa pun yang kompatibel dengan OpenAI, mis. GapGPT. Kunci hanya disimpan di komputer ini.",
        "lbl_base_url": "URL Dasar API", "lbl_api_key": "Kunci API", "lbl_model": "Model",
        "lbl_ui_lang": "Bahasa antarmuka", "lbl_answer_lang": "Bahasa jawaban",
        "lang_auto": "Otomatis (sesuai pesan saya)", "key_saved_prefix": "Tersimpan: ",
        "model_placeholder": "mis. gpt-4o-mini", "fetch_models": "Ambil model", "save": "Simpan",
        "status_enter_key_first": "Masukkan kunci API terlebih dahulu.", "status_invalid_url": "URL API tidak valid.",
        "status_url_scheme": "URL harus diawali http:// atau https://", "status_fetching": "Mengambil model…",
        "status_models_count": "{n} model diambil",
        "status_no_models": "Tidak ada model dikembalikan; Anda bisa mengetik nama model secara manual.",
        "status_pick_model": "Pilih model.", "status_enter_key": "Masukkan kunci API.",
        "app_name": "Chashm", "chip_what": "Apa ini?", "chip_read": "Baca teks", "chip_translate": "Terjemahkan",
        "chip_details": "Detail", "chip_summarize": "Ringkas", "input_placeholder": "Tulis pertanyaan Anda…",
        "send": "Kirim", "rescan": "Pilihan baru", "settings": "Pengaturan",
        "copy_answer": "Salin jawaban", "copy_image": "Salin gambar", "retry": "Coba lagi",
        "copied": "Tersalin ✓", "copied_img": "Gambar tersalin ✓", "waiting": "Chashm sedang mengamati…",
        "no_answer": "(Tidak ada jawaban diterima)", "error_prefix": "Kesalahan: ",
        "prompt_initial": "Analisis gambar ini: apa ini dan apa yang Anda lihat?",
        "prompt_what": "Apa ini? Jelaskan dengan jelas.",
        "prompt_read": "Baca dan tuliskan ulang semua teks dalam gambar apa adanya.",
        "prompt_translate": "Terjemahkan semua teks dalam gambar ke {lang}.",
        "prompt_details": "Jelaskan gambar ini secara rinci: semua hal penting dan detail yang tidak biasa.",
        "prompt_summarize": "Ringkas isi gambar ini dalam beberapa poin yang jelas.",
        "topbar_sub": "Pilih area layar", "hint_selecting": "Lepaskan agar Chashm menganalisis…",
        "hint_analyzing": "Menganalisis area yang dipilih…",
        "hint_idle": "Seret untuk menganalisis  •  Ctrl+A layar penuh  •  Ctrl+V tempel gambar  •  Esc batal",
        "err_invalid_url": "Alamat API tidak valid. Perbaiki di Pengaturan.", "err_empty": "Jawaban kosong dari server.",
        "err_invalid_response": "Jawaban tidak valid dari server:", "err_connection": "Kesalahan koneksi: {err}",
        "err_unexpected": "Kesalahan tak terduga: {err}", "server_error_prefix": "Kesalahan server: ",
        "hint_zoom": "Roda: zoom", "no_clipboard_image": "Tidak ada gambar di papan klip.",
        "save_image": "Simpan gambar", "saved": "Tersimpan ✓", "err_save": "Gagal menyimpan",
    },
    "nl": {
        "settings_title": "Chashm-instellingen",
        "settings_hint": "Werkt met elke OpenAI-compatibele visie-API, bijv. GapGPT. Je sleutel wordt alleen op deze computer opgeslagen.",
        "lbl_base_url": "API-basis-URL", "lbl_api_key": "API-sleutel", "lbl_model": "Model",
        "lbl_ui_lang": "Interfacetaal", "lbl_answer_lang": "Antwoordtaal",
        "lang_auto": "Automatisch (zoals mijn bericht)", "key_saved_prefix": "Opgeslagen: ",
        "model_placeholder": "bijv. gpt-4o-mini", "fetch_models": "Modellen ophalen", "save": "Opslaan",
        "status_enter_key_first": "Voer eerst je API-sleutel in.", "status_invalid_url": "Ongeldige API-URL.",
        "status_url_scheme": "De URL moet beginnen met http:// of https://", "status_fetching": "Modellen ophalen…",
        "status_models_count": "{n} modellen opgehaald",
        "status_no_models": "Geen modellen ontvangen; je kunt de modelnaam handmatig typen.",
        "status_pick_model": "Kies een model.", "status_enter_key": "Voer je API-sleutel in.",
        "app_name": "Chashm", "chip_what": "Wat is dit?", "chip_read": "Lees de tekst", "chip_translate": "Vertaal",
        "chip_details": "Details", "chip_summarize": "Samenvatten", "input_placeholder": "Typ je vraag…",
        "send": "Verzenden", "rescan": "Nieuwe selectie", "settings": "Instellingen",
        "copy_answer": "Antwoord kopiëren", "copy_image": "Afbeelding kopiëren", "retry": "Opnieuw proberen",
        "copied": "Gekopieerd ✓", "copied_img": "Afbeelding gekopieerd ✓", "waiting": "Chashm kijkt mee…",
        "no_answer": "(Geen antwoord ontvangen)", "error_prefix": "Fout: ",
        "prompt_initial": "Analyseer deze afbeelding: wat is het en wat zie je?",
        "prompt_what": "Wat is dit? Beschrijf het duidelijk.",
        "prompt_read": "Lees alle tekst in de afbeelding en schrijf die letterlijk over.",
        "prompt_translate": "Vertaal alle tekst in de afbeelding naar {lang}.",
        "prompt_details": "Leg deze afbeelding in detail uit: alles wat belangrijk is en alle ongewone details.",
        "prompt_summarize": "Vat de inhoud van deze afbeelding samen in een paar duidelijke punten.",
        "topbar_sub": "Selecteer een gebied op het scherm", "hint_selecting": "Laat los om Chashm te laten analyseren…",
        "hint_analyzing": "Geselecteerd gebied wordt geanalyseerd…",
        "hint_idle": "Sleep om te analyseren  •  Ctrl+A hele scherm  •  Ctrl+V afbeelding plakken  •  Esc annuleren",
        "err_invalid_url": "Ongeldig API-adres. Pas het aan in Instellingen.", "err_empty": "Leeg antwoord van de server.",
        "err_invalid_response": "Ongeldig antwoord van de server:", "err_connection": "Verbindingsfout: {err}",
        "err_unexpected": "Onverwachte fout: {err}", "server_error_prefix": "Serverfout: ",
        "hint_zoom": "Wiel: zoom", "no_clipboard_image": "Geen afbeelding op het klembord.",
        "save_image": "Afbeelding opslaan", "saved": "Opgeslagen ✓", "err_save": "Opslaan mislukt",
    },
    "uk": {
        "settings_title": "Налаштування Chashm",
        "settings_hint": "Працює з будь-яким візуальним API, сумісним з OpenAI, наприклад GapGPT. Ключ зберігається лише на цьому комп'ютері.",
        "lbl_base_url": "Базова URL-адреса API", "lbl_api_key": "API-ключ", "lbl_model": "Модель",
        "lbl_ui_lang": "Мова інтерфейсу", "lbl_answer_lang": "Мова відповіді",
        "lang_auto": "Авто (як у моєму повідомленні)", "key_saved_prefix": "Збережено: ",
        "model_placeholder": "напр. gpt-4o-mini", "fetch_models": "Отримати моделі", "save": "Зберегти",
        "status_enter_key_first": "Спершу введіть API-ключ.", "status_invalid_url": "Недійсна адреса API.",
        "status_url_scheme": "Адреса має починатися з http:// або https://", "status_fetching": "Отримання моделей…",
        "status_models_count": "Отримано моделей: {n}",
        "status_no_models": "Моделі не отримано; можна ввести назву вручну.",
        "status_pick_model": "Виберіть модель.", "status_enter_key": "Введіть API-ключ.",
        "app_name": "Chashm", "chip_what": "Що це?", "chip_read": "Прочитати текст", "chip_translate": "Перекласти",
        "chip_details": "Деталі", "chip_summarize": "Підсумувати", "input_placeholder": "Введіть запитання…",
        "send": "Надіслати", "rescan": "Нове виділення", "settings": "Налаштування",
        "copy_answer": "Копіювати відповідь", "copy_image": "Копіювати зображення", "retry": "Спробувати ще раз",
        "copied": "Скопійовано ✓", "copied_img": "Зображення скопійовано ✓", "waiting": "Chashm спостерігає…",
        "no_answer": "(Відповідь не отримано)", "error_prefix": "Помилка: ",
        "prompt_initial": "Проаналізуй це зображення: що це і що на ньому видно?",
        "prompt_what": "Що це? Опиши зрозуміло.",
        "prompt_read": "Прочитай і дослівно запиши весь текст на зображенні.",
        "prompt_translate": "Переклади весь текст на зображенні мовою: {lang}.",
        "prompt_details": "Детально поясни це зображення: усе важливе та будь-які незвичайні деталі.",
        "prompt_summarize": "Підсумуй зміст цього зображення кількома чіткими пунктами.",
        "topbar_sub": "Виберіть область екрана", "hint_selecting": "Відпустіть, щоб Chashm проаналізував…",
        "hint_analyzing": "Аналіз вибраної області…",
        "hint_idle": "Потягніть, щоб проаналізувати  •  Ctrl+A увесь екран  •  Ctrl+V вставити зображення  •  Esc скасувати",
        "err_invalid_url": "Недійсна адреса API. Виправте в Налаштуваннях.", "err_empty": "Порожня відповідь від сервера.",
        "err_invalid_response": "Недійсна відповідь сервера:", "err_connection": "Помилка з'єднання: {err}",
        "err_unexpected": "Неочікувана помилка: {err}", "server_error_prefix": "Помилка сервера: ",
        "hint_zoom": "Колесо: масштаб", "no_clipboard_image": "У буфері обміну немає зображення.",
        "save_image": "Зберегти зображення", "saved": "Збережено ✓", "err_save": "Не вдалося зберегти",
    },
    "he": {
        "settings_title": "הגדרות Chashm",
        "settings_hint": "עובד עם כל API ראייה תואם OpenAI, למשל GapGPT. המפתח נשמר רק במחשב הזה.",
        "lbl_base_url": "כתובת BASE של API", "lbl_api_key": "מפתח API", "lbl_model": "מודל",
        "lbl_ui_lang": "שפת הממשק", "lbl_answer_lang": "שפת התשובה",
        "lang_auto": "אוטומטי (כמו ההודעה שלי)", "key_saved_prefix": "שמור: ",
        "model_placeholder": "למשל gpt-4o-mini", "fetch_models": "הבא מודלים", "save": "שמור",
        "status_enter_key_first": "קודם הזן מפתח API.", "status_invalid_url": "כתובת API לא תקינה.",
        "status_url_scheme": "הכתובת חייבת להתחיל ב-http:// או https://", "status_fetching": "מביא מודלים…",
        "status_models_count": "{n} מודלים הובאו",
        "status_no_models": "לא הוחזרו מודלים; אפשר להקליד את שם המודל ידנית.",
        "status_pick_model": "בחר מודל.", "status_enter_key": "הזן מפתח API.",
        "app_name": "Chashm", "chip_what": "מה זה?", "chip_read": "קרא את הטקסט", "chip_translate": "תרגם",
        "chip_details": "פרטים מלאים", "chip_summarize": "סכם", "input_placeholder": "כתוב את השאלה שלך…",
        "send": "שלח", "rescan": "בחירה חדשה", "settings": "הגדרות",
        "copy_answer": "העתק תשובה", "copy_image": "העתק תמונה", "retry": "נסה שוב",
        "copied": "הועתק ✓", "copied_img": "התמונה הועתקה ✓", "waiting": "Chashm מתבונן…",
        "no_answer": "(לא התקבלה תשובה)", "error_prefix": "שגיאה: ",
        "prompt_initial": "נתח את התמונה: מה זה ומה רואים בה?",
        "prompt_what": "מה זה? תאר בבירור.",
        "prompt_read": "קרא ותמלל מילה במילה את כל הטקסט בתמונה.",
        "prompt_translate": "תרגם את כל הטקסט בתמונה ל{lang}.",
        "prompt_details": "הסבר את התמונה בפירוט: כל מה שחשוב וכל פרט חריג.",
        "prompt_summarize": "סכם את תוכן התמונה בכמה נקודות ברורות.",
        "topbar_sub": "בחר אזור במסך", "hint_selecting": "שחרר כדי ש-Chashm ינתח…",
        "hint_analyzing": "מנתח את האזור הנבחר…",
        "hint_idle": "גרר לניתוח  •  Ctrl+A מסך מלא  •  Ctrl+V הדבקת תמונה  •  Esc ביטול",
        "err_invalid_url": "כתובת API לא תקינה. תקן בהגדרות.", "err_empty": "תשובה ריקה מהשרת.",
        "err_invalid_response": "תשובה לא תקינה מהשרת:", "err_connection": "שגיאת חיבור: {err}",
        "err_unexpected": "שגיאה בלתי צפויה: {err}", "server_error_prefix": "שגיאת שרת: ",
        "hint_zoom": "גלגלת: זום", "no_clipboard_image": "אין תמונה בלוח.",
        "save_image": "שמור תמונה", "saved": "נשמר ✓", "err_save": "השמירה נכשלה",
    },
    "ur": {
        "settings_title": "چشم کی ترتیبات",
        "settings_hint": "کسی بھی OpenAI کے مطابق ویژن API کے ساتھ کام کرتا ہے، مثلاً GapGPT۔ کلید صرف اسی کمپیوٹر پر محفوظ ہوتی ہے۔",
        "lbl_base_url": "API بیس URL", "lbl_api_key": "API کلید", "lbl_model": "ماڈل",
        "lbl_ui_lang": "انٹرفیس کی زبان", "lbl_answer_lang": "جواب کی زبان",
        "lang_auto": "خودکار (میرے پیغام کے مطابق)", "key_saved_prefix": "محفوظ: ",
        "model_placeholder": "مثلاً gpt-4o-mini", "fetch_models": "ماڈلز حاصل کریں", "save": "محفوظ کریں",
        "status_enter_key_first": "پہلے API کلید درج کریں۔", "status_invalid_url": "API پتہ درست نہیں۔",
        "status_url_scheme": "پتہ http:// یا https:// سے شروع ہونا چاہیے", "status_fetching": "ماڈلز حاصل ہو رہے ہیں…",
        "status_models_count": "{n} ماڈلز ملے",
        "status_no_models": "کوئی ماڈل نہیں ملا؛ آپ ماڈل کا نام خود لکھ سکتے ہیں۔",
        "status_pick_model": "ایک ماڈل منتخب کریں۔", "status_enter_key": "API کلید درج کریں۔",
        "app_name": "Chashm", "chip_what": "یہ کیا ہے؟", "chip_read": "متن پڑھیں", "chip_translate": "ترجمہ کریں",
        "chip_details": "مکمل تفصیل", "chip_summarize": "خلاصہ کریں", "input_placeholder": "اپنا سوال لکھیں…",
        "send": "بھیجیں", "rescan": "نیا انتخاب", "settings": "ترتیبات",
        "copy_answer": "جواب کاپی کریں", "copy_image": "تصویر کاپی کریں", "retry": "دوبارہ کوشش کریں",
        "copied": "کاپی ہو گیا ✓", "copied_img": "تصویر کاپی ہو گئی ✓", "waiting": "چشم دیکھ رہا ہے…",
        "no_answer": "(کوئی جواب موصول نہیں ہوا)", "error_prefix": "خرابی: ",
        "prompt_initial": "اس تصویر کا تجزیہ کریں: یہ کیا ہے اور اس میں کیا نظر آتا ہے؟",
        "prompt_what": "یہ کیا ہے؟ واضح طور پر بتائیں۔",
        "prompt_read": "تصویر میں موجود تمام متن پڑھیں اور جیسے کا ویسے لکھیں۔",
        "prompt_translate": "تصویر کے تمام متن کا {lang} میں ترجمہ کریں۔",
        "prompt_details": "اس تصویر کی مکمل تفصیل بتائیں: ہر اہم چیز اور کوئی بھی غیر معمولی تفصیل۔",
        "prompt_summarize": "اس تصویر کے مواد کا چند واضح نکات میں خلاصہ کریں۔",
        "topbar_sub": "اسکرین کا ایک حصہ منتخب کریں", "hint_selecting": "چشم کے تجزیے کے لیے چھوڑ دیں…",
        "hint_analyzing": "منتخب حصے کا تجزیہ ہو رہا ہے…",
        "hint_idle": "تجزیے کے لیے گھسیٹیں  •  Ctrl+A پوری اسکرین  •  Ctrl+V تصویر چسپاں کریں  •  Esc منسوخ",
        "err_invalid_url": "API پتہ درست نہیں۔ ترتیبات میں درست کریں۔", "err_empty": "سرور سے خالی جواب ملا۔",
        "err_invalid_response": "سرور سے غلط جواب:", "err_connection": "کنکشن کی خرابی: {err}",
        "err_unexpected": "غیر متوقع خرابی: {err}", "server_error_prefix": "سرور کی خرابی: ",
        "hint_zoom": "وہیل: زوم", "no_clipboard_image": "کلپ بورڈ میں کوئی تصویر نہیں۔",
        "save_image": "تصویر محفوظ کریں", "saved": "محفوظ ہو گیا ✓", "err_save": "محفوظ نہیں ہو سکی",
    },
    "ko": {
        "settings_title": "Chashm 설정",
        "settings_hint": "OpenAI 호환 비전 API(예: GapGPT)와 함께 작동합니다. 키는 이 컴퓨터에만 저장됩니다.",
        "lbl_base_url": "API 기본 URL", "lbl_api_key": "API 키", "lbl_model": "모델",
        "lbl_ui_lang": "인터페이스 언어", "lbl_answer_lang": "답변 언어",
        "lang_auto": "자동 (내 메시지와 같은 언어)", "key_saved_prefix": "저장됨: ",
        "model_placeholder": "예: gpt-4o-mini", "fetch_models": "모델 가져오기", "save": "저장",
        "status_enter_key_first": "먼저 API 키를 입력하세요.", "status_invalid_url": "잘못된 API 주소입니다.",
        "status_url_scheme": "주소는 http:// 또는 https://로 시작해야 합니다", "status_fetching": "모델 가져오는 중…",
        "status_models_count": "{n}개 모델을 가져왔습니다",
        "status_no_models": "반환된 모델이 없습니다. 모델 이름을 직접 입력할 수 있습니다.",
        "status_pick_model": "모델을 선택하세요.", "status_enter_key": "API 키를 입력하세요.",
        "app_name": "Chashm", "chip_what": "이게 뭐야?", "chip_read": "텍스트 읽기", "chip_translate": "번역",
        "chip_details": "자세히 설명", "chip_summarize": "요약", "input_placeholder": "질문을 입력하세요…",
        "send": "보내기", "rescan": "새로 선택", "settings": "설정",
        "copy_answer": "답변 복사", "copy_image": "이미지 복사", "retry": "다시 시도",
        "copied": "복사됨 ✓", "copied_img": "이미지 복사됨 ✓", "waiting": "Chashm이 살펴보는 중…",
        "no_answer": "(응답을 받지 못했습니다)", "error_prefix": "오류: ",
        "prompt_initial": "이 이미지를 분석해 줘: 무엇이고 무엇이 보이니?",
        "prompt_what": "이것은 무엇인가요? 명확하게 설명해 주세요.",
        "prompt_read": "이미지의 모든 텍스트를 읽고 그대로 옮겨 적어 주세요.",
        "prompt_translate": "이미지의 모든 텍스트를 {lang}(으)로 번역해 주세요.",
        "prompt_details": "이 이미지를 자세히 설명해 주세요: 중요한 모든 것과 특이한 세부 사항까지.",
        "prompt_summarize": "이 이미지의 내용을 명확한 몇 가지 요점으로 요약해 주세요.",
        "topbar_sub": "화면에서 영역을 선택하세요", "hint_selecting": "놓으면 Chashm이 분석합니다…",
        "hint_analyzing": "선택한 영역을 분석하는 중…",
        "hint_idle": "드래그하여 분석  •  Ctrl+A 전체 화면  •  Ctrl+V 이미지 붙여넣기  •  Esc 취소",
        "err_invalid_url": "API 주소가 잘못되었습니다. 설정에서 수정하세요.", "err_empty": "서버에서 빈 응답을 받았습니다.",
        "err_invalid_response": "서버의 응답이 잘못되었습니다:", "err_connection": "연결 오류: {err}",
        "err_unexpected": "예기치 않은 오류: {err}", "server_error_prefix": "서버 오류: ",
        "hint_zoom": "휠: 확대/축소", "no_clipboard_image": "클립보드에 이미지가 없습니다.",
        "save_image": "이미지 저장", "saved": "저장됨 ✓", "err_save": "저장하지 못했습니다",
    },
})

# Strings for the Chashm account / subscription (service) mode.
_ACCOUNT_KEYS = {
    "en": {
        "mode_label": "Connection",
        "mode_byok": "My own API key (BYOK)",
        "mode_service": "Chashm account (subscription)",
        "server_url_label": "Chashm server URL",
        "service_account_label": "Account",
        "service_identifier": "Username or email",
        "service_password": "Password",
        "service_login": "Sign in",
        "service_logout": "Sign out",
        "service_login_ok": "Signed in as {name}",
        "service_quota": "Plan: {plan} · {remaining} of {limit} searches left",
        "service_not_logged_in": "Not signed in to a Chashm server.",
        "service_need_login": "Sign in to your Chashm account first.",
        "status_server_invalid": "Invalid server URL.",
        "status_logging_in": "Signing in…",
        "err_service_auth": "Your session has expired. Open Settings and sign in again.",
        "err_account_disabled": "This account has been disabled. Contact support.",
        "err_quota_exceeded": "Your search quota is finished. Upgrade your plan in the Chashm panel: {url}",
        "err_service_unreachable": "Could not reach the Chashm server: {err}",
        "err_invalid_credentials": "Wrong username/email or password.",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "Too many attempts. Please try again later.",
        "err_login_failed": "Sign-in failed: {err}",
        "upgrade_hint": "Manage your subscription and payments in the web panel: {url}",
        "plan_free": "Free",
        "plan_plus": "Plus",
        "plan_pro": "Pro",
    },
    "fa": {
        "mode_label": "روش اتصال",
        "mode_byok": "کلید API خودم (BYOK)",
        "mode_service": "حساب چشم (اشتراک)",
        "server_url_label": "آدرس سرور چشم",
        "service_account_label": "حساب کاربری",
        "service_identifier": "نام کاربری یا ایمیل",
        "service_password": "گذرواژه",
        "service_login": "ورود",
        "service_logout": "خروج",
        "service_login_ok": "وارد شده به‌عنوان {name}",
        "service_quota": "طرح: {plan} · {remaining} از {limit} جست‌وجو باقی مانده",
        "service_not_logged_in": "به هیچ سرور چشمی وارد نشده‌اید.",
        "service_need_login": "ابتدا وارد حساب چشم خود شوید.",
        "status_server_invalid": "آدرس سرور نامعتبر است.",
        "status_logging_in": "در حال ورود…",
        "err_service_auth": "نشست شما منقضی شده است. تنظیمات را باز کنید و دوباره وارد شوید.",
        "err_account_disabled": "این حساب غیرفعال شده است. با پشتیبانی تماس بگیرید.",
        "err_quota_exceeded": "سهمیهٔ جست‌وجوی شما تمام شده است. طرح خود را در پنل چشم ارتقا دهید: {url}",
        "err_service_unreachable": "اتصال به سرور چشم برقرار نشد: {err}",
        "err_invalid_credentials": "نام کاربری/ایمیل یا گذرواژه نادرست است.",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "تلاش‌های بیش از حد. لطفاً بعداً دوباره امتحان کنید.",
        "err_login_failed": "ورود ناموفق بود: {err}",
        "upgrade_hint": "اشتراک و پرداخت‌ها را در پنل وب مدیریت کنید: {url}",
        "plan_free": "رایگان",
        "plan_plus": "پلاس",
        "plan_pro": "حرفه‌ای",
    },
    "ar": {
        "mode_label": "طريقة الاتصال",
        "mode_byok": "مفتاح API الخاص بي (BYOK)",
        "mode_service": "حساب «چشم» (اشتراك)",
        "server_url_label": "عنوان خادم «چشم»",
        "service_account_label": "الحساب",
        "service_identifier": "اسم المستخدم أو البريد الإلكتروني",
        "service_password": "كلمة المرور",
        "service_login": "تسجيل الدخول",
        "service_logout": "تسجيل الخروج",
        "service_login_ok": "تم تسجيل الدخول باسم {name}",
        "service_quota": "الخطة: {plan} · بقي {remaining} من {limit} عمليات بحث",
        "service_not_logged_in": "لم تسجّل الدخول إلى أي خادم «چشم».",
        "service_need_login": "سجّل الدخول إلى حساب «چشم» أولاً.",
        "status_server_invalid": "عنوان الخادم غير صالح.",
        "status_logging_in": "جارٍ تسجيل الدخول…",
        "err_service_auth": "انتهت صلاحية جلستك. افتح الإعدادات وسجّل الدخول مرة أخرى.",
        "err_account_disabled": "تم تعطيل هذا الحساب. تواصل مع الدعم.",
        "err_quota_exceeded": "انتهت حصة البحث لديك. قم بترقية خطتك في لوحة «چشم»: {url}",
        "err_service_unreachable": "تعذّر الوصول إلى خادم «چشم»: {err}",
        "err_invalid_credentials": "اسم المستخدم/البريد أو كلمة المرور غير صحيحة.",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "محاولات كثيرة جداً. حاول مرة أخرى لاحقاً.",
        "err_login_failed": "فشل تسجيل الدخول: {err}",
        "upgrade_hint": "أدر اشتراكك ومدفوعاتك من لوحة الويب: {url}",
        "plan_free": "مجاني",
        "plan_plus": "بلس",
        "plan_pro": "برو",
    },
    "tr": {
        "mode_label": "Bağlantı",
        "mode_byok": "Kendi API anahtarım (BYOK)",
        "mode_service": "Chashm hesabı (abonelik)",
        "server_url_label": "Chashm sunucu adresi",
        "service_account_label": "Hesap",
        "service_identifier": "Kullanıcı adı veya e-posta",
        "service_password": "Parola",
        "service_login": "Giriş yap",
        "service_logout": "Çıkış yap",
        "service_login_ok": "{name} olarak giriş yapıldı",
        "service_quota": "Plan: {plan} · {limit} aramadan {remaining} tanesi kaldı",
        "service_not_logged_in": "Hiçbir Chashm sunucusuna giriş yapılmadı.",
        "service_need_login": "Önce Chashm hesabınıza giriş yapın.",
        "status_server_invalid": "Geçersiz sunucu adresi.",
        "status_logging_in": "Giriş yapılıyor…",
        "err_service_auth": "Oturumunuzun süresi doldu. Ayarları açıp yeniden giriş yapın.",
        "err_account_disabled": "Bu hesap devre dışı bırakıldı. Destekle iletişime geçin.",
        "err_quota_exceeded": "Arama kotanız doldu. Planınızı Chashm panelinden yükseltin: {url}",
        "err_service_unreachable": "Chashm sunucusuna ulaşılamadı: {err}",
        "err_invalid_credentials": "Kullanıcı adı/e-posta veya parola yanlış.",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "Çok fazla deneme. Lütfen daha sonra tekrar deneyin.",
        "err_login_failed": "Giriş başarısız: {err}",
        "upgrade_hint": "Aboneliğinizi ve ödemelerinizi web panelinden yönetin: {url}",
        "plan_free": "Ücretsiz",
        "plan_plus": "Plus",
        "plan_pro": "Pro",
    },
    "ru": {
        "mode_label": "Подключение",
        "mode_byok": "Свой API-ключ (BYOK)",
        "mode_service": "Аккаунт Chashm (подписка)",
        "server_url_label": "Адрес сервера Chashm",
        "service_account_label": "Аккаунт",
        "service_identifier": "Имя пользователя или эл. почта",
        "service_password": "Пароль",
        "service_login": "Войти",
        "service_logout": "Выйти",
        "service_login_ok": "Вы вошли как {name}",
        "service_quota": "Тариф: {plan} · осталось {remaining} из {limit} поисков",
        "service_not_logged_in": "Вход на сервер Chashm не выполнен.",
        "service_need_login": "Сначала войдите в аккаунт Chashm.",
        "status_server_invalid": "Неверный адрес сервера.",
        "status_logging_in": "Вход…",
        "err_service_auth": "Сессия истекла. Откройте настройки и войдите снова.",
        "err_account_disabled": "Аккаунт отключён. Обратитесь в поддержку.",
        "err_quota_exceeded": "Лимит поисков исчерпан. Повысьте тариф в панели Chashm: {url}",
        "err_service_unreachable": "Не удалось связаться с сервером Chashm: {err}",
        "err_invalid_credentials": "Неверное имя пользователя/почта или пароль.",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "Слишком много попыток. Повторите позже.",
        "err_login_failed": "Ошибка входа: {err}",
        "upgrade_hint": "Управляйте подпиской и платежами в веб-панели: {url}",
        "plan_free": "Бесплатный",
        "plan_plus": "Плюс",
        "plan_pro": "Про",
    },
    "zh": {
        "mode_label": "连接方式",
        "mode_byok": "自己的 API 密钥（BYOK）",
        "mode_service": "Chashm 账户（订阅）",
        "server_url_label": "Chashm 服务器地址",
        "service_account_label": "账户",
        "service_identifier": "用户名或邮箱",
        "service_password": "密码",
        "service_login": "登录",
        "service_logout": "退出登录",
        "service_login_ok": "已登录为 {name}",
        "service_quota": "套餐：{plan} · 剩余 {remaining}/{limit} 次搜索",
        "service_not_logged_in": "尚未登录任何 Chashm 服务器。",
        "service_need_login": "请先登录您的 Chashm 账户。",
        "status_server_invalid": "服务器地址无效。",
        "status_logging_in": "正在登录…",
        "err_service_auth": "会话已过期。请打开设置并重新登录。",
        "err_account_disabled": "此账户已被停用。请联系客服。",
        "err_quota_exceeded": "搜索额度已用完。请在 Chashm 面板升级套餐：{url}",
        "err_service_unreachable": "无法连接 Chashm 服务器：{err}",
        "err_invalid_credentials": "用户名/邮箱或密码错误。",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "尝试次数过多。请稍后再试。",
        "err_login_failed": "登录失败：{err}",
        "upgrade_hint": "在网页面板管理订阅和付款：{url}",
        "plan_free": "免费",
        "plan_plus": "Plus",
        "plan_pro": "Pro",
    },
    "ja": {
        "mode_label": "接続方法",
        "mode_byok": "自分の API キー（BYOK）",
        "mode_service": "Chashm アカウント（サブスクリプション）",
        "server_url_label": "Chashm サーバー URL",
        "service_account_label": "アカウント",
        "service_identifier": "ユーザー名またはメールアドレス",
        "service_password": "パスワード",
        "service_login": "ログイン",
        "service_logout": "ログアウト",
        "service_login_ok": "{name} としてログイン中",
        "service_quota": "プラン：{plan} · 検索残り {remaining}/{limit} 回",
        "service_not_logged_in": "Chashm サーバーにログインしていません。",
        "service_need_login": "先に Chashm アカウントにログインしてください。",
        "status_server_invalid": "サーバー URL が無効です。",
        "status_logging_in": "ログイン中…",
        "err_service_auth": "セッションの有効期限が切れました。設定を開いて再度ログインしてください。",
        "err_account_disabled": "このアカウントは無効になっています。サポートに連絡してください。",
        "err_quota_exceeded": "検索上限に達しました。Chashm パネルでプランをアップグレードしてください：{url}",
        "err_service_unreachable": "Chashm サーバーに接続できませんでした：{err}",
        "err_invalid_credentials": "ユーザー名／メールまたはパスワードが正しくありません。",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "試行回数が多すぎます。しばらくしてから再度お試しください。",
        "err_login_failed": "ログインに失敗しました：{err}",
        "upgrade_hint": "サブスクリプションと支払いはウェブパネルで管理できます：{url}",
        "plan_free": "無料",
        "plan_plus": "Plus",
        "plan_pro": "Pro",
    },
    "ko": {
        "mode_label": "연결 방식",
        "mode_byok": "내 API 키 (BYOK)",
        "mode_service": "Chashm 계정 (구독)",
        "server_url_label": "Chashm 서버 주소",
        "service_account_label": "계정",
        "service_identifier": "사용자 이름 또는 이메일",
        "service_password": "비밀번호",
        "service_login": "로그인",
        "service_logout": "로그아웃",
        "service_login_ok": "{name}(으)로 로그인됨",
        "service_quota": "요금제: {plan} · 검색 {limit}회 중 {remaining}회 남음",
        "service_not_logged_in": "Chashm 서버에 로그인하지 않았습니다.",
        "service_need_login": "먼저 Chashm 계정에 로그인하세요.",
        "status_server_invalid": "서버 주소가 잘못되었습니다.",
        "status_logging_in": "로그인 중…",
        "err_service_auth": "세션이 만료되었습니다. 설정을 열고 다시 로그인하세요.",
        "err_account_disabled": "이 계정은 비활성화되었습니다. 고객 지원에 문의하세요.",
        "err_quota_exceeded": "검색 할당량을 모두 사용했습니다. Chashm 패널에서 요금제를 업그레이드하세요: {url}",
        "err_service_unreachable": "Chashm 서버에 연결할 수 없습니다: {err}",
        "err_invalid_credentials": "사용자 이름/이메일 또는 비밀번호가 올바르지 않습니다.",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "시도가 너무 많습니다. 잠시 후 다시 시도하세요.",
        "err_login_failed": "로그인 실패: {err}",
        "upgrade_hint": "웹 패널에서 구독과 결제를 관리하세요: {url}",
        "plan_free": "무료",
        "plan_plus": "Plus",
        "plan_pro": "Pro",
    },
    "es": {
        "mode_label": "Conexión",
        "mode_byok": "Mi propia clave API (BYOK)",
        "mode_service": "Cuenta de Chashm (suscripción)",
        "server_url_label": "URL del servidor Chashm",
        "service_account_label": "Cuenta",
        "service_identifier": "Usuario o correo electrónico",
        "service_password": "Contraseña",
        "service_login": "Iniciar sesión",
        "service_logout": "Cerrar sesión",
        "service_login_ok": "Sesión iniciada como {name}",
        "service_quota": "Plan: {plan} · quedan {remaining} de {limit} búsquedas",
        "service_not_logged_in": "No has iniciado sesión en ningún servidor Chashm.",
        "service_need_login": "Primero inicia sesión en tu cuenta de Chashm.",
        "status_server_invalid": "URL de servidor no válida.",
        "status_logging_in": "Iniciando sesión…",
        "err_service_auth": "Tu sesión ha caducado. Abre Ajustes e inicia sesión de nuevo.",
        "err_account_disabled": "Esta cuenta está deshabilitada. Contacta con soporte.",
        "err_quota_exceeded": "Se agotó tu cuota de búsquedas. Mejora tu plan en el panel de Chashm: {url}",
        "err_service_unreachable": "No se pudo conectar con el servidor Chashm: {err}",
        "err_invalid_credentials": "Usuario/correo o contraseña incorrectos.",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "Demasiados intentos. Inténtalo de nuevo más tarde.",
        "err_login_failed": "Error al iniciar sesión: {err}",
        "upgrade_hint": "Gestiona tu suscripción y pagos en el panel web: {url}",
        "plan_free": "Gratis",
        "plan_plus": "Plus",
        "plan_pro": "Pro",
    },
    "fr": {
        "mode_label": "Connexion",
        "mode_byok": "Ma propre clé API (BYOK)",
        "mode_service": "Compte Chashm (abonnement)",
        "server_url_label": "URL du serveur Chashm",
        "service_account_label": "Compte",
        "service_identifier": "Nom d'utilisateur ou e-mail",
        "service_password": "Mot de passe",
        "service_login": "Se connecter",
        "service_logout": "Se déconnecter",
        "service_login_ok": "Connecté en tant que {name}",
        "service_quota": "Forfait : {plan} · {remaining} recherches restantes sur {limit}",
        "service_not_logged_in": "Connectez-vous à un serveur Chashm.",
        "service_need_login": "Connectez-vous d'abord à votre compte Chashm.",
        "status_server_invalid": "URL du serveur invalide.",
        "status_logging_in": "Connexion…",
        "err_service_auth": "Votre session a expiré. Ouvrez les paramètres et reconnectez-vous.",
        "err_account_disabled": "Ce compte est désactivé. Contactez le support.",
        "err_quota_exceeded": "Votre quota de recherches est épuisé. Passez à un forfait supérieur dans le panneau Chashm : {url}",
        "err_service_unreachable": "Impossible de joindre le serveur Chashm : {err}",
        "err_invalid_credentials": "Nom d'utilisateur/e-mail ou mot de passe incorrect.",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "Trop de tentatives. Réessayez plus tard.",
        "err_login_failed": "Échec de la connexion : {err}",
        "upgrade_hint": "Gérez votre abonnement et vos paiements dans le panneau web : {url}",
        "plan_free": "Gratuit",
        "plan_plus": "Plus",
        "plan_pro": "Pro",
    },
    "de": {
        "mode_label": "Verbindung",
        "mode_byok": "Eigener API-Schlüssel (BYOK)",
        "mode_service": "Chashm-Konto (Abonnement)",
        "server_url_label": "Chashm-Server-URL",
        "service_account_label": "Konto",
        "service_identifier": "Benutzername oder E-Mail",
        "service_password": "Passwort",
        "service_login": "Anmelden",
        "service_logout": "Abmelden",
        "service_login_ok": "Angemeldet als {name}",
        "service_quota": "Tarif: {plan} · {remaining} von {limit} Suchen übrig",
        "service_not_logged_in": "Bei keinem Chashm-Server angemeldet.",
        "service_need_login": "Melde dich zuerst bei deinem Chashm-Konto an.",
        "status_server_invalid": "Ungültige Server-URL.",
        "status_logging_in": "Anmeldung läuft…",
        "err_service_auth": "Deine Sitzung ist abgelaufen. Öffne die Einstellungen und melde dich erneut an.",
        "err_account_disabled": "Dieses Konto wurde deaktiviert. Wende dich an den Support.",
        "err_quota_exceeded": "Dein Suchkontingent ist aufgebraucht. Plane dein Abo im Chashm-Panel hoch: {url}",
        "err_service_unreachable": "Chashm-Server nicht erreichbar: {err}",
        "err_invalid_credentials": "Benutzername/E-Mail oder Passwort ist falsch.",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "Zu viele Versuche. Bitte versuche es später erneut.",
        "err_login_failed": "Anmeldung fehlgeschlagen: {err}",
        "upgrade_hint": "Verwalte Abo und Zahlungen im Webpanel: {url}",
        "plan_free": "Kostenlos",
        "plan_plus": "Plus",
        "plan_pro": "Pro",
    },
    "it": {
        "mode_label": "Connessione",
        "mode_byok": "La mia chiave API (BYOK)",
        "mode_service": "Account Chashm (abbonamento)",
        "server_url_label": "URL del server Chashm",
        "service_account_label": "Account",
        "service_identifier": "Nome utente o email",
        "service_password": "Password",
        "service_login": "Accedi",
        "service_logout": "Esci",
        "service_login_ok": "Accesso come {name}",
        "service_quota": "Piano: {plan} · {remaining} ricerche rimaste su {limit}",
        "service_not_logged_in": "Non hai effettuato l'accesso a nessun server Chashm.",
        "service_need_login": "Accedi prima al tuo account Chashm.",
        "status_server_invalid": "URL del server non valido.",
        "status_logging_in": "Accesso in corso…",
        "err_service_auth": "La sessione è scaduta. Apri le impostazioni e accedi di nuovo.",
        "err_account_disabled": "Questo account è disattivato. Contatta l'assistenza.",
        "err_quota_exceeded": "Quota di ricerche esaurita. Passa a un piano superiore nel pannello Chashm: {url}",
        "err_service_unreachable": "Impossibile raggiungere il server Chashm: {err}",
        "err_invalid_credentials": "Nome utente/email o password errati.",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "Troppi tentativi. Riprova più tardi.",
        "err_login_failed": "Accesso non riuscito: {err}",
        "upgrade_hint": "Gestisci abbonamento e pagamenti nel pannello web: {url}",
        "plan_free": "Gratuito",
        "plan_plus": "Plus",
        "plan_pro": "Pro",
    },
    "pt": {
        "mode_label": "Ligação",
        "mode_byok": "A minha chave API (BYOK)",
        "mode_service": "Conta Chashm (subscrição)",
        "server_url_label": "URL do servidor Chashm",
        "service_account_label": "Conta",
        "service_identifier": "Utilizador ou e-mail",
        "service_password": "Palavra-passe",
        "service_login": "Iniciar sessão",
        "service_logout": "Terminar sessão",
        "service_login_ok": "Sessão iniciada como {name}",
        "service_quota": "Plano: {plan} · restam {remaining} de {limit} pesquisas",
        "service_not_logged_in": "Sem sessão iniciada em nenhum servidor Chashm.",
        "service_need_login": "Inicie sessão na sua conta Chashm primeiro.",
        "status_server_invalid": "URL do servidor inválido.",
        "status_logging_in": "A iniciar sessão…",
        "err_service_auth": "A sua sessão expirou. Abra as definições e inicie sessão novamente.",
        "err_account_disabled": "Esta conta foi desativada. Contacte o suporte.",
        "err_quota_exceeded": "A sua quota de pesquisas terminou. Faça upgrade do plano no painel Chashm: {url}",
        "err_service_unreachable": "Não foi possível contactar o servidor Chashm: {err}",
        "err_invalid_credentials": "Utilizador/e-mail ou palavra-passe incorretos.",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "Demasiadas tentativas. Tente novamente mais tarde.",
        "err_login_failed": "Falha ao iniciar sessão: {err}",
        "upgrade_hint": "Gerir a subscrição e os pagamentos no painel web: {url}",
        "plan_free": "Gratuito",
        "plan_plus": "Plus",
        "plan_pro": "Pro",
    },
    "hi": {
        "mode_label": "कनेक्शन",
        "mode_byok": "मेरी अपनी API कुंजी (BYOK)",
        "mode_service": "Chashm खाता (सदस्यता)",
        "server_url_label": "Chashm सर्वर URL",
        "service_account_label": "खाता",
        "service_identifier": "उपयोगकर्ता नाम या ईमेल",
        "service_password": "पासवर्ड",
        "service_login": "साइन इन करें",
        "service_logout": "साइन आउट करें",
        "service_login_ok": "{name} के रूप में साइन इन",
        "service_quota": "प्लान: {plan} · {limit} में से {remaining} खोजें शेष",
        "service_not_logged_in": "किसी Chashm सर्वर में साइन इन नहीं हैं।",
        "service_need_login": "पहले अपने Chashm खाते में साइन इन करें।",
        "status_server_invalid": "सर्वर URL अमान्य है।",
        "status_logging_in": "साइन इन हो रहा है…",
        "err_service_auth": "आपका सत्र समाप्त हो गया है। सेटिंग्स खोलें और फिर से साइन इन करें।",
        "err_account_disabled": "यह खाता अक्षम कर दिया गया है। सहायता से संपर्क करें।",
        "err_quota_exceeded": "आपकी खोज कोटा समाप्त हो गई है। Chashm पैनल में अपना प्लान अपग्रेड करें: {url}",
        "err_service_unreachable": "Chashm सर्वर से संपर्क नहीं हो सका: {err}",
        "err_invalid_credentials": "उपयोगकर्ता नाम/ईमेल या पासवर्ड गलत है।",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "बहुत अधिक प्रयास। कृपया बाद में पुनः प्रयास करें।",
        "err_login_failed": "साइन इन विफल: {err}",
        "upgrade_hint": "वेब पैनल में अपनी सदस्यता और भुगतान प्रबंधित करें: {url}",
        "plan_free": "मुफ़्त",
        "plan_plus": "प्लस",
        "plan_pro": "प्रो",
    },
    "id": {
        "mode_label": "Koneksi",
        "mode_byok": "Kunci API saya sendiri (BYOK)",
        "mode_service": "Akun Chashm (langganan)",
        "server_url_label": "URL server Chashm",
        "service_account_label": "Akun",
        "service_identifier": "Nama pengguna atau email",
        "service_password": "Kata sandi",
        "service_login": "Masuk",
        "service_logout": "Keluar",
        "service_login_ok": "Masuk sebagai {name}",
        "service_quota": "Paket: {plan} · tersisa {remaining} dari {limit} pencarian",
        "service_not_logged_in": "Belum masuk ke server Chashm mana pun.",
        "service_need_login": "Masuk ke akun Chashm Anda terlebih dahulu.",
        "status_server_invalid": "URL server tidak valid.",
        "status_logging_in": "Sedang masuk…",
        "err_service_auth": "Sesi Anda telah berakhir. Buka Pengaturan dan masuk kembali.",
        "err_account_disabled": "Akun ini dinonaktifkan. Hubungi dukungan.",
        "err_quota_exceeded": "Kuota pencarian Anda habis. Tingkatkan paket Anda di panel Chashm: {url}",
        "err_service_unreachable": "Tidak dapat menghubungi server Chashm: {err}",
        "err_invalid_credentials": "Nama pengguna/email atau kata sandi salah.",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "Terlalu banyak percobaan. Coba lagi nanti.",
        "err_login_failed": "Gagal masuk: {err}",
        "upgrade_hint": "Kelola langganan dan pembayaran Anda di panel web: {url}",
        "plan_free": "Gratis",
        "plan_plus": "Plus",
        "plan_pro": "Pro",
    },
    "nl": {
        "mode_label": "Verbinding",
        "mode_byok": "Eigen API-sleutel (BYOK)",
        "mode_service": "Chashm-account (abonnement)",
        "server_url_label": "Chashm-server-URL",
        "service_account_label": "Account",
        "service_identifier": "Gebruikersnaam of e-mail",
        "service_password": "Wachtwoord",
        "service_login": "Inloggen",
        "service_logout": "Uitloggen",
        "service_login_ok": "Ingelogd als {name}",
        "service_quota": "Abonnement: {plan} · {remaining} van {limit} zoekopdrachten over",
        "service_not_logged_in": "Niet ingelogd op een Chashm-server.",
        "service_need_login": "Log eerst in op je Chashm-account.",
        "status_server_invalid": "Ongeldige server-URL.",
        "status_logging_in": "Inloggen…",
        "err_service_auth": "Je sessie is verlopen. Open Instellingen en log opnieuw in.",
        "err_account_disabled": "Dit account is gedeactiveerd. Neem contact op met support.",
        "err_quota_exceeded": "Je zoekquotum is op. Upgrade je abonnement in het Chashm-paneel: {url}",
        "err_service_unreachable": "Kan de Chashm-server niet bereiken: {err}",
        "err_invalid_credentials": "Gebruikersnaam/e-mail of wachtwoord is onjuist.",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "Te veel pogingen. Probeer het later opnieuw.",
        "err_login_failed": "Inloggen mislukt: {err}",
        "upgrade_hint": "Beheer je abonnement en betalingen in het webpaneel: {url}",
        "plan_free": "Gratis",
        "plan_plus": "Plus",
        "plan_pro": "Pro",
    },
    "uk": {
        "mode_label": "Підключення",
        "mode_byok": "Власний API-ключ (BYOK)",
        "mode_service": "Обліковий запис Chashm (підписка)",
        "server_url_label": "Адреса сервера Chashm",
        "service_account_label": "Обліковий запис",
        "service_identifier": "Ім'я користувача або ел. пошта",
        "service_password": "Пароль",
        "service_login": "Увійти",
        "service_logout": "Вийти",
        "service_login_ok": "Ви увійшли як {name}",
        "service_quota": "Тариф: {plan} · залишилося {remaining} з {limit} пошуків",
        "service_not_logged_in": "Вхід на сервер Chashm не виконано.",
        "service_need_login": "Спершу увійдіть у свій обліковий запис Chashm.",
        "status_server_invalid": "Недійсна адреса сервера.",
        "status_logging_in": "Вхід…",
        "err_service_auth": "Сеанс завершився. Відкрийте налаштування та увійдіть знову.",
        "err_account_disabled": "Цей обліковий запис вимкнено. Зверніться до підтримки.",
        "err_quota_exceeded": "Ліміт пошуків вичерпано. Підвищте тариф у панелі Chashm: {url}",
        "err_service_unreachable": "Не вдалося зв'язатися із сервером Chashm: {err}",
        "err_invalid_credentials": "Неправильне ім'я користувача/пошта або пароль.",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "Забагато спроб. Повторіть пізніше.",
        "err_login_failed": "Помилка входу: {err}",
        "upgrade_hint": "Керуйте підпискою та платежами у веб-панелі: {url}",
        "plan_free": "Безкоштовний",
        "plan_plus": "Плюс",
        "plan_pro": "Про",
    },
    "he": {
        "mode_label": "חיבור",
        "mode_byok": "מפתח ה-API שלי (BYOK)",
        "mode_service": "חשבון Chashm (מנוי)",
        "server_url_label": "כתובת שרת Chashm",
        "service_account_label": "חשבון",
        "service_identifier": "שם משתמש או דוא״ל",
        "service_password": "סיסמה",
        "service_login": "התחברות",
        "service_logout": "התנתקות",
        "service_login_ok": "מחובר בתור {name}",
        "service_quota": "מסלול: {plan} · נותרו {remaining} מתוך {limit} חיפושים",
        "service_not_logged_in": "לא מחובר לאף שרת Chashm.",
        "service_need_login": "יש להתחבר תחילה לחשבון Chashm.",
        "status_server_invalid": "כתובת השרת אינה תקינה.",
        "status_logging_in": "מתחבר…",
        "err_service_auth": "פג תוקף ההפעלה. פתחו את ההגדרות והתחברו שוב.",
        "err_account_disabled": "חשבון זה הושבת. צרו קשר עם התמיכה.",
        "err_quota_exceeded": "מכסת החיפושים שלך נגמרה. שדרגו את המסלול בפאנל Chashm: {url}",
        "err_service_unreachable": "לא ניתן להגיע לשרת Chashm: {err}",
        "err_invalid_credentials": "שם המשתמש/דוא״ל או הסיסמה שגויים.",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "יותר מדי ניסיונות. נסו שוב מאוחר יותר.",
        "err_login_failed": "ההתחברות נכשלה: {err}",
        "upgrade_hint": "נהלו את המנוי והתשלומים בפאנל האינטרנטי: {url}",
        "plan_free": "חינם",
        "plan_plus": "Plus",
        "plan_pro": "Pro",
    },
    "ur": {
        "mode_label": "کنکشن",
        "mode_byok": "میری اپنی API کلید (BYOK)",
        "mode_service": "چشم اکاؤنٹ (سبسکرپشن)",
        "server_url_label": "چشم سرور کا پتہ",
        "service_account_label": "اکاؤنٹ",
        "service_identifier": "صارف نام یا ای میل",
        "service_password": "پاس ورڈ",
        "service_login": "سائن اِن کریں",
        "service_logout": "سائن آؤٹ کریں",
        "service_login_ok": "{name} کے طور پر سائن اِن",
        "service_quota": "پلان: {plan} · {limit} میں سے {remaining} تلاشیں باقی",
        "service_not_logged_in": "کسی بھی چشم سرور میں سائن اِن نہیں ہیں۔",
        "service_need_login": "پہلے اپنے چشم اکاؤنٹ میں سائن اِن کریں۔",
        "status_server_invalid": "سرور کا پتہ درست نہیں ہے۔",
        "status_logging_in": "سائن اِن ہو رہا ہے…",
        "err_service_auth": "آپ کا سیشن ختم ہو گیا ہے۔ ترتیبات کھولیں اور دوبارہ سائن اِن کریں۔",
        "err_account_disabled": "یہ اکاؤنٹ غیر فعال کر دیا گیا ہے۔ سپورٹ سے رابطہ کریں۔",
        "err_quota_exceeded": "آپ کی تلاش کا کوٹہ ختم ہو گیا ہے۔ چشم پینل میں اپنا پلان اپ گریڈ کریں: {url}",
        "err_service_unreachable": "چشم سرور سے رابطہ نہیں ہو سکا: {err}",
        "err_invalid_credentials": "صارف نام/ای میل یا پاس ورڈ غلط ہے۔",
        "err_totp_required": "Two-factor code required. Sign in from the web panel or enter the code in the web app.",
        "err_too_many_attempts": "بہت زیادہ کوششیں۔ براہ کرم بعد میں دوبارہ کوشش کریں۔",
        "err_login_failed": "سائن اِن ناکام: {err}",
        "upgrade_hint": "ویب پینل میں اپنی سبسکرپشن اور ادائیگیاں منظم کریں: {url}",
        "plan_free": "مفت",
        "plan_plus": "پلس",
        "plan_pro": "پرو",
    },
}
for _code, _extra in _ACCOUNT_KEYS.items():
    TRANSLATIONS[_code].update(_extra)


def set_language(ui_code=None, answer_code=None) -> None:
    global UI_LANG, ANSWER_LANG
    if ui_code in UI_LANGS:
        UI_LANG = ui_code
    if answer_code == "auto" or answer_code in LANG_BY_CODE:
        ANSWER_LANG = answer_code
    try:
        ui_font.cache_clear()
    except Exception:
        pass


def t(key: str, **kw) -> str:
    table = TRANSLATIONS.get(UI_LANG) or {}
    s = table.get(key) or TRANSLATIONS["en"].get(key) or key
    if kw:
        try:
            return s.format(**kw)
        except Exception:
            return s
    return s


def target_lang_code() -> str:
    return UI_LANG if ANSWER_LANG == "auto" else ANSWER_LANG


def target_lang_native() -> str:
    code = target_lang_code()
    return LANG_BY_CODE.get(code, ("English", "English", False))[1]


def _strong_dir(text: str):
    """Direction of the first strong character, like HTML dir=auto."""
    for ch in text:
        if "\u0590" <= ch <= "\u08ff":
            return "rtl"
        if ch.isalpha():
            return "ltr"
    return None


def answer_direction(text: str = "") -> str:
    if ANSWER_LANG == "auto":
        return _strong_dir(text) or ("rtl" if UI_LANG in RTL_LANGS else "ltr")
    return "rtl" if ANSWER_LANG in RTL_LANGS else "ltr"


def ui_rtl() -> bool:
    """True when the interface language is right-to-left (independent of the answer language)."""
    return UI_LANG in RTL_LANGS


def ui_input_rtl() -> bool:
    # Kept for compatibility with older call sites; layout follows the UI language.
    return ui_rtl()


def build_system_prompt() -> str:
    if ANSWER_LANG == "auto":
        en, native, _rtl = LANG_BY_CODE[UI_LANG]
        rule = (
            "Reply in the same language as the user's latest message (Persian for Persian, English for English, etc.). "
            f"If that message is a short app-generated prompt, reply in the interface language: {en} ({native})."
        )
    else:
        en, native, _rtl = LANG_BY_CODE[ANSWER_LANG]
        rule = (
            f"Always reply in {en} ({native}), regardless of the language of the user's message. "
            "Keep quoted text from the image in its original language."
        )
    return (
        'You are "Chashm" (چشم), a meticulous multimodal vision assistant embedded in the user\'s screen. '
        "Analyze the provided image or screenshot thoroughly: objects, text (OCR), people (never guess identity), "
        "UI elements, charts, code, errors, and any unusual detail. "
        "If there is text in the image, transcribe it verbatim in its original language; when asked to translate, "
        "translate it into the response language. "
        f"{rule} "
        "Be accurate and honest: if something is unclear or unreadable, say so instead of inventing it. "
        "Use clean Markdown (short headings, bullet lists, fenced code blocks for code). "
        "Be concise and high-signal unless the user asks for full detail."
    )

C = {
    "bg": QColor("#050806"),
    "fg": QColor("#d6f5e3"),
    "dim": QColor("#8fb8a1"),
    "accent": QColor("#32d583"),
    "accent2": QColor("#59c7a0"),
    "hot": QColor("#7df0b8"),
    "line": QColor(214, 245, 227, 30),
    "panel": QColor(11, 20, 15, 238),
    "danger": QColor("#ff9aa5"),
}


# --------------------------------------------------------------------------
# config
# --------------------------------------------------------------------------
def load_config() -> dict:
    try:
        if CONFIG_PATH.exists():
            try:
                if stat.S_IMODE(CONFIG_PATH.stat().st_mode) & 0o077:
                    os.chmod(CONFIG_PATH, 0o600)
            except Exception:
                pass
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            data = {}
    except Exception:
        data = {}
    data.setdefault("baseUrl", DEFAULT_BASE_URL)
    data.setdefault("model", "")
    data.setdefault("apiKey", "")
    data.setdefault("uiLang", "fa")
    data.setdefault("answerLang", "auto")
    data.setdefault("mode", "service")
    data.setdefault("serverUrl", DEFAULT_SERVER_URL)
    data.setdefault("token", "")
    data.setdefault("account", {})
    if not isinstance(data.get("baseUrl"), str) or not data["baseUrl"].strip():
        data["baseUrl"] = DEFAULT_BASE_URL
    if not isinstance(data.get("model"), str):
        data["model"] = ""
    if not isinstance(data.get("apiKey"), str):
        data["apiKey"] = ""
    if not isinstance(data.get("token"), str):
        data["token"] = ""
    # Server mode is required.
    data["mode"] = "service"
    if not isinstance(data.get("serverUrl"), str):
        data["serverUrl"] = DEFAULT_SERVER_URL
    data["serverUrl"] = data["serverUrl"].strip().rstrip("/")
    if not data["serverUrl"]:
        data["serverUrl"] = DEFAULT_SERVER_URL
    if data["serverUrl"] and not valid_base_url(data["serverUrl"]):
        data["serverUrl"] = DEFAULT_SERVER_URL
        if data.get("mode") == "service":
            data["token"] = ""
    acct = data.get("account")
    if not isinstance(acct, dict):
        acct = {}
    def _opt_int(value):
        return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None
    data["account"] = {
        "username": str(acct.get("username") or "")[:64],
        "plan": str(acct.get("plan") or "free")[:16],
        "quota_remaining": _opt_int(acct.get("quota_remaining")),
        "quota_limit": _opt_int(acct.get("quota_limit")),
    }
    if data.get("uiLang") not in UI_LANGS:
        data["uiLang"] = "fa"
    if data.get("answerLang") != "auto" and data.get("answerLang") not in LANG_BY_CODE:
        data["answerLang"] = "auto"
    return data


def save_config(data: dict) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG_PATH.with_name(f".{CONFIG_PATH.name}.{os.getpid()}.tmp")
    # Create the temp file with 0600 from the start so the API key is never
    # world-readable, even for a moment, then atomically replace.
    try:
        os.unlink(tmp)
    except FileNotFoundError:
        pass
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.chmod(tmp, 0o600)
    tmp.replace(CONFIG_PATH)


def write_pid_file() -> None:
    try:
        PID_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = PID_PATH.with_name(PID_PATH.name + ".tmp")
        tmp.write_text(str(os.getpid()), encoding="ascii")
        tmp.replace(PID_PATH)
    except Exception:
        pass


def remove_pid_file() -> None:
    try:
        if PID_PATH.exists() and PID_PATH.read_text(encoding="ascii").strip() == str(os.getpid()):
            PID_PATH.unlink()
    except Exception:
        pass


def valid_base_url(base: str) -> bool:
    try:
        u = urlparse(base)
        return u.scheme in ("http", "https") and bool(u.hostname)
    except Exception:
        return False


# --------------------------------------------------------------------------
# Chashm account / subscription service helpers
# --------------------------------------------------------------------------
def config_ready(cfg: dict) -> bool:
    # Server connection is required for chat.
    return valid_base_url(str(cfg.get("serverUrl") or "")) and bool(cfg.get("token"))


def service_plan_label(plan_id: str) -> str:
    pid = str(plan_id or "free")
    key = "plan_" + pid
    if key not in TRANSLATIONS.get("en", {}):
        return pid
    return t(key)


def _api_json(base: str, method: str, path: str, token: str = "", payload=None, timeout: int = 20):
    url = urlparse(base.rstrip("/") + path)
    cls = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
    conn = cls(url.hostname, url.port or (443 if url.scheme == "https" else 80), timeout=timeout)
    try:
        headers = {"Accept": "application/json", "User-Agent": "lens-eye/2.0"}
        if token:
            headers["Authorization"] = "Bearer " + token
        body = None
        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        target = url.path + (("?" + url.query) if url.query else "")
        conn.request(method, target, body=body, headers=headers)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8", "replace")
        try:
            data = json.loads(raw) if raw.strip() else {}
        except Exception:
            data = {}
        return resp.status, data if isinstance(data, dict) else {}, raw
    finally:
        conn.close()


def _api_multipart(base: str, path: str, token: str, fields: dict, file_field: str = "",
                   filename: str = "", file_bytes: bytes = b"", content_type: str = "application/octet-stream",
                   timeout: int = 60):
    url = urlparse(base.rstrip("/") + path)
    cls = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
    conn = cls(url.hostname, url.port or (443 if url.scheme == "https" else 80), timeout=timeout)
    boundary = "----ChashmBoundary" + secrets.token_hex(8)
    chunks = []
    for k, v in (fields or {}).items():
        chunks.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode("utf-8"))
    if file_field and filename:
        chunks.append(
            (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{file_field}\"; filename=\"{filename}\"\r\n"
             f"Content-Type: {content_type}\r\n\r\n").encode("utf-8")
        )
        chunks.append(file_bytes)
        chunks.append(b"\r\n")
    chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(chunks)
    try:
        headers = {
            "Accept": "application/json",
            "User-Agent": "lens-eye/2.0",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Content-Length": str(len(body)),
        }
        if token:
            headers["Authorization"] = "Bearer " + token
        target = url.path + (("?" + url.query) if url.query else "")
        conn.request("POST", target, body=body, headers=headers)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8", "replace")
        try:
            data = json.loads(raw) if raw.strip() else {}
        except Exception:
            data = {}
        return resp.status, data if isinstance(data, dict) else {}, raw
    finally:
        conn.close()


def service_login(server_url: str, identifier: str, password: str, remember: bool = True, totp: str = "") -> dict:
    base = str(server_url or "").strip().rstrip("/")
    if not valid_base_url(base):
        raise RuntimeError(t("status_server_invalid"))
    payload = {"identifier": identifier, "password": password, "remember": bool(remember)}
    if totp:
        payload["totp"] = str(totp).strip()
    try:
        status, data, raw = _api_json(
            base, "POST", "/api/auth/token",
            payload=payload,
        )
    except Exception as exc:
        raise RuntimeError(t("err_service_unreachable", err=exc))
    if status == 200 and isinstance(data.get("token"), str) and data["token"]:
        return data
    code = str(data.get("code") or "")
    if status == 401 and code in ("totp_required", "totp_invalid"):
        raise RuntimeError(t("err_totp_required"))
    if status == 401 or code == "invalid_credentials":
        raise RuntimeError(t("err_invalid_credentials"))
    if code == "account_disabled":
        raise RuntimeError(t("err_account_disabled"))
    if status == 429 or code == "too_many_attempts":
        raise RuntimeError(t("err_too_many_attempts"))
    detail = str(data.get("error") or _error_detail(raw) or f"HTTP {status}")
    raise RuntimeError(t("err_login_failed", err=detail))


def service_me(cfg: dict) -> dict:
    base = str(cfg.get("serverUrl") or "").strip().rstrip("/")
    token = str(cfg.get("token") or "").strip()
    if not valid_base_url(base):
        raise RuntimeError(t("status_server_invalid"))
    try:
        status, data, raw = _api_json(base, "GET", "/api/me", token=token, timeout=15)
    except Exception as exc:
        raise RuntimeError(t("err_service_unreachable", err=exc))
    if status == 200:
        return data
    code = str(data.get("code") or "")
    if status == 401:
        raise RuntimeError(t("err_service_auth"))
    if code == "account_disabled":
        raise RuntimeError(t("err_account_disabled"))
    raise RuntimeError(t("err_service_unreachable", err=str(data.get("error") or f"HTTP {status}")))


def service_logout(cfg: dict) -> bool:
    base = str(cfg.get("serverUrl") or "").strip().rstrip("/")
    token = str(cfg.get("token") or "").strip()
    if not valid_base_url(base) or not token:
        return False
    try:
        status, _data, _raw = _api_json(base, "POST", "/api/auth/logout", token=token, timeout=8)
        return 200 <= status < 300
    except Exception:
        return False


def service_api(cfg: dict, method: str, path: str, payload=None, timeout: int = 20):
    base = str(cfg.get("serverUrl") or "").strip().rstrip("/")
    token = str(cfg.get("token") or "").strip()
    if not valid_base_url(base):
        raise RuntimeError(t("status_server_invalid"))
    try:
        status, data, raw = _api_json(base, method, path, token=token, payload=payload, timeout=timeout)
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError(t("err_service_unreachable", err=exc))
    if status >= 400:
        code = str(data.get("code") or "")
        if status == 401:
            raise RuntimeError(t("err_service_auth"))
        if code == "account_disabled":
            raise RuntimeError(t("err_account_disabled"))
        msg = str(data.get("error") or _error_detail(raw) or f"HTTP {status}")
        raise RuntimeError(msg)
    return data


def service_api_multipart(cfg: dict, path: str, fields: dict, file_field: str, filename: str, file_bytes: bytes, content_type: str, timeout: int = 60):
    base = str(cfg.get("serverUrl") or "").strip().rstrip("/")
    token = str(cfg.get("token") or "").strip()
    if not valid_base_url(base):
        raise RuntimeError(t("status_server_invalid"))
    try:
        status, data, raw = _api_multipart(base, path, token, fields, file_field, filename, file_bytes, content_type, timeout=timeout)
    except Exception as exc:
        raise RuntimeError(t("err_service_unreachable", err=exc))
    if status >= 400:
        code = str(data.get("code") or "")
        if status == 401:
            raise RuntimeError(t("err_service_auth"))
        msg = str(data.get("error") or _error_detail(raw) or f"HTTP {status}")
        raise RuntimeError(msg)
    return data


# --------------------------------------------------------------------------
# clipboard helpers (Wayland clipboard survives the overlay closing via wl-copy)
# --------------------------------------------------------------------------
def _wl_copy(data: bytes, mime: str = "") -> bool:
    if QGuiApplication.platformName() != "wayland":
        return False
    exe = shutil.which("wl-copy")
    if not exe:
        return False
    cmd = [exe, "--type", mime] if mime else [exe]
    try:
        proc = subprocess.run(cmd, input=data, timeout=4, close_fds=True)
        return proc.returncode == 0
    except Exception:
        return False


def copy_text_clipboard(text: str) -> bool:
    if _wl_copy(text.encode("utf-8")):
        return True
    try:
        QGuiApplication.clipboard().setText(text)
        return True
    except Exception:
        return False


def copy_image_clipboard(img: QImage) -> bool:
    if img is None or img.isNull():
        return False
    try:
        ba = QByteArray()
        buf = QBuffer(ba)
        buf.open(QIODevice.WriteOnly)
        img.save(buf, "PNG")
        buf.close()
        if _wl_copy(bytes(ba), "image/png"):
            return True
    except Exception:
        pass
    try:
        QGuiApplication.clipboard().setImage(img)
        return True
    except Exception:
        return False


# --------------------------------------------------------------------------
# upstream helpers
# --------------------------------------------------------------------------
def build_messages(history: list) -> list:
    msgs = [{"role": "system", "content": build_system_prompt()}]
    for item in history:
        if item["role"] == "assistant":
            msgs.append({"role": "assistant", "content": item["text"]})
        elif item["image"]:
            parts = []
            if item["text"]:
                parts.append({"type": "text", "text": item["text"]})
            parts.append({"type": "image_url", "image_url": {"url": item["image"]}})
            msgs.append({"role": "user", "content": parts})
        else:
            msgs.append({"role": "user", "content": item["text"]})
    return msgs


def _error_detail(raw: str) -> str:
    detail = raw
    try:
        err = json.loads(raw).get("error")
        if isinstance(err, dict):
            detail = err.get("message") or raw
        elif err:
            detail = str(err)
    except Exception:
        pass
    return str(detail)[:400]


def _content_text(content) -> str:
    """Normalize message content (string or list of text parts)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        out = []
        for part in content:
            if isinstance(part, str):
                out.append(part)
            elif isinstance(part, dict) and isinstance(part.get("text"), str):
                if part.get("type") in (None, "text", "output_text"):
                    out.append(part["text"])
        return "".join(out)
    return ""


def _consume_sse(lines, on_chunk, on_error, stopped) -> None:
    for raw_line in lines:
        if stopped():
            return
        line = raw_line.decode("utf-8", "replace").strip() if isinstance(raw_line, bytes) else raw_line.strip()
        if not line.startswith("data:"):
            continue
        chunk = line[5:].strip()
        if not chunk:
            continue
        if chunk == "[DONE]":
            break
        try:
            obj = json.loads(chunk)
        except Exception:
            continue
        if not isinstance(obj, dict):
            continue
        if obj.get("error"):
            err = obj["error"]
            msg = err.get("message", err) if isinstance(err, dict) else err
            on_error(t("server_error_prefix") + str(msg)[:400])
            return
        choices = obj.get("choices") or []
        if not choices or not isinstance(choices[0], dict):
            continue
        delta = choices[0].get("delta") or choices[0].get("message") or {}
        piece = _content_text(delta.get("content")) if isinstance(delta, dict) else ""
        if piece and not stopped():
            on_chunk(piece)


def stream_chat_service(cfg: dict, messages: list, on_chunk, on_error, stop_event=None, on_meta=None) -> None:
    """Stream an answer through a Chashm server using the account's Bearer token."""
    def stopped() -> bool:
        return stop_event is not None and stop_event.is_set()

    base = str(cfg.get("serverUrl") or "").strip().rstrip("/")
    token = str(cfg.get("token") or "").strip()
    if not valid_base_url(base):
        on_error(t("status_server_invalid"))
        return
    if not token:
        on_error(t("err_service_auth"))
        return
    conn = None
    try:
        url = urlparse(base + "/api/chat")
        cls = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
        conn = cls(url.hostname, url.port or (443 if url.scheme == "https" else 80), timeout=240)
        target = url.path + (("?" + url.query) if url.query else "")
        payload = {"messages": messages, "stream": True}
        headers = {
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
            "Authorization": "Bearer " + token,
            "User-Agent": "lens-eye/2.0",
        }
        if stopped():
            return
        conn.request("POST", target, body=json.dumps(payload).encode("utf-8"), headers=headers)
        resp = conn.getresponse()
        if not (200 <= resp.status < 300):
            raw = resp.read().decode("utf-8", "replace")
            code = ""
            try:
                obj = json.loads(raw)
                if isinstance(obj, dict):
                    code = str(obj.get("code") or "")
            except Exception:
                pass
            if resp.status == 401 or code in ("not_authenticated", "session_expired"):
                on_error(t("err_service_auth"))
            elif code == "account_disabled" or (resp.status == 403 and code == "account_disabled"):
                on_error(t("err_account_disabled"))
            elif resp.status == 402 or code == "quota_exceeded":
                on_error(t("err_quota_exceeded", url=base + "/app#plans"))
            elif resp.status == 429:
                on_error(t("err_too_many_attempts"))
            else:
                detail = _error_detail(raw) if raw.strip() else f"HTTP {resp.status}"
                on_error(f"HTTP {resp.status}: {detail}")
            return
        if on_meta is not None:
            try:
                rem = resp.getheader("X-Chashm-Quota-Remaining")
                lim = resp.getheader("X-Chashm-Quota-Limit")
                on_meta({
                    "plan_id": resp.getheader("X-Chashm-Plan") or "",
                    "model": resp.getheader("X-Chashm-Model") or "",
                    "quota_remaining": int(rem) if rem is not None else None,
                    "quota_limit": int(lim) if lim is not None else None,
                })
            except Exception:
                pass
        ctype = (resp.getheader("Content-Type") or "").lower()
        if "text/event-stream" in ctype:
            _consume_sse(resp, on_chunk, on_error, stopped)
            return
        raw = resp.read().decode("utf-8", "replace")
        if stopped():
            return
        if raw.lstrip().startswith(("data:", "event:")):
            _consume_sse(raw.splitlines(), on_chunk, on_error, stopped)
            return
        try:
            obj = json.loads(raw)
        except Exception:
            on_error(t("err_invalid_response") + " " + raw[:300])
            return
        if not isinstance(obj, dict):
            on_error(t("err_invalid_response") + " " + raw[:300])
            return
        if obj.get("error"):
            on_error(t("server_error_prefix") + _error_detail(raw))
            return
        try:
            choices = obj.get("choices") or []
            msg = choices[0].get("message") or {} if choices else {}
            text = _content_text(msg.get("content"))
        except Exception:
            text = ""
        if text and not stopped():
            on_chunk(text)
        elif not text:
            on_error(t("err_empty"))
    except Exception as exc:
        if not stopped():
            on_error(t("err_service_unreachable", err=exc))
    finally:
        try:
            if conn is not None:
                conn.close()
        except Exception:
            pass


def stream_chat(cfg: dict, messages: list, on_chunk, on_error, stop_event=None, on_meta=None) -> None:
    # Chat is allowed only through the Chashm server.
    if not valid_base_url(str(cfg.get("serverUrl") or "")) or not cfg.get("token"):
        on_error(t("service_need_login") + f" ({t('service_server')}: {cfg.get('serverUrl') or DEFAULT_SERVER_URL})")
        return
    stream_chat_service(cfg, messages, on_chunk, on_error, stop_event, on_meta)
    return

    def stopped() -> bool:
        return stop_event is not None and stop_event.is_set()

    conn = None
    try:
        base = str(cfg.get("baseUrl") or "").strip().rstrip("/")
        if not valid_base_url(base):
            on_error(t("err_invalid_url"))
            return
        url = urlparse(base + "/chat/completions")
        cls = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
        conn = cls(url.hostname, url.port or (443 if url.scheme == "https" else 80), timeout=240)
        target = url.path + (("?" + url.query) if url.query else "")
        payload = {"model": cfg.get("model", ""), "messages": messages, "stream": True}
        headers = {
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
            "Authorization": "Bearer " + cfg.get("apiKey", ""),
            "User-Agent": "lens-eye/2.0",
        }
        if stopped():
            return
        conn.request("POST", target, body=json.dumps(payload).encode("utf-8"), headers=headers)
        resp = conn.getresponse()
        if not (200 <= resp.status < 300):
            raw = resp.read().decode("utf-8", "replace")
            on_error(f"HTTP {resp.status}: {_error_detail(raw)}")
            return
        ctype = (resp.getheader("Content-Type") or "").lower()
        if "text/event-stream" in ctype:
            _consume_sse(resp, on_chunk, on_error, stopped)
            return
        raw = resp.read().decode("utf-8", "replace")
        if stopped():
            return
        # Some gateways forget the SSE content-type; sniff the body too.
        if raw.lstrip().startswith(("data:", "event:")):
            _consume_sse(raw.splitlines(), on_chunk, on_error, stopped)
            return
        try:
            obj = json.loads(raw)
        except Exception:
            on_error(t("err_invalid_response") + " " + raw[:300])
            return
        if not isinstance(obj, dict):
            on_error(t("err_invalid_response") + " " + raw[:300])
            return
        if obj.get("error"):
            on_error(t("server_error_prefix") + _error_detail(raw))
            return
        try:
            choices = obj.get("choices") or []
            msg = choices[0].get("message") or {} if choices else {}
            text = _content_text(msg.get("content"))
        except Exception:
            text = ""
        if text and not stopped():
            on_chunk(text)
        elif not text:
            on_error(t("err_empty"))
    except Exception as exc:
        if not stopped():
            on_error(t("err_connection", err=exc))
    finally:
        try:
            if conn is not None:
                conn.close()
        except Exception:
            pass


def fetch_models(cfg: dict):
    base = str(cfg.get("baseUrl") or "").strip().rstrip("/")
    if not valid_base_url(base):
        raise RuntimeError(t("status_invalid_url"))
    url = urlparse(base + "/models")
    cls = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
    conn = cls(url.hostname, url.port or (443 if url.scheme == "https" else 80), timeout=30)
    try:
        target = url.path + (("?" + url.query) if url.query else "")
        conn.request("GET", target, headers={
            "Authorization": "Bearer " + cfg.get("apiKey", ""),
            "Accept": "application/json",
            "User-Agent": "lens-eye/2.0",
        })
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8", "replace")
        if not (200 <= resp.status < 300):
            raise RuntimeError(f"HTTP {resp.status}: {_error_detail(raw)}")
        try:
            data = json.loads(raw)
        except Exception:
            raise RuntimeError(t("err_invalid_response") + " " + raw[:300])
        items = data.get("data") if isinstance(data, dict) else data
        if not isinstance(items, list):
            items = []
        ids = []
        for m in items:
            if isinstance(m, dict):
                mid = m.get("id") or m.get("name")
                if mid:
                    ids.append(str(mid))
        return sorted(set(ids))
    finally:
        conn.close()


class Worker(QObject):
    chunk = Signal(str)
    error = Signal(str)
    finished = Signal()
    meta = Signal(dict)

    def __init__(self, cfg: dict, messages: list):
        super().__init__()
        self.cfg = cfg
        self.messages = messages
        self._stop = threading.Event()

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def cancel(self):
        self._stop.set()

    def _run(self):
        try:
            if not self._stop.is_set():
                stream_chat(self.cfg, self.messages, self.chunk.emit, self.error.emit,
                            self._stop, self.meta.emit)
        except Exception as exc:
            if not self._stop.is_set():
                self.error.emit(t("err_unexpected", err=exc))
        finally:
            self.finished.emit()


class LoginWorker(QObject):
    """Runs a Chashm account sign-in off the UI thread."""
    done = Signal(dict)
    failed = Signal(str)

    def __init__(self, server_url: str, identifier: str, password: str):
        super().__init__()
        self.server_url = server_url
        self.identifier = identifier
        self.password = password

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        try:
            self.done.emit(service_login(self.server_url, self.identifier, self.password))
        except Exception as exc:
            self.failed.emit(str(exc))


# --------------------------------------------------------------------------
# image helpers
# --------------------------------------------------------------------------
def encode_image(img: QImage) -> str:
    if img.width() > 1600 or img.height() > 1600:
        img = img.scaled(1600, 1600, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.WriteOnly)
    img.save(buf, "JPEG", 92)
    buf.close()
    return "data:image/jpeg;base64," + bytes(ba.toBase64()).decode("ascii")


def md_to_html(src: str, direction: str = "ltr", cursor: bool = False) -> str:
    blocks = []

    def stash(fragment: str) -> str:
        blocks.append(fragment)
        return f"\x00{len(blocks) - 1}\x00"

    def fence(m):
        code = m.group(1).strip("\n")
        return stash(
            '<pre dir="ltr" style="font-family:JetBrainsMono Nerd Font,monospace;background-color:#0a140e;'
            'border:1px solid #163022;border-radius:10px;padding:10px;margin:6px 0;color:#c9ffe6;'
            f'direction:ltr;text-align:left;white-space:pre-wrap">{code}</pre>'
        )

    def inline_code(m):
        return stash(
            '<code dir="ltr" style="font-family:JetBrainsMono Nerd Font,monospace;background-color:#0a140e;'
            f'color:#7df0b8;padding:1px 4px;border-radius:4px">{m.group(1)}</code>'
        )

    t = html.escape(src)
    t = re.sub(r"```(?:\w*\n)?(.*?)```", fence, t, flags=re.S)
    t = re.sub(r"`([^`\n]+)`", inline_code, t)
    t = re.sub(
        r"\[([^\]\n]+)\]\((https?://[^)\s]+)\)",
        r'<a href="\2" style="color:#7df0b8;text-decoration:none">\1</a>',
        t,
    )
    t = re.sub(r"\*\*([^*\n]+)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"__([^_\n]+)__", r"<b>\1</b>", t)
    t = re.sub(r"(?<![*\w])\*([^*\n]+)\*(?!\*)", r"<i>\1</i>", t)

    out = []
    for raw in t.split("\n"):
        line = raw.strip()
        if not line:
            out.append("")
            continue
        m = re.match(r"^(#{1,4})\s+(.+)$", line)
        if m:
            size = {1: 19, 2: 17, 3: 15, 4: 14}.get(len(m.group(1)), 14)
            out.append(
                f'<div style="font-size:{size}px;font-weight:700;color:#eafff3;margin:8px 0 3px 0">{m.group(2)}</div>'
            )
            continue
        if re.match(r"^([-*_]\s*){3,}$", line):
            out.append('<hr style="color:#1f3a2c">')
            continue
        if line.startswith(">"):
            out.append(f'<div style="color:#a9cdb9;margin:2px 0">▍ {line.lstrip(">").strip()}</div>')
            continue
        bm = re.match(r"^[-*•]\s+(.+)$", line)
        if bm:
            out.append("&nbsp;&nbsp;•&nbsp;&nbsp;" + bm.group(1))
            continue
        om = re.match(r"^(\d+)[.)]\s+(.+)$", line)
        if om:
            out.append(f"&nbsp;&nbsp;<b>{om.group(1)}.</b>&nbsp;&nbsp;{om.group(2)}")
            continue
        out.append(line)
    body = "<br>".join(out)
    for i, b in enumerate(blocks):
        body = body.replace(f"\x00{i}\x00", b)
    align = "right" if direction == "rtl" else "left"
    cur = '<span style="color:#7df0b8">▍</span>' if cursor else ""
    return (
        f'<div dir="{direction}" style="direction:{direction};text-align:{align};'
        f'line-height:170%">{body}{cur}</div>'
    )


@lru_cache(maxsize=64)
def mono_font(size=10, bold=False):
    f = QFont("JetBrainsMono Nerd Font")
    f.setStyleHint(QFont.Monospace)
    f.setPixelSize(size)
    f.setBold(bold)
    return f


@lru_cache(maxsize=64)
def ui_font(px=14, weight=QFont.Normal):
    family = FONT_BY_LANG.get(UI_LANG, "Noto Sans")
    f = QFont(family)
    f.setPixelSize(px)
    f.setWeight(weight)
    return f


def draw_eye(p: QPainter, w: float, h: float, t: float, scan: bool = False, pupil=(0.0, 0.0)):
    """Draw the animated eye inside the rect (0,0,w,h)."""
    cx, cy = w / 2, h / 2
    rx, ry = w / 2, h / 2
    # blink every ~5s
    phase = t % 5.2
    squeeze = 1.0
    if 4.85 <= phase < 5.2:
        k = (phase - 4.85) / 0.35
        squeeze = max(0.08, abs(1 - 2 * k))
    p.save()
    p.translate(cx, cy)
    p.scale(1, squeeze)

    almond = QPainterPath()
    almond.moveTo(-rx, 0)
    almond.cubicTo(-rx * 0.45, -ry * 1.5, rx * 0.45, -ry * 1.5, rx, 0)
    almond.cubicTo(rx * 0.45, ry * 1.5, -rx * 0.45, ry * 1.5, -rx, 0)
    almond.closeSubpath()

    p.setPen(Qt.NoPen)
    p.setBrush(QColor(214, 245, 227, 16))
    p.drawPath(almond)

    p.save()
    p.setClipPath(almond)
    r_iris = min(ry * 1.02, rx * 0.42)
    ix, iy = pupil[0] * rx * 0.28, pupil[1] * ry * 0.26
    p.translate(ix, iy)
    grad = QRadialGradient(0, 0, r_iris)
    grad.setColorAt(0.0, QColor("#c8ffe8"))
    grad.setColorAt(0.45, QColor("#32d583"))
    grad.setColorAt(1.0, QColor("#0d4d32"))
    p.setBrush(QBrush(grad))
    p.drawEllipse(QPointF(0, 0), r_iris, r_iris)

    if scan:
        grad2 = QConicalGradient(0, 0, (t * 240) % 360)
        grad2.setColorAt(0.0, QColor(125, 240, 184, 230))
        grad2.setColorAt(0.5, QColor(125, 240, 184, 20))
        grad2.setColorAt(1.0, QColor(125, 240, 184, 230))
        pen = QPen(QBrush(grad2), max(1.6, w * 0.028))
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(0, 0), r_iris * 0.78, r_iris * 0.78)
        pulse = 0.55 + 0.45 * abs(((t * 1.3) % 1.0) * 2 - 1)
        p.setPen(QPen(QColor(125, 240, 184, int(140 * pulse)), max(1.2, w * 0.02)))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(0, 0), r_iris * (1.05 + 0.25 * pulse), r_iris * (1.05 + 0.25 * pulse))
    else:
        p.setPen(QPen(QColor(125, 240, 184, 130), max(1.2, w * 0.02), Qt.DashLine))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(0, 0), r_iris * 0.78, r_iris * 0.78)

    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#020604"))
    pup = r_iris * 0.42
    p.drawEllipse(QPointF(0, 0), pup, pup)
    p.setBrush(QColor(255, 255, 255, 225))
    p.drawEllipse(QPointF(-r_iris * 0.30, -r_iris * 0.32), r_iris * 0.17, r_iris * 0.17)
    p.setBrush(QColor(255, 255, 255, 100))
    p.drawEllipse(QPointF(r_iris * 0.30, r_iris * 0.30), r_iris * 0.08, r_iris * 0.08)
    p.restore()

    rim = QLinearGradient(-rx, -ry, rx, ry)
    rim.setColorAt(0.0, QColor("#7df0b8"))
    rim.setColorAt(1.0, QColor("#2a8f63"))
    p.setPen(QPen(QBrush(rim), max(1.6, w * 0.045)))
    p.setBrush(Qt.NoBrush)
    p.drawPath(almond)
    p.restore()


# --------------------------------------------------------------------------
# settings dialog
# --------------------------------------------------------------------------
class ModelFetcher(QObject):
    done = Signal(list)
    failed = Signal(str)

    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        try:
            self.done.emit(fetch_models(self.cfg))
        except Exception as exc:
            self.failed.emit(str(exc))


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        cfg = load_config()
        set_language(cfg.get("uiLang"), cfg.get("answerLang"))
        self.cfg = cfg
        self._result = False
        self._filling = False
        self._orig_ui = UI_LANG
        self._orig_answer = ANSWER_LANG
        # Keep the window title stable (English) for the Hyprland float rule;
        # the visible heading inside the card is fully localized.
        self.setWindowTitle("Chashm Settings")
        self.setModal(True)
        self.setMinimumWidth(520)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setStyleSheet("""
            QDialog { background: transparent; }
            #card { background: rgba(8,14,11,245); border: 1px solid rgba(214,245,227,32); border-radius: 20px; }
            QLabel { color: #d6f5e3; }
            QLabel#hint { color: #8fb8a1; font-size: 12px; }
            QLabel.field { color: #8fb8a1; font-size: 12px; }
            QLineEdit { background: rgba(0,0,0,90); border: 1px solid rgba(214,245,227,30); border-radius: 11px;
                        color: #d6f5e3; padding: 9px 12px; font-size: 13px; selection-background-color: #1e6a4a; }
            QLineEdit:focus { border-color: #32d583; }
            QComboBox { background: rgba(0,0,0,90); border: 1px solid rgba(214,245,227,30); border-radius: 11px;
                        color: #d6f5e3; padding: 7px 12px; font-size: 13px; }
            QComboBox QAbstractItemView { background: #0a140e; color: #d6f5e3; selection-background-color: #144a34; border: 1px solid rgba(214,245,227,30); }
            QComboBox QLineEdit { background: transparent; border: none; padding: 0 4px; }
            QPushButton { background: rgba(214,245,227,16); border: 1px solid rgba(214,245,227,30); border-radius: 11px;
                          color: #d6f5e3; padding: 8px 14px; font-size: 13px; }
            QPushButton:hover { border-color: #32d583; }
            QPushButton#primary { background: rgba(50,213,131,110); border-color: rgba(50,213,131,140); color: #eafff3; }
            QPushButton#primary:hover { background: rgba(50,213,131,160); }
        """)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        card = QWidget()
        card.setObjectName("card")
        outer.addWidget(card)

        v = QVBoxLayout(card)
        v.setContentsMargins(22, 20, 22, 20)
        v.setSpacing(11)

        head = QHBoxLayout()
        self.eye = EyeWidget(46, 28)
        head.addWidget(self.eye)
        self.titleLabel = QLabel("")
        head.addWidget(self.titleLabel)
        head.addStretch(1)
        self.closeBtn = QPushButton("×")
        self.closeBtn.setFixedWidth(34)
        self.closeBtn.clicked.connect(lambda _=False: self.reject())
        head.addWidget(self.closeBtn)
        v.addLayout(head)

        self.hintLabel = QLabel("")
        self.hintLabel.setObjectName("hint")
        self.hintLabel.setWordWrap(True)
        v.addWidget(self.hintLabel)

        self.lblMode = self._label()
        v.addWidget(self.lblMode)
        self.mode = QComboBox()
        v.addWidget(self.mode)
        self._fill_mode_combo()
        self.mode.currentIndexChanged.connect(self._mode_changed)

        # --- BYOK section (own OpenAI-compatible API key)
        self.byokBox = QWidget()
        bv = QVBoxLayout(self.byokBox)
        bv.setContentsMargins(0, 0, 0, 0)
        bv.setSpacing(8)
        self.lblBase = self._label()
        bv.addWidget(self.lblBase)
        self.baseUrl = QLineEdit(cfg.get("baseUrl", DEFAULT_BASE_URL))
        self.baseUrl.setFont(mono_font(12))
        bv.addWidget(self.baseUrl)

        self.lblKey = self._label()
        bv.addWidget(self.lblKey)
        self.apiKey = QLineEdit()
        self.apiKey.setEchoMode(QLineEdit.Password)
        self.apiKey.setFont(mono_font(12))
        bv.addWidget(self.apiKey)

        self.lblModel = self._label()
        bv.addWidget(self.lblModel)
        self.model = QComboBox()
        self.model.setEditable(True)
        self.model.lineEdit().setFont(mono_font(12))
        if cfg.get("model"):
            self.model.addItem(cfg["model"], cfg["model"])
        bv.addWidget(self.model)

        fetch_row = QHBoxLayout()
        self.fetchBtn = QPushButton("")
        self.fetchBtn.clicked.connect(lambda _=False: self._fetch())
        fetch_row.addWidget(self.fetchBtn)
        fetch_row.addStretch(1)
        bv.addLayout(fetch_row)
        v.addWidget(self.byokBox)

        # --- Chashm account / subscription (service) section
        self.serviceBox = QWidget()
        sv = QVBoxLayout(self.serviceBox)
        sv.setContentsMargins(0, 0, 0, 0)
        sv.setSpacing(8)
        self.lblServer = self._label()
        sv.addWidget(self.lblServer)
        self.serverUrl = QLineEdit(cfg.get("serverUrl", ""))
        self.serverUrl.setPlaceholderText("https://chashm.example.com")
        self.serverUrl.setFont(mono_font(12))
        sv.addWidget(self.serverUrl)

        self.lblIdentifier = self._label()
        sv.addWidget(self.lblIdentifier)
        self.identifier = QLineEdit(cfg.get("account", {}).get("username", ""))
        sv.addWidget(self.identifier)

        self.lblPassword = self._label()
        sv.addWidget(self.lblPassword)
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        sv.addWidget(self.password)

        svc_row = QHBoxLayout()
        self.loginBtn = QPushButton("")
        self.loginBtn.clicked.connect(lambda _=False: self._service_login())
        svc_row.addWidget(self.loginBtn)
        self.logoutBtn = QPushButton("")
        self.logoutBtn.clicked.connect(lambda _=False: self._service_logout())
        svc_row.addWidget(self.logoutBtn)
        self.panelBtn = QPushButton("")
        self.panelBtn.clicked.connect(lambda _=False: self._open_account_panel())
        svc_row.addWidget(self.panelBtn)
        svc_row.addStretch(1)
        sv.addLayout(svc_row)

        self.accountLabel = QLabel("")
        self.accountLabel.setWordWrap(True)
        sv.addWidget(self.accountLabel)
        self.quotaLabel = QLabel("")
        self.quotaLabel.setObjectName("hint")
        self.quotaLabel.setWordWrap(True)
        sv.addWidget(self.quotaLabel)
        self.upgradeLabel = QLabel("")
        self.upgradeLabel.setObjectName("hint")
        self.upgradeLabel.setWordWrap(True)
        self.upgradeLabel.setTextFormat(Qt.RichText)
        self.upgradeLabel.setTextInteractionFlags(Qt.TextBrowserInteraction)
        self.upgradeLabel.setOpenExternalLinks(True)
        sv.addWidget(self.upgradeLabel)
        self.serverUrl.textEdited.connect(lambda _t: self._refresh_account_labels())
        v.addWidget(self.serviceBox)

        lang_row = QHBoxLayout()
        lang_row.setSpacing(12)
        ui_col = QVBoxLayout()
        ui_col.setSpacing(5)
        self.lblUi = self._label()
        ui_col.addWidget(self.lblUi)
        self.uiLang = QComboBox()
        ui_col.addWidget(self.uiLang)
        ans_col = QVBoxLayout()
        ans_col.setSpacing(5)
        self.lblAnswer = self._label()
        ans_col.addWidget(self.lblAnswer)
        self.answerLang = QComboBox()
        ans_col.addWidget(self.answerLang)
        lang_row.addLayout(ui_col, 1)
        lang_row.addLayout(ans_col, 1)
        v.addLayout(lang_row)

        self._fill_lang_combos()
        self.uiLang.currentIndexChanged.connect(self._lang_changed)
        self.answerLang.currentIndexChanged.connect(self._lang_changed)

        row = QHBoxLayout()
        row.addStretch(1)
        self.saveBtn = QPushButton("")
        self.saveBtn.setObjectName("primary")
        self.saveBtn.setDefault(True)
        self.saveBtn.clicked.connect(lambda _=False: self._save())
        row.addWidget(self.saveBtn)
        v.addLayout(row)

        self.status = QLabel("")
        self.status.setObjectName("hint")
        self.status.setWordWrap(True)
        v.addWidget(self.status)

        self._retranslate()

    @staticmethod
    def _lang_display(code: str) -> str:
        en, native, _rtl = LANG_BY_CODE[code]
        return f"{native} — {en}" if native != en else en

    def _fill_lang_combos(self):
        self._filling = True
        try:
            cur_ui = self.uiLang.currentData() if self.uiLang.count() else UI_LANG
            cur_ans = self.answerLang.currentData() if self.answerLang.count() else ANSWER_LANG
            self.uiLang.clear()
            for code in UI_LANGS:
                self.uiLang.addItem(self._lang_display(code), code)
            i = self.uiLang.findData(cur_ui)
            self.uiLang.setCurrentIndex(i if i >= 0 else 0)
            self.answerLang.clear()
            self.answerLang.addItem(t("lang_auto"), "auto")
            for code, _en, _native, _rtl in LANGS:
                self.answerLang.addItem(self._lang_display(code), code)
            j = self.answerLang.findData(cur_ans)
            self.answerLang.setCurrentIndex(j if j >= 0 else 0)
        finally:
            self._filling = False

    def _lang_changed(self, *_):
        if self._filling:
            return
        ui = self.uiLang.currentData() or "fa"
        ans = self.answerLang.currentData() or "auto"
        set_language(ui, ans)
        self._fill_lang_combos()
        self._retranslate()
        self._set_status("")

    def _fill_mode_combo(self):
        prev = self.mode.currentData() if self.mode.count() else (self.cfg.get("mode") or "byok")
        if prev not in ("byok", "service"):
            prev = "byok"
        self._filling = True
        try:
            self.mode.clear()
            self.mode.addItem(t("mode_byok"), "byok")
            self.mode.addItem(t("mode_service"), "service")
            idx = self.mode.findData(prev)
            self.mode.setCurrentIndex(idx if idx >= 0 else 0)
        finally:
            self._filling = False

    def _current_mode(self) -> str:
        return self.mode.currentData() or "byok"

    def _mode_changed(self, *_):
        if self._filling:
            return
        self._apply_mode_visibility()
        self._set_status("")

    def _apply_mode_visibility(self):
        service = self._current_mode() == "service"
        self.byokBox.setVisible(not service)
        self.serviceBox.setVisible(service)
        self._refresh_account_labels()

    def _refresh_account_labels(self):
        if not hasattr(self, "accountLabel"):
            return
        cfg = load_config()
        token = cfg.get("token", "")
        acct = cfg.get("account") or {}
        name = acct.get("username") or ""
        if token and name:
            self.accountLabel.setText(t("service_login_ok", name=name))
        else:
            self.accountLabel.setText(t("service_not_logged_in"))
        rem, lim = acct.get("quota_remaining"), acct.get("quota_limit")
        if token and name and rem is not None and lim is not None:
            self.quotaLabel.setText(t("service_quota", plan=service_plan_label(acct.get("plan")),
                                        remaining=rem, limit=lim))
        else:
            self.quotaLabel.setText("")
        if hasattr(self, "logoutBtn"):
            self.logoutBtn.setEnabled(bool(token))
        base = self.serverUrl.text().strip().rstrip("/") if hasattr(self, "serverUrl") else ""
        if valid_base_url(base):
            url = base + "/app#plans"
            link = '<a href="%s" style="color:#7df0b8">%s</a>' % (html.escape(url), html.escape(url))
            self.upgradeLabel.setText(t("upgrade_hint", url=link))
            self.upgradeLabel.setVisible(True)
        else:
            self.upgradeLabel.setVisible(False)

    def _retranslate(self):
        rtl = UI_LANG in RTL_LANGS
        self.setFont(ui_font(13))
        self.setLayoutDirection(Qt.RightToLeft if rtl else Qt.LeftToRight)
        self.titleLabel.setText(t("settings_title"))
        self.titleLabel.setFont(ui_font(16, QFont.Bold))
        self.titleLabel.setStyleSheet("color:#d6f5e3;")
        self.hintLabel.setText(t("settings_hint"))
        self.hintLabel.setFont(ui_font(12))
        self._fill_mode_combo()
        for lab, key in ((self.lblMode, "mode_label"),
                         (self.lblBase, "lbl_base_url"), (self.lblKey, "lbl_api_key"),
                         (self.lblModel, "lbl_model"), (self.lblUi, "lbl_ui_lang"),
                         (self.lblAnswer, "lbl_answer_lang"),
                         (self.lblServer, "server_url_label"),
                         (self.lblIdentifier, "service_identifier"),
                         (self.lblPassword, "service_password")):
            lab.setText(t(key))
            lab.setFont(ui_font(12))
        key = self.cfg.get("apiKey", "")
        self.apiKey.setPlaceholderText(
            (t("key_saved_prefix") + key[:4] + "…" + key[-4:]) if len(key) > 10 else "sk-..."
        )
        self.model.lineEdit().setPlaceholderText(t("model_placeholder"))
        self.fetchBtn.setText(t("fetch_models"))
        self.saveBtn.setText(t("save"))
        self.loginBtn.setText(t("service_login"))
        self.logoutBtn.setText(t("service_logout"))
        self.panelBtn.setText("پنل حساب" if ui_rtl() else "Account Panel")
        self.fetchBtn.setFont(ui_font(13))
        self.saveBtn.setFont(ui_font(13))
        self.loginBtn.setFont(ui_font(13))
        self.logoutBtn.setFont(ui_font(13))
        self.panelBtn.setFont(ui_font(13))
        self.closeBtn.setFont(ui_font(16))
        self.uiLang.setFont(ui_font(13))
        self.answerLang.setFont(ui_font(13))
        self.mode.setFont(ui_font(13))
        self.accountLabel.setFont(ui_font(12))
        self.quotaLabel.setFont(ui_font(12))
        self.upgradeLabel.setFont(ui_font(12))
        self.status.setFont(ui_font(12))
        self._apply_mode_visibility()

    def _label(self):
        lab = QLabel("")
        lab.setProperty("class", "field")
        lab.setStyleSheet("color:#8fb8a1;font-size:12px;")
        return lab

    def _set_status(self, text, err=False):
        self.status.setText(text)
        self.status.setStyleSheet("color:%s;font-size:12px;" % ("#ff9aa5" if err else "#8fb8a1"))

    def _fetch(self):
        if self._current_mode() != "byok":
            return
        cfg = load_config()
        base = self.baseUrl.text().strip().rstrip("/") or cfg.get("baseUrl", DEFAULT_BASE_URL)
        if not valid_base_url(base):
            self._set_status(t("status_invalid_url"), True)
            return
        cfg["baseUrl"] = base
        if self.apiKey.text().strip():
            cfg["apiKey"] = self.apiKey.text().strip()
        if not cfg.get("apiKey"):
            self._set_status(t("status_enter_key_first"), True)
            return
        self.fetchBtn.setEnabled(False)
        self._set_status(t("status_fetching"))
        self.fetcher = ModelFetcher(cfg)
        self.fetcher.done.connect(self._models)
        self.fetcher.failed.connect(self._models_failed)
        self.fetcher.start()

    def _models(self, ids):
        self.fetchBtn.setEnabled(True)
        cur = self.model.currentText().strip()
        self.model.clear()
        if cur and cur not in ids:
            self.model.addItem(cur, cur)
        for m in ids:
            self.model.addItem(m, m)
        if cur:
            self.model.setCurrentText(cur)
        if ids:
            self._set_status(t("status_models_count", n=len(ids)))
        else:
            self._set_status(t("status_no_models"), True)

    def _models_failed(self, msg):
        self.fetchBtn.setEnabled(True)
        self._set_status(msg, True)

    def _service_login(self):
        base = self.serverUrl.text().strip().rstrip("/")
        if not valid_base_url(base):
            self._set_status(t("status_server_invalid"), True)
            return
        ident = self.identifier.text().strip()
        password = self.password.text()
        if not ident or not password:
            self._set_status(t("service_need_login"), True)
            return
        self.loginBtn.setEnabled(False)
        self._set_status(t("status_logging_in"))
        worker = LoginWorker(base, ident, password)
        self._login_worker = worker
        worker.done.connect(lambda data, w=worker: self._login_done(data, w))
        worker.failed.connect(lambda msg, w=worker: self._login_failed(msg, w))
        worker.start()

    def _login_done(self, data, worker=None):
        if worker is not None and worker is not self._login_worker:
            return
        self._login_worker = None
        cfg = load_config()
        user = data.get("user") or {}
        quota = data.get("quota") or {}
        cfg["mode"] = "service"
        cfg["serverUrl"] = self.serverUrl.text().strip().rstrip("/")
        cfg["token"] = str(data.get("token") or "")
        cfg["account"] = {
            "username": str(user.get("username") or ""),
            "plan": str(quota.get("plan_id") or user.get("plan") or "free"),
            "quota_remaining": quota.get("quota_remaining"),
            "quota_limit": quota.get("quota_limit"),
        }
        save_config(cfg)
        self.cfg = cfg
        self.identifier.setText(cfg["account"]["username"])
        self.password.clear()
        self.loginBtn.setEnabled(True)
        self._refresh_account_labels()
        if cfg["account"]["quota_remaining"] is not None and cfg["account"]["quota_limit"] is not None:
            self._set_status(t("service_quota", plan=service_plan_label(cfg["account"]["plan"]),
                               remaining=cfg["account"]["quota_remaining"],
                               limit=cfg["account"]["quota_limit"]))
        else:
            self._set_status(t("service_login_ok", name=cfg["account"]["username"]))

    def _login_failed(self, msg, worker=None):
        if worker is not None and worker is not self._login_worker:
            return
        self._login_worker = None
        self.loginBtn.setEnabled(True)
        self._set_status(msg, True)

    def _service_logout(self):
        cfg = load_config()
        old = {"serverUrl": cfg.get("serverUrl", ""), "token": cfg.get("token", "")}
        if old["token"]:
            threading.Thread(target=service_logout, args=(old,), daemon=True).start()
        cfg["token"] = ""
        cfg["account"] = {"username": "", "plan": "free", "quota_remaining": None, "quota_limit": None}
        save_config(cfg)
        self.cfg = cfg
        self.password.clear()
        self._refresh_account_labels()
        self._set_status(t("service_not_logged_in"))

    def _open_account_panel(self):
        cfg = load_config()
        # Use current server URL field if user typed one.
        server = self.serverUrl.text().strip().rstrip("/")
        if server:
            cfg["serverUrl"] = server
        dlg = AccountDialog(self, cfg=cfg)
        dlg.exec()
        self.cfg = load_config()
        self._refresh_account_labels()

    def _save(self):
        cfg = load_config()
        mode = self._current_mode()
        if mode == "service":
            base = self.serverUrl.text().strip().rstrip("/")
            if not base.startswith(("http://", "https://")):
                self._set_status(t("status_url_scheme"), True)
                return
            if not valid_base_url(base):
                self._set_status(t("status_server_invalid"), True)
                return
            stored_server = str(cfg.get("serverUrl") or "").rstrip("/")
            if base != stored_server:
                # The saved token belongs to another server; require a fresh sign-in.
                if cfg.get("token") or cfg.get("account", {}).get("username"):
                    cfg["token"] = ""
                    cfg["account"] = {"username": "", "plan": "free",
                                      "quota_remaining": None, "quota_limit": None}
                    cfg["serverUrl"] = base
                    save_config(cfg)
                    self.cfg = cfg
                    self._refresh_account_labels()
                self._set_status(t("service_need_login"), True)
                return
            if not cfg.get("token"):
                self._set_status(t("service_need_login"), True)
                return
            cfg["mode"] = "service"
            cfg["serverUrl"] = base
        else:
            base = self.baseUrl.text().strip().rstrip("/")
            if not base.startswith(("http://", "https://")):
                self._set_status(t("status_url_scheme"), True)
                return
            if not valid_base_url(base):
                self._set_status(t("status_invalid_url"), True)
                return
            cfg["baseUrl"] = base
            if self.apiKey.text().strip():
                cfg["apiKey"] = self.apiKey.text().strip()
            cfg["model"] = self.model.currentText().strip()
            if not cfg.get("apiKey"):
                self._set_status(t("status_enter_key"), True)
                return
            if not cfg.get("model"):
                self._set_status(t("status_pick_model"), True)
                return
            cfg["mode"] = "byok"
        cfg["uiLang"] = self.uiLang.currentData() or "fa"
        cfg["answerLang"] = self.answerLang.currentData() or "auto"
        set_language(cfg["uiLang"], cfg["answerLang"])
        save_config(cfg)
        self.cfg = cfg
        self._result = True
        self.accept()

    def reject(self):
        if not self._result:
            set_language(self._orig_ui, self._orig_answer)
        super().reject()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.reject()
            return
        super().keyPressEvent(e)


# --------------------------------------------------------------------------
# widgets
# --------------------------------------------------------------------------
class PulseLabel(QWidget):
    """Small label that bounces dots while waiting."""

    def __init__(self, text=None, parent=None):
        super().__init__(parent)
        self.text = text or t("waiting")
        self.t = 0.0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(40)
        self.setFixedHeight(26)

    def _tick(self):
        self.t += 0.04
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QColor("#8fb8a1"))
        p.setFont(ui_font(12))
        fm = p.fontMetrics()
        x = 0
        p.drawText(0, 18, self.text)
        x = fm.horizontalAdvance(self.text) + 8
        for i in range(3):
            k = (self.t * 2.2 + i * 0.28) % 1.0
            alpha = int(80 + 175 * (0.5 + 0.5 * abs(k * 2 - 1)))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(125, 240, 184, alpha))
            p.drawEllipse(QPointF(x + i * 10, 13 - (4 if 0.35 < k < 0.65 else 0)), 3, 3)


class EyeWidget(QWidget):
    """The little eye: follows the mouse, blinks, scans while thinking."""

    def __init__(self, w=46, h=28, parent=None):
        super().__init__(parent)
        self.setFixedSize(w, h)
        self.scanning = False
        self.t = 0.0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(33)

    def _tick(self):
        self.t += 0.033
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        gp = QCursor.pos()
        g = self.mapFromGlobal(gp)
        w, h = self.width(), self.height()
        dx = (g.x() - w / 2) / max(1, w)
        dy = (g.y() - h / 2) / max(1, h)
        dx = max(-1.0, min(1.0, dx * 3))
        dy = max(-1.0, min(1.0, dy * 3))
        draw_eye(p, w, h, self.t, self.scanning, (dx, dy))


class Chip(QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet("""
            QPushButton { background: rgba(214,245,227,14); border: 1px solid rgba(214,245,227,26);
                          border-radius: 15px; color: #a9cdb9; padding: 5px 14px; font-size: 12px; }
            QPushButton:hover { color: #7df0b8; border-color: #32d583; background: rgba(50,213,131,26); }
        """)


class ImageCard(QWidget):
    """Selected crop with rounded corners, green frame and a scanning beam."""

    def __init__(self, pix: QPixmap, parent=None):
        super().__init__(parent)
        self.pix = pix
        self.scanning = True
        self.t = 0.0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(16)
        iw, ih = pix.width(), pix.height()
        max_w, max_h = 520, 240
        scale = min(max_w / iw, max_h / ih, 2.0)
        self.setFixedSize(int(iw * scale), int(ih * scale))

    def _tick(self):
        if self.scanning:
            self.t += 0.016
            self.update()

    def stop_scan(self):
        self.scanning = False
        self.timer.stop()
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        w, h = self.width(), self.height()
        r = QRectF(0.5, 0.5, w - 1, h - 1)
        path = QPainterPath()
        path.addRoundedRect(r, 16, 16)

        p.save()
        p.setClipPath(path)
        scaled = self.pix.scaled(w, h, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        sx = (scaled.width() - w) // 2
        sy = (scaled.height() - h) // 2
        p.drawPixmap(0, 0, scaled, sx, sy, w, h)

        # dark gradient at bottom for readability
        grad = QLinearGradient(0, h * 0.55, 0, h)
        grad.setColorAt(0, QColor(5, 8, 6, 0))
        grad.setColorAt(1, QColor(5, 8, 6, 170))
        p.fillRect(0, 0, w, h, QBrush(grad))

        if self.scanning:
            ph = (self.t * 0.62) % 1.0
            y = ph * (h + 80) - 40
            band = QLinearGradient(0, y - 40, 0, y + 40)
            band.setColorAt(0, QColor(125, 240, 184, 0))
            band.setColorAt(0.5, QColor(125, 240, 184, 70))
            band.setColorAt(1, QColor(125, 240, 184, 0))
            p.fillRect(0, int(y - 40), w, 80, QBrush(band))
            p.setPen(QPen(QColor(125, 240, 184, 220), 1.6))
            p.drawLine(0, int(y), w, int(y))
        p.restore()

        # border glow
        if self.scanning:
            glow = 0.55 + 0.45 * abs(((self.t * 1.4) % 1.0) * 2 - 1)
            p.setPen(QPen(QColor(125, 240, 184, int(60 * glow)), 6))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(r.adjusted(-1, -1, 1, 1), 17, 17)
        p.setPen(QPen(QColor(125, 240, 184, 180), 1.4))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(r, 16, 16)



class AccountDialog(QDialog):
    def __init__(self, parent=None, cfg=None):
        super().__init__(parent)
        self.cfg = dict(cfg or load_config())
        self.me = None
        self.plans = []
        self.payments = []
        self.admin_users = []
        self.admin_payments = []
        self._worker = None
        self.setWindowTitle("Chashm Account Panel")
        self.setMinimumSize(900, 640)
        self.setStyleSheet("""
            QDialog { background: #0b1411; color: #e7f3ec; }
            QLabel { color: #e7f3ec; font-size: 13px; }
            QLineEdit, QTextEdit, QComboBox, QSpinBox {
                background: #121d18; border: 1px solid #29453a; border-radius: 10px;
                color: #e7f3ec; padding: 8px 10px; selection-background-color: #2f7a57;
            }
            QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus { border-color: #45c98a; }
            QPushButton {
                background: #16261f; border: 1px solid #2f5a46; border-radius: 10px;
                color: #e7f3ec; padding: 8px 14px; min-height: 18px;
            }
            QPushButton:hover { background: #1b3329; border-color: #45c98a; }
            QPushButton#primary { background: #2f8a61; border-color: #45c98a; color: #ffffff; font-weight: 600; }
            QPushButton#primary:hover { background: #36a06f; }
            QTabWidget::pane { border: 1px solid #223a31; border-radius: 14px; background: #0f1915; top: -1px; }
            QTabBar::tab {
                background: #121d18; color: #a9c7ba; padding: 10px 16px; margin-right: 4px;
                border-top-left-radius: 10px; border-top-right-radius: 10px; border: 1px solid #223a31; border-bottom: none;
            }
            QTabBar::tab:selected { background: #182a22; color: #f2fbf7; }
            QTabBar::tab:hover { color: #e7f3ec; }
            QTableWidget {
                background: #101a16; border: 1px solid #223a31; border-radius: 10px;
                gridline-color: #223a31; color: #e7f3ec; alternate-background-color: #13201b;
            }
            QTableWidget::item { padding: 6px; }
            QHeaderView::section { background: #16261f; color: #d9ece3; border: none; border-bottom: 1px solid #223a31; padding: 8px; font-weight: 600; }
            QGroupBox { border: 1px solid #223a31; border-radius: 12px; margin-top: 12px; padding: 14px 10px 10px 10px; background: #101a16; }
            QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; color: #bfe0d1; }
            QScrollArea { border: none; background: transparent; }
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(14)

        top = QHBoxLayout()
        self.title = QLabel("پنل حساب چشم" if ui_rtl() else "Chashm Account Panel")
        self.title.setFont(ui_font(20, QFont.Bold))
        self.title.setStyleSheet("color:#f3fbf7;")
        top.addWidget(self.title)
        top.addStretch(1)
        self.statusLbl = QLabel("")
        top.addWidget(self.statusLbl)
        self.refreshBtn = QPushButton("بازخوانی" if ui_rtl() else "Refresh")
        self.refreshBtn.clicked.connect(self.refresh_all)
        top.addWidget(self.refreshBtn)
        self.closeBtn2 = QPushButton("بستن" if ui_rtl() else "Close")
        self.closeBtn2.clicked.connect(self.accept)
        top.addWidget(self.closeBtn2)
        root.addLayout(top)

        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)

        self._build_dashboard_tab()
        self._build_plans_tab()
        self._build_payments_tab()
        self._build_account_tab()
        self._build_admin_tab()

        self.refresh_all()

    def _L(self, fa, en):
        return fa if ui_rtl() else en

    def _set_status(self, msg, err=False):
        self.statusLbl.setText(msg)
        self.statusLbl.setStyleSheet("color:#ff9b9b;" if err else "color:#8fb8a1;")

    def _cfg(self):
        # merge latest token/server from disk
        disk = load_config()
        self.cfg.update({k: disk.get(k) for k in ("serverUrl", "token", "mode", "account")})
        return self.cfg

    def _api(self, method, path, payload=None, timeout=20):
        return service_api(self._cfg(), method, path, payload=payload, timeout=timeout)

    def _run(self, fn, ok, fail=None):
        def work():
            try:
                res = fn()
            except Exception as exc:
                msg = str(exc)
                QTimer.singleShot(0, lambda m=msg: (fail(m) if fail else self._set_status(m, True)))
                return
            QTimer.singleShot(0, lambda r=res: ok(r))
        threading.Thread(target=work, daemon=True).start()

    # ---------- dashboard ----------
    def _build_dashboard_tab(self):
        w = QWidget(); v = QVBoxLayout(w)
        self.dashInfo = QLabel("")
        self.dashInfo.setWordWrap(True)
        self.dashInfo.setFont(ui_font(13))
        v.addWidget(self.dashInfo)
        self.dashQuota = QLabel("")
        self.dashQuota.setWordWrap(True)
        v.addWidget(self.dashQuota)
        box = QGroupBox(self._L("خلاصه", "Summary"))
        form = QFormLayout(box)
        self.dashUser = QLabel("-"); form.addRow(self._L("کاربر", "User"), self.dashUser)
        self.dashPlan = QLabel("-"); form.addRow(self._L("پلن", "Plan"), self.dashPlan)
        self.dashUsed = QLabel("-"); form.addRow(self._L("مصرف", "Usage"), self.dashUsed)
        self.dashRenew = QLabel("-"); form.addRow(self._L("تمدید/پایان", "Renews/Ends"), self.dashRenew)
        v.addWidget(box)
        v.addStretch(1)
        self.tabs.addTab(w, self._L("داشبورد", "Dashboard"))

    # ---------- plans ----------
    def _build_plans_tab(self):
        w = QWidget(); v = QVBoxLayout(w)
        self.plansTable = QTableWidget(0, 5)
        self.plansTable.setHorizontalHeaderLabels([self._L("پلن","Plan"), self._L("قیمت","Price"), self._L("دوره","Period"), self._L("سهمیه","Quota"), self._L("شناسه","ID")])
        self.plansTable.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.plansTable.setSelectionBehavior(QTableWidget.SelectRows)
        self.plansTable.setEditTriggers(QTableWidget.NoEditTriggers)
        v.addWidget(self.plansTable, 1)
        row = QHBoxLayout()
        self.buyBtn = QPushButton(self._L("خرید پلن انتخاب‌شده", "Buy selected plan"))
        self.buyBtn.setObjectName("primary")
        self.buyBtn.clicked.connect(self.buy_selected_plan)
        row.addWidget(self.buyBtn)
        row.addStretch(1)
        v.addLayout(row)
        self.planNote = QLabel(self._L("پس از ایجاد سفارش، در تب پرداخت‌ها رسید را آپلود کنید.", "After creating an order, upload receipt in Payments tab."))
        self.planNote.setWordWrap(True)
        v.addWidget(self.planNote)
        self.tabs.addTab(w, self._L("پلن‌ها", "Plans"))

    # ---------- payments ----------
    def _build_payments_tab(self):
        w = QWidget(); v = QVBoxLayout(w)
        self.payTable = QTableWidget(0, 6)
        self.payTable.setHorizontalHeaderLabels([self._L("شناسه","ID"), self._L("پلن","Plan"), self._L("مبلغ","Amount"), self._L("وضعیت","Status"), self._L("تاریخ","Created"), self._L("یادداشت","Note")])
        self.payTable.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.payTable.setSelectionBehavior(QTableWidget.SelectRows)
        self.payTable.setEditTriggers(QTableWidget.NoEditTriggers)
        v.addWidget(self.payTable, 1)
        form = QFormLayout()
        self.receiptPath = QLineEdit(); self.receiptPath.setPlaceholderText(self._L("فایل رسید انتخاب نشده", "No receipt selected"))
        pick = QPushButton(self._L("انتخاب رسید...", "Choose receipt...")); pick.clicked.connect(self.pick_receipt)
        r1 = QHBoxLayout(); r1.addWidget(self.receiptPath,1); r1.addWidget(pick)
        fw = QWidget(); fw.setLayout(r1)
        form.addRow(self._L("رسید", "Receipt"), fw)
        self.txRef = QLineEdit(); form.addRow(self._L("شماره پیگیری", "Reference"), self.txRef)
        self.txDate = QLineEdit(); self.txDate.setPlaceholderText("YYYY-MM-DD"); form.addRow(self._L("تاریخ انتقال", "Transfer date"), self.txDate)
        self.txNote = QLineEdit(); form.addRow(self._L("یادداشت", "Note"), self.txNote)
        v.addLayout(form)
        row = QHBoxLayout()
        up = QPushButton(self._L("آپلود رسید برای سفارش انتخاب‌شده", "Upload receipt for selected order")); up.setObjectName("primary"); up.clicked.connect(self.upload_receipt)
        cancel = QPushButton(self._L("لغو سفارش", "Cancel order")); cancel.clicked.connect(self.cancel_payment)
        row.addWidget(up); row.addWidget(cancel); row.addStretch(1)
        v.addLayout(row)
        self.payHint = QLabel("")
        self.payHint.setWordWrap(True)
        v.addWidget(self.payHint)
        self.payInfoBox = QLabel("")
        self.payInfoBox.setWordWrap(True)
        self.payInfoBox.setStyleSheet("color:#b7d8c8;")
        v.addWidget(self.payInfoBox)
        self.tabs.addTab(w, self._L("پرداخت‌ها", "Payments"))

    # ---------- account ----------
    def _build_account_tab(self):
        w = QWidget(); v = QVBoxLayout(w)
        box = QGroupBox(self._L("ورود به حساب", "Sign in"))
        form = QFormLayout(box)
        self.accServer = QLineEdit(self.cfg.get("serverUrl", "")); form.addRow(self._L("آدرس سرور", "Server URL"), self.accServer)
        self.accUser = QLineEdit(); form.addRow(self._L("نام کاربری/ایمیل", "Username/Email"), self.accUser)
        self.accPass = QLineEdit(); self.accPass.setEchoMode(QLineEdit.Password); form.addRow(self._L("رمز عبور", "Password"), self.accPass)
        self.accEmail = QLineEdit(); form.addRow(self._L("ایمیل (برای ثبت‌نام)", "Email (for register)"), self.accEmail)
        row = QHBoxLayout()
        login = QPushButton(self._L("ورود", "Login")); login.setObjectName("primary"); login.clicked.connect(self.panel_login)
        reg = QPushButton(self._L("ثبت‌نام", "Register")); reg.clicked.connect(self.panel_register)
        logout = QPushButton(self._L("خروج", "Logout")); logout.clicked.connect(self.panel_logout)
        row.addWidget(login); row.addWidget(reg); row.addWidget(logout); row.addStretch(1)
        form.addRow(row)
        v.addWidget(box)

        pbox = QGroupBox(self._L("تغییر رمز عبور", "Change password"))
        pf = QFormLayout(pbox)
        self.curPass = QLineEdit(); self.curPass.setEchoMode(QLineEdit.Password); pf.addRow(self._L("رمز فعلی","Current password"), self.curPass)
        self.newPass = QLineEdit(); self.newPass.setEchoMode(QLineEdit.Password); pf.addRow(self._L("رمز جدید","New password"), self.newPass)
        ch = QPushButton(self._L("تغییر رمز", "Change password")); ch.clicked.connect(self.change_password)
        pf.addRow(ch)
        v.addWidget(pbox)

        sbox = QGroupBox(self._L("نشست‌ها", "Sessions"))
        sv = QVBoxLayout(sbox)
        self.sessionsList = QTableWidget(0, 4)
        self.sessionsList.setHorizontalHeaderLabels([self._L("شناسه","ID"), self._L("نوع","Kind"), self._L("IP","IP"), self._L("آخرین بازدید","Last seen")])
        self.sessionsList.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.sessionsList.setEditTriggers(QTableWidget.NoEditTriggers)
        sv.addWidget(self.sessionsList)
        srow = QHBoxLayout()
        rs = QPushButton(self._L("بازخوانی نشست‌ها", "Refresh sessions")); rs.clicked.connect(self.load_sessions)
        ro = QPushButton(self._L("خروج سایر نشست‌ها", "Logout others")); ro.clicked.connect(self.logout_others)
        srow.addWidget(rs); srow.addWidget(ro); srow.addStretch(1)
        sv.addLayout(srow)
        v.addWidget(sbox)
        v.addStretch(1)
        self.tabs.addTab(w, self._L("حساب", "Account"))

    # ---------- admin ----------
    def _build_admin_tab(self):
        self.adminTab = QTabWidget()
        # overview
        ov = QWidget(); ovl = QVBoxLayout(ov)
        self.adminOverview = QLabel("")
        self.adminOverview.setWordWrap(True)
        self.adminOverview.setFont(ui_font(12))
        ovl.addWidget(self.adminOverview)
        ovl.addStretch(1)
        self.adminTab.addTab(ov, self._L("نمای کلی","Overview"))

        # payments
        pw = QWidget(); pvl = QVBoxLayout(pw)
        self.adminPayTable = QTableWidget(0, 7)
        self.adminPayTable.setHorizontalHeaderLabels([self._L("ID","ID"), self._L("کاربر","User"), self._L("پلن","Plan"), self._L("مبلغ","Amount"), self._L("وضعیت","Status"), self._L("رسید","Receipt"), self._L("یادداشت","Note")])
        self.adminPayTable.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.adminPayTable.setSelectionBehavior(QTableWidget.SelectRows)
        self.adminPayTable.setEditTriggers(QTableWidget.NoEditTriggers)
        pvl.addWidget(self.adminPayTable, 1)
        arow = QHBoxLayout()
        self.adminNote = QLineEdit(); self.adminNote.setPlaceholderText(self._L("یادداشت ادمین", "Admin note"))
        approve = QPushButton(self._L("تأیید", "Approve")); approve.setObjectName("primary"); approve.clicked.connect(self.admin_approve)
        reject = QPushButton(self._L("رد", "Reject")); reject.clicked.connect(self.admin_reject)
        refresh = QPushButton(self._L("بازخوانی", "Refresh")); refresh.clicked.connect(self.load_admin_payments)
        arow.addWidget(self.adminNote,1); arow.addWidget(approve); arow.addWidget(reject); arow.addWidget(refresh)
        pvl.addLayout(arow)
        self.adminTab.addTab(pw, self._L("پرداخت‌ها","Payments"))

        # users
        uw = QWidget(); uvl = QVBoxLayout(uw)
        self.adminUsersTable = QTableWidget(0, 6)
        self.adminUsersTable.setHorizontalHeaderLabels([self._L("ID","ID"), self._L("نام کاربری","Username"), self._L("ایمیل","Email"), self._L("نقش","Role"), self._L("پلن","Plan"), self._L("غیرفعال","Disabled")])
        self.adminUsersTable.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.adminUsersTable.setSelectionBehavior(QTableWidget.SelectRows)
        self.adminUsersTable.setEditTriggers(QTableWidget.NoEditTriggers)
        uvl.addWidget(self.adminUsersTable, 1)
        urow = QHBoxLayout()
        self.userPlanBox = QComboBox(); self.userPlanBox.addItems(["free","plus","pro"])
        setPlan = QPushButton(self._L("تنظیم پلن", "Set plan")); setPlan.clicked.connect(self.admin_set_user_plan)
        toggleDis = QPushButton(self._L("فعال/غیرفعال", "Toggle disabled")); toggleDis.clicked.connect(self.admin_toggle_user_disabled)
        ru = QPushButton(self._L("بازخوانی", "Refresh")); ru.clicked.connect(self.load_admin_users)
        urow.addWidget(QLabel(self._L("پلن:","Plan:"))); urow.addWidget(self.userPlanBox); urow.addWidget(setPlan); urow.addWidget(toggleDis); urow.addWidget(ru); urow.addStretch(1)
        uvl.addLayout(urow)
        self.adminTab.addTab(uw, self._L("کاربران","Users"))

        # plans
        plw = QWidget(); plv = QVBoxLayout(plw)
        self.adminPlansTable = QTableWidget(0, 7)
        self.adminPlansTable.setHorizontalHeaderLabels([self._L("ID","ID"), self._L("نام FA","Name FA"), self._L("نام EN","Name EN"), self._L("قیمت","Price"), self._L("سهمیه","Quota"), self._L("روز","Days"), self._L("فعال","Active")])
        self.adminPlansTable.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.adminPlansTable.setSelectionBehavior(QTableWidget.SelectRows)
        self.adminPlansTable.setEditTriggers(QTableWidget.NoEditTriggers)
        self.adminPlansTable.itemSelectionChanged.connect(self._admin_plan_selected)
        plv.addWidget(self.adminPlansTable, 1)
        pf = QFormLayout()
        self.planId = QLineEdit(); self.planId.setReadOnly(True); pf.addRow("ID", self.planId)
        self.planNameFa = QLineEdit(); pf.addRow(self._L("نام فارسی","Name FA"), self.planNameFa)
        self.planNameEn = QLineEdit(); pf.addRow(self._L("نام انگلیسی","Name EN"), self.planNameEn)
        self.planPrice = QLineEdit(); pf.addRow(self._L("قیمت (تومان)","Price (IRT)"), self.planPrice)
        self.planQuota = QLineEdit(); pf.addRow(self._L("سهمیه","Quota"), self.planQuota)
        self.planDays = QLineEdit(); pf.addRow(self._L("مدت (روز)","Duration days"), self.planDays)
        self.planPeriod = QComboBox(); self.planPeriod.addItems(["week","month"]); pf.addRow(self._L("دوره","Period"), self.planPeriod)
        self.planActive = QCheckBox(self._L("فعال","Active")); pf.addRow(self.planActive)
        self.planFeaturesFa = QTextEdit(); self.planFeaturesFa.setMaximumHeight(70); pf.addRow(self._L("ویژگی‌ها FA","Features FA"), self.planFeaturesFa)
        self.planFeaturesEn = QTextEdit(); self.planFeaturesEn.setMaximumHeight(70); pf.addRow(self._L("ویژگی‌ها EN","Features EN"), self.planFeaturesEn)
        plv.addLayout(pf)
        prow = QHBoxLayout()
        rpl = QPushButton(self._L("بازخوانی پلن‌ها","Refresh plans")); rpl.clicked.connect(self.load_admin_plans)
        spl = QPushButton(self._L("ذخیره پلن","Save plan")); spl.setObjectName("primary"); spl.clicked.connect(self.save_admin_plan)
        prow.addWidget(rpl); prow.addWidget(spl); prow.addStretch(1)
        plv.addLayout(prow)
        self.adminTab.addTab(plw, self._L("پلن‌ها","Plans"))

        # settings
        sw = QWidget(); svl = QVBoxLayout(sw)
        form = QFormLayout()
        self.setSupport = QLineEdit(); form.addRow(self._L("پشتیبانی","Support contact"), self.setSupport)
        self.setCardNumber = QLineEdit(); form.addRow(self._L("شماره کارت","Card number"), self.setCardNumber)
        self.setCardHolder = QLineEdit(); form.addRow(self._L("نام دارنده کارت","Card holder"), self.setCardHolder)
        self.setCardBank = QLineEdit(); form.addRow(self._L("بانک","Bank"), self.setCardBank)
        self.setPayDesc = QTextEdit(); self.setPayDesc.setMaximumHeight(80); form.addRow(self._L("توضیحات پرداخت (فارسی)","Payment note (FA)"), self.setPayDesc)
        self.setPayDescEn = QTextEdit(); self.setPayDescEn.setMaximumHeight(80); form.addRow(self._L("توضیحات پرداخت (EN)","Payment note (EN)"), self.setPayDescEn)
        self.setUpstreamBase = QLineEdit(); form.addRow(self._L("آدرس API بالادست","Upstream base URL"), self.setUpstreamBase)
        self.setUpstreamModel = QLineEdit(); form.addRow(self._L("مدل پیش‌فرض","Default model"), self.setUpstreamModel)
        self.setUpstreamKey = QLineEdit(); self.setUpstreamKey.setEchoMode(QLineEdit.Password); form.addRow(self._L("کلید API بالادست","Upstream API key"), self.setUpstreamKey)
        self.setModelFree = QLineEdit(); form.addRow(self._L("مدل Free","Free model"), self.setModelFree)
        self.setModelPlus = QLineEdit(); form.addRow(self._L("مدل Plus","Plus model"), self.setModelPlus)
        self.setModelPro = QLineEdit(); form.addRow(self._L("مدل Pro","Pro model"), self.setModelPro)
        self.setMaxTokensFree = QLineEdit(); form.addRow(self._L("max tokens Free","max tokens Free"), self.setMaxTokensFree)
        self.setMaxTokensPlus = QLineEdit(); form.addRow(self._L("max tokens Plus","max tokens Plus"), self.setMaxTokensPlus)
        self.setMaxTokensPro = QLineEdit(); form.addRow(self._L("max tokens Pro","max tokens Pro"), self.setMaxTokensPro)
        self.setHistoryFree = QLineEdit(); form.addRow(self._L("history Free","history Free"), self.setHistoryFree)
        self.setHistoryPlus = QLineEdit(); form.addRow(self._L("history Plus","history Plus"), self.setHistoryPlus)
        self.setHistoryPro = QLineEdit(); form.addRow(self._L("history Pro","history Pro"), self.setHistoryPro)
        self.setRegOpen = QCheckBox(self._L("ثبت‌نام باز باشد","Registration open")); form.addRow(self.setRegOpen)
        self.setMaint = QCheckBox(self._L("حالت نگهداری","Maintenance mode")); form.addRow(self.setMaint)
        svl.addLayout(form)
        srow2 = QHBoxLayout()
        loadS = QPushButton(self._L("بارگذاری تنظیمات","Load settings")); loadS.clicked.connect(self.load_admin_settings)
        saveS = QPushButton(self._L("ذخیره تنظیمات","Save settings")); saveS.setObjectName("primary"); saveS.clicked.connect(self.save_admin_settings)
        srow2.addWidget(loadS); srow2.addWidget(saveS); srow2.addStretch(1)
        svl.addLayout(srow2)
        svl.addStretch(1)
        self.adminTab.addTab(sw, self._L("تنظیمات","Settings"))

        # audit
        aw = QWidget(); avl = QVBoxLayout(aw)
        self.auditTable = QTableWidget(0, 5)
        self.auditTable.setHorizontalHeaderLabels([self._L("زمان","Time"), self._L("کاربر","Actor"), self._L("عمل","Action"), self._L("هدف","Target"), self._L("جزئیات","Meta")])
        self.auditTable.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.auditTable.setEditTriggers(QTableWidget.NoEditTriggers)
        avl.addWidget(self.auditTable,1)
        ar = QPushButton(self._L("بازخوانی","Refresh")); ar.clicked.connect(self.load_admin_audit)
        avl.addWidget(ar)
        self.adminTab.addTab(aw, self._L("گزارش","Audit"))

        self.tabs.addTab(self.adminTab, self._L("ادمین", "Admin"))
        self.adminTabIndex = self.tabs.count() - 1

    def refresh_all(self):
        self._set_status(self._L("در حال بارگذاری...", "Loading..."))
        self._run(lambda: self._api("GET", "/api/me"), self._on_me_loaded, self._on_me_error)
        self._run(lambda: self._api("GET", "/api/plans"), self._on_plans_loaded, lambda m: None)
        self._run(lambda: self._api("GET", "/api/payments"), self._on_payments_loaded, lambda m: None)
        self._run(lambda: self._api("GET", "/api/payment-info"), self._on_payment_info_loaded, lambda m: None)

    def _on_me_error(self, msg):
        self.me = None
        self._set_status(msg, True)
        self.dashInfo.setText(self._L("برای استفاده از پنل وارد شوید.", "Sign in to use the panel."))
        self.dashUser.setText("-"); self.dashPlan.setText("-"); self.dashUsed.setText("-"); self.dashRenew.setText("-")
        self.tabs.setTabVisible(self.adminTabIndex, False)

    def _on_me_loaded(self, data):
        self.me = data
        self._set_status(self._L("به‌روز شد.", "Updated."))
        user = (data.get("user") or {})
        quota = (data.get("quota") or {})
        name = user.get("username") or "-"
        plan = quota.get("plan_name") or quota.get("plan_id") or "-"
        remaining = quota.get("remaining")
        limit = quota.get("limit")
        self.dashInfo.setText(self._L(f"خوش آمدید {name}", f"Welcome {name}"))
        self.dashUser.setText(str(name))
        self.dashPlan.setText(str(plan))
        self.dashUsed.setText(f"{remaining} / {limit}" if remaining is not None else "-")
        self.dashRenew.setText(str(quota.get("period_end") or "-"))
        is_admin = (user.get("role") == "admin")
        self.tabs.setTabVisible(self.adminTabIndex, is_admin)
        # store token info in local config account cache
        disk = load_config()
        if disk.get("token"):
            disk.setdefault("account", {})
            disk["account"]["username"] = name
            disk["account"]["plan"] = str(quota.get("plan_id") or "free")
            disk["account"]["quota_remaining"] = remaining
            disk["account"]["quota_limit"] = limit
            save_config(disk)
        if is_admin:
            self.load_admin_overview()
            self.load_admin_payments()
            self.load_admin_users()
            self.load_admin_plans()
            self.load_admin_settings()
            self.load_admin_audit()

    def _on_plans_loaded(self, data):
        self.plans = data.get("plans") or []
        self.plansTable.setRowCount(len(self.plans))
        for i, p in enumerate(self.plans):
            vals = [p.get("name") or p.get("id"), str(p.get("price_toman", p.get("price", "-"))), p.get("period") or "-", str(p.get("quota_limit", "-")), p.get("id") or ""]
            for c, v in enumerate(vals):
                self.plansTable.setItem(i, c, QTableWidgetItem(str(v)))
        # also update admin plan chooser if present
        if hasattr(self, 'userPlanBox'):
            cur = self.userPlanBox.currentText()
            self.userPlanBox.clear()
            ids = [p.get('id') for p in self.plans if p.get('id')] or ['free','plus','pro']
            self.userPlanBox.addItems(ids)
            j = self.userPlanBox.findText(cur)
            if j >= 0: self.userPlanBox.setCurrentIndex(j)

    def _on_payments_loaded(self, data):
        self.payments = data.get("payments") or []
        self.payTable.setRowCount(len(self.payments))
        for i, p in enumerate(self.payments):
            vals = [p.get("id"), p.get("plan_name") or p.get("plan_id"), p.get("amount_toman") or p.get("amount"), p.get("status"), p.get("created_at"), (p.get("admin_note") or p.get("note") or "")]
            for c, v in enumerate(vals):
                self.payTable.setItem(i, c, QTableWidgetItem(str(v if v is not None else "")))
        info = data.get("payment_info") or {}
        if info:
            self._render_payment_info(info)

    def _on_payment_info_loaded(self, data):
        info = data if isinstance(data, dict) else {}
        self._render_payment_info(info)

    def _render_payment_info(self, info):
        parts = []
        if info.get("card_number"): parts.append(self._L(f"شماره کارت: {info.get('card_number')}", f"Card: {info.get('card_number')}"))
        if info.get("card_holder"): parts.append(self._L(f"دارنده: {info.get('card_holder')}", f"Holder: {info.get('card_holder')}"))
        if info.get("bank_name"): parts.append(self._L(f"بانک: {info.get('bank_name')}", f"Bank: {info.get('bank_name')}"))
        note = info.get("payment_note_fa") if ui_rtl() else info.get("payment_note_en")
        if note: parts.append(str(note))
        if info.get("support_contact"): parts.append(self._L(f"پشتیبانی: {info.get('support_contact')}", f"Support: {info.get('support_contact')}"))
        self.payInfoBox.setText("\n".join(parts))

    def _selected_payment_id(self):
        row = self.payTable.currentRow()
        if row < 0 or row >= len(self.payments):
            return None
        return self.payments[row].get("id")

    def buy_selected_plan(self):
        row = self.plansTable.currentRow()
        if row < 0 or row >= len(self.plans):
            self._set_status(self._L("یک پلن انتخاب کنید.", "Select a plan."), True)
            return
        plan = self.plans[row]
        plan_id = plan.get("id")
        def work():
            return self._api("POST", "/api/payments", {"plan_id": plan_id})
        def ok(data):
            self._set_status(self._L("سفارش ایجاد شد. رسید را آپلود کنید.", "Order created. Upload receipt."))
            self._run(lambda: self._api("GET", "/api/payments"), self._on_payments_loaded, lambda m: None)
            # show payment info
            p = data.get("payment") or {}
            if p.get("id"):
                self.payHint.setText(self._L(f"سفارش #{p.get('id')} ساخته شد. مبلغ: {p.get('amount_toman', p.get('amount'))} تومان. رسید را انتخاب و آپلود کنید.", f"Order #{p.get('id')} created. Amount: {p.get('amount_toman', p.get('amount'))}. Upload receipt."))
        self._run(work, ok, lambda m: self._set_status(m, True))

    def pick_receipt(self):
        path, _ = QFileDialog.getOpenFileName(self, self._L("انتخاب رسید", "Choose receipt"), str(Path.home()), "Images (*.png *.jpg *.jpeg *.webp)")
        if path:
            self.receiptPath.setText(path)

    def upload_receipt(self):
        pid = self._selected_payment_id()
        if not pid:
            self._set_status(self._L("یک سفارش انتخاب کنید.", "Select an order."), True)
            return
        path = self.receiptPath.text().strip()
        if not path or not Path(path).is_file():
            self._set_status(self._L("فایل رسید را انتخاب کنید.", "Choose a receipt file."), True)
            return
        p = Path(path)
        data = p.read_bytes()
        ctype = "image/jpeg"
        if p.suffix.lower() == ".png": ctype = "image/png"
        elif p.suffix.lower() == ".webp": ctype = "image/webp"
        fields = {
            "tracking_code": self.txRef.text().strip(),
            "transfer_date": self.txDate.text().strip(),
            "user_note": self.txNote.text().strip(),
        }
        def work():
            return service_api_multipart(self._cfg(), f"/api/payments/{pid}/receipt", fields, "receipt", p.name, data, ctype)
        def ok(_res):
            self._set_status(self._L("رسید آپلود شد و در انتظار بررسی است.", "Receipt uploaded, pending review."))
            self.receiptPath.clear(); self.txRef.clear(); self.txDate.clear(); self.txNote.clear()
            self._run(lambda: self._api("GET", "/api/payments"), self._on_payments_loaded, lambda m: None)
        self._run(work, ok, lambda m: self._set_status(m, True))

    def cancel_payment(self):
        pid = self._selected_payment_id()
        if not pid:
            self._set_status(self._L("یک سفارش انتخاب کنید.", "Select an order."), True)
            return
        self._run(lambda: self._api("POST", f"/api/payments/{pid}/cancel", {}), lambda _d: (self._set_status(self._L("لغو شد.","Cancelled.")), self.refresh_all()), lambda m: self._set_status(m, True))

    # ---------- account actions ----------
    def panel_login(self):
        server = self.accServer.text().strip().rstrip("/")
        ident = self.accUser.text().strip()
        pw = self.accPass.text()
        if not server or not ident or not pw:
            self._set_status(self._L("آدرس سرور، نام کاربری و رمز را وارد کنید.", "Enter server, username and password."), True)
            return
        def work():
            return service_login(server, ident, pw, remember=True)
        def ok(data):
            disk = load_config()
            disk["mode"] = "service"
            disk["serverUrl"] = server
            disk["token"] = str(data.get("token") or "")
            user = data.get("user") or {}
            quota = data.get("quota") or {}
            disk["account"] = {"username": user.get("username",""), "plan": quota.get("plan_id", user.get("plan","free")), "quota_remaining": quota.get("quota_remaining"), "quota_limit": quota.get("quota_limit")}
            save_config(disk)
            self.cfg = disk
            self.accPass.clear()
            self._set_status(self._L("وارد شدید.", "Logged in."))
            self.refresh_all()
        self._run(work, ok, lambda m: self._set_status(m, True))

    def panel_register(self):
        server = self.accServer.text().strip().rstrip("/")
        ident = self.accUser.text().strip()
        pw = self.accPass.text()
        email = self.accEmail.text().strip()
        if not server or not ident or not pw:
            self._set_status(self._L("آدرس سرور، نام کاربری و رمز را وارد کنید.", "Enter server, username and password."), True)
            return
        def work():
            payload = {"username": ident, "password": pw, "email": email, "client": "native"}
            status, data, raw = _api_json(server, "POST", "/api/auth/register", payload=payload)
            if status >= 400:
                msg = str(data.get("error") or _error_detail(raw) or f"HTTP {status}")
                raise RuntimeError(msg)
            return data
        def ok(data):
            disk = load_config()
            disk["mode"] = "service"
            disk["serverUrl"] = server
            disk["token"] = str(data.get("token") or "")
            user = data.get("user") or {}
            quota = data.get("quota") or {}
            disk["account"] = {"username": user.get("username",""), "plan": quota.get("plan_id", user.get("plan","free")), "quota_remaining": quota.get("quota_remaining"), "quota_limit": quota.get("quota_limit")}
            save_config(disk)
            self.cfg = disk
            self.accPass.clear()
            self._set_status(self._L("ثبت‌نام انجام شد.", "Registered."))
            self.refresh_all()
        self._run(work, ok, lambda m: self._set_status(m, True))

    def panel_logout(self):
        cfg = self._cfg()
        self._run(lambda: service_logout(cfg), lambda _r: None, lambda _m: None)
        disk = load_config()
        disk["token"] = ""
        disk["account"] = {"username":"", "plan":"free", "quota_remaining":None, "quota_limit":None}
        save_config(disk)
        self.cfg = disk
        self.me = None
        self._set_status(self._L("خارج شدید.", "Logged out."))
        self.refresh_all()

    def change_password(self):
        cur = self.curPass.text(); new = self.newPass.text()
        if not cur or not new:
            self._set_status(self._L("رمز فعلی و جدید را وارد کنید.", "Enter current and new password."), True); return
        def ok(_):
            self.curPass.clear(); self.newPass.clear(); self._set_status(self._L("رمز تغییر کرد.", "Password changed."))
        self._run(lambda: self._api("POST", "/api/auth/change-password", {"current_password": cur, "new_password": new}), ok, lambda m: self._set_status(m, True))

    def load_sessions(self):
        def ok(data):
            sessions = data.get("sessions") or []
            self.sessionsList.setRowCount(len(sessions))
            for i, s in enumerate(sessions):
                vals = [s.get("id"), s.get("kind"), s.get("ip"), s.get("last_seen_at")]
                for c,v in enumerate(vals): self.sessionsList.setItem(i,c,QTableWidgetItem(str(v or "")))
        self._run(lambda: self._api("GET", "/api/auth/sessions"), ok, lambda m: self._set_status(m, True))

    def logout_others(self):
        self._run(lambda: self._api("POST", "/api/auth/logout-others", {}), lambda _d: (self._set_status(self._L("سایر نشست‌ها خارج شدند.", "Other sessions logged out.")), self.load_sessions()), lambda m: self._set_status(m, True))

    # ---------- admin actions ----------
    def _selected_admin_payment_id(self):
        row = self.adminPayTable.currentRow()
        if row < 0 or row >= len(self.admin_payments): return None
        return self.admin_payments[row].get("id")

    def load_admin_overview(self):
        def ok(data):
            ov = data.get("overview") or data
            lines = []
            for k in ["users_total","payments_pending","payments_approved","revenue_total_toman","active_subscriptions"]:
                if k in ov: lines.append(f"{k}: {ov.get(k)}")
            if not lines:
                lines = [f"{k}: {v}" for k,v in ov.items() if not isinstance(v, (dict,list))]
            self.adminOverview.setText("\n".join(lines) or "-")
        self._run(lambda: self._api("GET", "/api/admin/overview"), ok, lambda m: None)

    def load_admin_payments(self):
        def ok(data):
            self.admin_payments = data.get("payments") or []
            self.adminPayTable.setRowCount(len(self.admin_payments))
            for i,p in enumerate(self.admin_payments):
                vals = [p.get("id"), (p.get("user") or {}).get("username") or p.get("username"), p.get("plan_name") or p.get("plan_id"), p.get("amount_toman") or p.get("amount"), p.get("status"), "yes" if p.get("has_receipt") or p.get("receipt_path") else "no", p.get("admin_note") or ""]
                for c,v in enumerate(vals): self.adminPayTable.setItem(i,c,QTableWidgetItem(str(v if v is not None else "")))
        self._run(lambda: self._api("GET", "/api/admin/payments"), ok, lambda m: self._set_status(m, True))

    def admin_approve(self):
        pid = self._selected_admin_payment_id()
        if not pid: self._set_status(self._L("یک پرداخت انتخاب کنید.", "Select a payment."), True); return
        note = self.adminNote.text().strip()
        self._run(lambda: self._api("POST", f"/api/admin/payments/{pid}/approve", {"note": note}), lambda _d: (self._set_status(self._L("تأیید شد.","Approved.")), self.load_admin_payments(), self.load_admin_overview()), lambda m: self._set_status(m, True))

    def admin_reject(self):
        pid = self._selected_admin_payment_id()
        if not pid: self._set_status(self._L("یک پرداخت انتخاب کنید.", "Select a payment."), True); return
        note = self.adminNote.text().strip()
        self._run(lambda: self._api("POST", f"/api/admin/payments/{pid}/reject", {"note": note}), lambda _d: (self._set_status(self._L("رد شد.","Rejected.")), self.load_admin_payments()), lambda m: self._set_status(m, True))

    def load_admin_users(self):
        def ok(data):
            self.admin_users = data.get("users") or []
            self.adminUsersTable.setRowCount(len(self.admin_users))
            for i,u in enumerate(self.admin_users):
                vals = [u.get("id"), u.get("username"), u.get("email") or "", u.get("role"), u.get("plan"), "yes" if u.get("disabled") else "no"]
                for c,v in enumerate(vals): self.adminUsersTable.setItem(i,c,QTableWidgetItem(str(v if v is not None else "")))
        self._run(lambda: self._api("GET", "/api/admin/users"), ok, lambda m: self._set_status(m, True))

    def _selected_admin_user_id(self):
        row = self.adminUsersTable.currentRow()
        if row < 0 or row >= len(self.admin_users): return None
        return self.admin_users[row].get("id")

    def admin_set_user_plan(self):
        uid = self._selected_admin_user_id()
        if not uid: self._set_status(self._L("یک کاربر انتخاب کنید.","Select a user."), True); return
        plan = self.userPlanBox.currentText().strip()
        self._run(lambda: self._api("PATCH", f"/api/admin/users/{uid}", {"plan": plan}), lambda _d: (self._set_status(self._L("پلن کاربر به‌روز شد.","User plan updated.")), self.load_admin_users()), lambda m: self._set_status(m, True))

    def admin_toggle_user_disabled(self):
        uid = self._selected_admin_user_id()
        if not uid: self._set_status(self._L("یک کاربر انتخاب کنید.","Select a user."), True); return
        row = self.adminUsersTable.currentRow()
        cur = bool(self.admin_users[row].get("disabled"))
        self._run(lambda: self._api("PATCH", f"/api/admin/users/{uid}", {"disabled": (not cur)}), lambda _d: (self._set_status(self._L("وضعیت کاربر تغییر کرد.","User updated.")), self.load_admin_users()), lambda m: self._set_status(m, True))

    def load_admin_settings(self):
        def ok(data):
            s = data.get("settings") or data
            def b(v, default=False):
                if isinstance(v, bool): return v
                if v is None: return default
                return str(v).strip() not in ("0","false","False","no","")
            self.setSupport.setText(str(s.get("support_contact") or ""))
            self.setCardNumber.setText(str(s.get("card_number") or ""))
            self.setCardHolder.setText(str(s.get("card_holder") or ""))
            self.setCardBank.setText(str(s.get("bank_name") or ""))
            self.setPayDesc.setPlainText(str(s.get("payment_note_fa") or ""))
            self.setPayDescEn.setPlainText(str(s.get("payment_note_en") or ""))
            self.setUpstreamBase.setText(str(s.get("upstream_base_url") or ""))
            self.setUpstreamModel.setText(str(s.get("upstream_model") or ""))
            self.setModelFree.setText(str(s.get("upstream_model_free") or ""))
            self.setModelPlus.setText(str(s.get("upstream_model_plus") or ""))
            self.setModelPro.setText(str(s.get("upstream_model_pro") or ""))
            self.setMaxTokensFree.setText(str(s.get("max_tokens_free") or ""))
            self.setMaxTokensPlus.setText(str(s.get("max_tokens_plus") or ""))
            self.setMaxTokensPro.setText(str(s.get("max_tokens_pro") or ""))
            self.setHistoryFree.setText(str(s.get("history_free") or ""))
            self.setHistoryPlus.setText(str(s.get("history_plus") or ""))
            self.setHistoryPro.setText(str(s.get("history_pro") or ""))
            self.setRegOpen.setChecked(b(s.get("registration_open"), True))
            self.setMaint.setChecked(b(s.get("maintenance_mode"), False))
            # never prefill secret key
        self._run(lambda: self._api("GET", "/api/admin/settings"), ok, lambda m: None)

    def save_admin_settings(self):
        payload = {
            "support_contact": self.setSupport.text().strip(),
            "card_number": self.setCardNumber.text().strip(),
            "card_holder": self.setCardHolder.text().strip(),
            "bank_name": self.setCardBank.text().strip(),
            "payment_note_fa": self.setPayDesc.toPlainText().strip(),
            "payment_note_en": self.setPayDescEn.toPlainText().strip(),
            "upstream_base_url": self.setUpstreamBase.text().strip(),
            "upstream_model": self.setUpstreamModel.text().strip(),
            "upstream_model_free": self.setModelFree.text().strip(),
            "upstream_model_plus": self.setModelPlus.text().strip(),
            "upstream_model_pro": self.setModelPro.text().strip(),
            "max_tokens_free": self.setMaxTokensFree.text().strip(),
            "max_tokens_plus": self.setMaxTokensPlus.text().strip(),
            "max_tokens_pro": self.setMaxTokensPro.text().strip(),
            "history_free": self.setHistoryFree.text().strip(),
            "history_plus": self.setHistoryPlus.text().strip(),
            "history_pro": self.setHistoryPro.text().strip(),
            "registration_open": bool(self.setRegOpen.isChecked()),
            "maintenance_mode": bool(self.setMaint.isChecked()),
        }
        key = self.setUpstreamKey.text().strip()
        if key:
            payload["upstream_api_key"] = key
        self._run(lambda: self._api("PUT", "/api/admin/settings", payload), lambda _d: self._set_status(self._L("تنظیمات ذخیره شد.","Settings saved.")), lambda m: self._set_status(m, True))

    def load_admin_audit(self):
        def ok(data):
            items = data.get("entries") or data.get("audit") or []
            self.auditTable.setRowCount(len(items))
            for i,a in enumerate(items):
                vals = [a.get("created_at"), (a.get("actor_username") or a.get("actor") or a.get("user_id")), a.get("action"), a.get("target"), str(a.get("meta") or "")]
                for c,v in enumerate(vals): self.auditTable.setItem(i,c,QTableWidgetItem(str(v if v is not None else "")))
        self._run(lambda: self._api("GET", "/api/admin/audit"), ok, lambda m: None)

    def load_admin_plans(self):
        def ok(data):
            self.admin_plans = data.get("plans") or []
            self.adminPlansTable.setRowCount(len(self.admin_plans))
            for i,p in enumerate(self.admin_plans):
                vals = [p.get("id"), p.get("name_fa"), p.get("name_en"), p.get("price"), p.get("quota"), p.get("duration_days"), "yes" if p.get("active") else "no"]
                for c,v in enumerate(vals): self.adminPlansTable.setItem(i,c,QTableWidgetItem(str(v if v is not None else "")))
        self._run(lambda: self._api("GET", "/api/admin/plans"), ok, lambda m: self._set_status(m, True))

    def _admin_plan_selected(self):
        row = self.adminPlansTable.currentRow()
        if row < 0 or row >= len(getattr(self, 'admin_plans', [])): return
        p = self.admin_plans[row]
        self.planId.setText(str(p.get("id") or ""))
        self.planNameFa.setText(str(p.get("name_fa") or ""))
        self.planNameEn.setText(str(p.get("name_en") or ""))
        self.planPrice.setText(str(p.get("price") or 0))
        self.planQuota.setText(str(p.get("quota") or 0))
        self.planDays.setText(str(p.get("duration_days") or 0))
        i = self.planPeriod.findText(str(p.get("period") or "month"))
        if i >= 0: self.planPeriod.setCurrentIndex(i)
        self.planActive.setChecked(bool(p.get("active")))
        self.planFeaturesFa.setPlainText(str(p.get("features_fa") or ""))
        self.planFeaturesEn.setPlainText(str(p.get("features_en") or ""))

    def save_admin_plan(self):
        pid = self.planId.text().strip()
        if not pid:
            self._set_status(self._L("یک پلن انتخاب کنید.","Select a plan."), True); return
        try:
            payload = {
                "name_fa": self.planNameFa.text().strip(),
                "name_en": self.planNameEn.text().strip(),
                "price": int(self.planPrice.text().strip() or "0"),
                "quota": int(self.planQuota.text().strip() or "0"),
                "duration_days": int(self.planDays.text().strip() or "0"),
                "period": self.planPeriod.currentText(),
                "active": bool(self.planActive.isChecked()),
                "features_fa": self.planFeaturesFa.toPlainText().strip(),
                "features_en": self.planFeaturesEn.toPlainText().strip(),
            }
        except Exception:
            self._set_status(self._L("مقادیر عددی نامعتبر است.","Invalid numeric values."), True); return
        self._run(lambda: self._api("PUT", f"/api/admin/plans/{pid}", payload), lambda _d: (self._set_status(self._L("پلن ذخیره شد.","Plan saved.")), self.load_admin_plans(), self.refresh_all()), lambda m: self._set_status(m, True))
class AnswerPanel(QWidget):
    """Frosted glass card: header, streamed answer, action tools, chips, input."""

    send = Signal(str)
    rescan = Signal()
    closeRequested = Signal()
    settingsRequested = Signal()
    retryRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, False)
        self.raw = ""
        self.busy = False
        self.error = None
        self.image = None
        self._render_timer = QTimer(self)
        self._render_timer.setSingleShot(True)
        self._render_timer.timeout.connect(self._render_stream)

        v = QVBoxLayout(self)
        v.setContentsMargins(20, 14, 20, 16)
        v.setSpacing(9)

        head = QHBoxLayout()
        head.setSpacing(8)
        self.eye = EyeWidget(46, 28)
        head.addWidget(self.eye)
        self.titleLabel = QLabel(t("app_name"))
        head.addWidget(self.titleLabel)
        self.modelLabel = QLabel("")
        self.modelLabel.setFont(mono_font(10))
        self.modelLabel.setStyleSheet("color:#5f8a73;")
        head.addWidget(self.modelLabel)
        head.addStretch(1)
        self.headButtons = []
        for key, sig in (("rescan", self.rescan), ("settings", self.settingsRequested), ("close", self.closeRequested)):
            b = QPushButton("×" if key == "close" else t(key))
            b._i18n_key = key
            b.setCursor(Qt.PointingHandCursor)
            pad = "padding: 0px 9px 3px 9px; font-size: 16px;" if key == "close" else "padding: 3px 11px; font-size: 12px;"
            b.setStyleSheet("""
                QPushButton { background: rgba(214,245,227,12); border: 1px solid rgba(214,245,227,24);
                              border-radius: 9px; color: #a9cdb9; %s }
                QPushButton:hover { color: #7df0b8; border-color: #32d583; }
            """ % pad)
            b.clicked.connect(lambda _=False, s=sig: s.emit())
            head.addWidget(b)
            self.headButtons.append(b)
        v.addLayout(head)

        self.answer = QTextBrowser()
        self.answer.setReadOnly(True)
        self.answer.setFrameShape(QTextEdit.NoFrame)
        self.answer.setOpenExternalLinks(True)
        self.answer.setMinimumHeight(130)
        self.answer.setLayoutDirection(Qt.LeftToRight)
        self.answer.setStyleSheet("""
            QTextBrowser { background: transparent; color: #d6f5e3; font-size: 14px; border: none; }
            QScrollBar:vertical { background: transparent; width: 6px; margin: 2px; }
            QScrollBar::handle:vertical { background: rgba(214,245,227,50); border-radius: 3px; min-height: 20px; }
            QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
        """)
        v.addWidget(self.answer, 1)

        self.waiting = PulseLabel()
        v.addWidget(self.waiting)

        tools = QHBoxLayout()
        tools.setSpacing(6)
        self.copyAnswerBtn = self._tool_button("copy_answer", self._copy_answer)
        self.copyImageBtn = self._tool_button("copy_image", self._copy_image)
        self.saveImageBtn = self._tool_button("save_image", self._save_image)
        tools.addWidget(self.copyAnswerBtn)
        tools.addWidget(self.copyImageBtn)
        tools.addWidget(self.saveImageBtn)
        tools.addStretch(1)
        self.retryBtn = self._tool_button("retry", self._retry)
        tools.addWidget(self.retryBtn)
        v.addLayout(tools)

        chips = QHBoxLayout()
        chips.setSpacing(6)
        self.chipSpecs = [
            ("chip_what", "prompt_what", False),
            ("chip_read", "prompt_read", False),
            ("chip_translate", "prompt_translate", True),
            ("chip_details", "prompt_details", False),
            ("chip_summarize", "prompt_summarize", False),
        ]
        self.chips = []
        for chip_key, prompt_key, needs_lang in self.chipSpecs:
            c = Chip(t(chip_key))
            c.clicked.connect(lambda _=False, pk=prompt_key, nl=needs_lang: self._chip(pk, nl))
            chips.addWidget(c)
            self.chips.append((c, chip_key))
        chips.addStretch(1)
        v.addLayout(chips)

        row = QHBoxLayout()
        row.setSpacing(8)
        self.input = QLineEdit()
        self.input.setFont(ui_font(14))
        self.input.setStyleSheet("""
            QLineEdit { background: rgba(0,0,0,90); border: 1px solid rgba(214,245,227,30);
                        border-radius: 12px; color: #d6f5e3; padding: 10px 16px; }
            QLineEdit:focus { border-color: rgba(50,213,131,170); }
        """)
        self.input.returnPressed.connect(self._submit)
        row.addWidget(self.input, 1)
        self.sendBtn = QPushButton(t("send"))
        self.sendBtn.setCursor(Qt.PointingHandCursor)
        self.sendBtn.setStyleSheet("""
            QPushButton { background: rgba(50,213,131,95); border: 1px solid rgba(50,213,131,150);
                          border-radius: 12px; color: #eafff3; padding: 10px 16px; font-size: 13px; font-weight: 600; }
            QPushButton:hover { background: rgba(50,213,131,150); }
            QPushButton:disabled { background: rgba(214,245,227,10); color: #5f8a73; border-color: rgba(214,245,227,20); }
        """)
        self.sendBtn.clicked.connect(lambda _=False: self._submit())
        row.addWidget(self.sendBtn)
        v.addLayout(row)

        self.retranslate()
        self.sync_actions()

    def _tool_button(self, key, slot):
        b = QPushButton(t(key))
        b._i18n_key = key
        b.setCursor(Qt.PointingHandCursor)
        b.setStyleSheet("""
            QPushButton { background: rgba(214,245,227,10); border: 1px solid rgba(214,245,227,22);
                          border-radius: 9px; color: #a9cdb9; padding: 4px 11px; font-size: 11px; }
            QPushButton:hover { color: #7df0b8; border-color: #32d583; }
            QPushButton:disabled { color: #456453; border-color: rgba(214,245,227,12); }
        """)
        b.clicked.connect(lambda _=False, s=slot: s())
        return b

    # ---- painting the glass ----
    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        path = QPainterPath()
        path.addRoundedRect(r, 20, 20)
        p.fillPath(path, C["panel"])
        grad = QLinearGradient(0, 0, 0, 120)
        grad.setColorAt(0, QColor(125, 240, 184, 18))
        grad.setColorAt(1, QColor(125, 240, 184, 0))
        p.save()
        p.setClipPath(path)
        p.fillRect(0, 0, self.width(), 120, QBrush(grad))
        p.restore()
        p.setPen(QPen(QColor(214, 245, 227, 34), 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)

    # ---- language / state ----
    def retranslate(self):
        rtl = ui_rtl()
        self.setFont(ui_font(13))
        self.setLayoutDirection(Qt.RightToLeft if rtl else Qt.LeftToRight)
        self.titleLabel.setText(t("app_name"))
        self.titleLabel.setFont(ui_font(15, QFont.Bold))
        self.titleLabel.setStyleSheet("color:#d6f5e3;")
        for b in self.headButtons:
            k = getattr(b, "_i18n_key", "")
            b.setText("×" if k == "close" else t(k))
        for b in (self.copyAnswerBtn, self.copyImageBtn, self.saveImageBtn, self.retryBtn):
            b.setText(t(getattr(b, "_i18n_key", "")))
        for c, k in getattr(self, "chips", []):
            c.setText(t(k))
        self.input.setPlaceholderText(t("input_placeholder"))
        self.input.setAlignment(Qt.AlignRight if rtl else Qt.AlignLeft)
        self.input.setFont(ui_font(14))
        self.waiting.text = t("waiting")
        self.waiting.update()
        self.sendBtn.setText(t("send"))
        self.answer.setFont(ui_font(14))
        if not self.busy:
            if self.error:
                self._render_error()
            elif self.raw:
                self.answer.setHtml(md_to_html(self.raw, answer_direction(self.raw)))

    def set_image(self, img: QImage):
        self.image = QImage(img) if img is not None else None
        self.sync_actions()

    def set_model(self, name):
        self.modelLabel.setText(name)

    def sync_actions(self):
        if not hasattr(self, "copyAnswerBtn"):
            return
        self.copyAnswerBtn.setEnabled(bool(self.raw))
        has_img = self.image is not None and not self.image.isNull()
        self.copyImageBtn.setEnabled(has_img)
        self.saveImageBtn.setEnabled(has_img)
        self.retryBtn.setVisible(bool(self.error) and not self.busy)

    # ---- actions ----
    def _flash(self, btn, key, feedback):
        try:
            token = getattr(btn, "_flash_token", 0) + 1
            btn._flash_token = token
            btn.setText(feedback)
        except RuntimeError:
            return

        def restore():
            try:
                if getattr(btn, "_flash_token", None) == token:
                    btn.setText(t(key))
            except RuntimeError:
                pass

        QTimer.singleShot(1300, restore)

    def _copy_answer(self):
        if not self.raw:
            return
        if copy_text_clipboard(self.raw):
            self._flash(self.copyAnswerBtn, "copy_answer", t("copied"))

    def _copy_image(self):
        if self.image is None or self.image.isNull():
            return
        if copy_image_clipboard(self.image):
            self._flash(self.copyImageBtn, "copy_image", t("copied_img"))

    def _save_image(self):
        if self.image is None or self.image.isNull():
            return
        pics = Path.home() / "Pictures"
        folder = pics if pics.is_dir() else Path.home()
        default = folder / f"chashm-{time.strftime('%Y%m%d-%H%M%S')}.png"
        path, selected = QFileDialog.getSaveFileName(
            self, t("save_image"), str(default), "PNG (*.png);;JPEG (*.jpg *.jpeg)"
        )
        if not path:
            return
        if not path.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".bmp")):
            path += ".jpg" if "JPEG" in (selected or "") else ".png"
        fmt = "JPEG" if path.lower().endswith((".jpg", ".jpeg")) else "PNG"
        ok = self.image.save(path, fmt)
        self._flash(self.saveImageBtn, "save_image", t("saved") if ok else t("err_save"))

    def _retry(self):
        if not self.busy and self.error:
            self.retryRequested.emit()

    def _chip(self, prompt_key, needs_lang):
        prompt = t(prompt_key, lang=target_lang_native()) if needs_lang else t(prompt_key)
        self.input.setText(prompt)
        self._submit()

    def _submit(self):
        text = self.input.text().strip()
        if not text or self.busy:
            return
        self.input.clear()
        self.send.emit(text)

    def start_waiting(self):
        self.busy = True
        self.sendBtn.setEnabled(False)
        self.eye.scanning = True
        self.waiting.text = t("waiting")
        self.waiting.setVisible(True)
        self.error = None
        self.raw = ""
        if self._render_timer.isActive():
            self._render_timer.stop()
        self.answer.setHtml("")
        self.sync_actions()

    def stop_waiting(self):
        self.busy = False
        self.sendBtn.setEnabled(True)
        self.eye.scanning = False
        self.waiting.hide()
        if self._render_timer.isActive():
            self._render_timer.stop()
        self.sync_actions()

    def _render_stream(self):
        if not self.busy or not self.raw:
            return
        direction = answer_direction(self.raw)
        self.answer.setHtml(md_to_html(self.raw, direction, cursor=True))
        QTimer.singleShot(0, self._scroll)

    def append_chunk(self, piece):
        if self.waiting.isVisible():
            self.waiting.hide()
        self.raw += piece
        self.sync_actions()
        if not self._render_timer.isActive():
            self._render_timer.start(45)

    def finish(self):
        if self._render_timer.isActive():
            self._render_timer.stop()
        if self.error:
            self._render_error()
        elif self.raw:
            self.answer.setHtml(md_to_html(self.raw, answer_direction(self.raw)))
        else:
            d = "rtl" if ui_rtl() else "ltr"
            a = "right" if d == "rtl" else "left"
            self.answer.setHtml(
                f'<div dir="{d}" style="direction:{d};text-align:{a};color:#8fb8a1">%s</div>'
                % html.escape(t("no_answer"))
            )
        QTimer.singleShot(0, self._scroll)
        self.input.setFocus()
        self.sync_actions()

    def _render_error(self):
        err_text = t("error_prefix") + str(self.error)
        err_dir = _strong_dir(err_text) or ("rtl" if ui_rtl() else "ltr")
        align = "right" if err_dir == "rtl" else "left"
        err = (
            f'<div dir="{err_dir}" style="direction:{err_dir};text-align:{align};'
            f'color:#ff9aa5;line-height:170%">{html.escape(err_text)}</div>'
        )
        if self.raw:
            raw_dir = answer_direction(self.raw)
            self.answer.setHtml(md_to_html(self.raw, raw_dir) + "<br>" + err)
        else:
            self.answer.setHtml(err)

    def show_error(self, msg):
        self.error = msg or t("err_empty")
        self.waiting.hide()
        self._render_error()
        self._scroll()
        self.input.setFocus()
        self.sync_actions()

    def _scroll(self):
        try:
            sb = self.answer.verticalScrollBar()
            sb.setValue(sb.maximum())
        except RuntimeError:
            pass


# --------------------------------------------------------------------------
# the fullscreen overlay
# --------------------------------------------------------------------------
class Overlay(QWidget):
    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        set_language(self.cfg.get("uiLang", "fa"), self.cfg.get("answerLang", "auto"))
        self.pix = None
        self.crop = None
        self.dpr = 1.0
        self.mode = "select"
        self.start = None
        self.end = None
        self.selecting = False
        self.hover = QPointF(0, 0)
        self.has_selection = False
        self.t = 0.0
        self.history = []
        self.worker = None
        self.result = None
        self.panel = None
        self.card = None
        self._bg_cache = None
        self._sel_rect = None
        self._req_id = 0
        self._last_blink_phase = 0.0
        self.magnifier_zoom = 2.3
        self._flash_text = None
        self._flash_until = 0.0
        self.last_question = ""
        self._quota_meta = None

        # Stable title: the Hyprland fullscreen rule matches it exactly.
        self.setWindowTitle("چشم")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setCursor(Qt.CrossCursor)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)

        self.grab_screen()
        self._place_window()
        self.hover = QPointF(self.mapFromGlobal(QCursor.pos()))
        if not self.rect().contains(self.hover.toPoint()):
            self.hover = QPointF(self.width() / 2, self.height() / 2)

        esc = QShortcut(QKeySequence(Qt.Key_Escape), self)
        esc.activated.connect(self.close)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(33)

    # ---- screen capture & geometry ----
    def grab_screen(self):
        monitors = []
        try:
            out = subprocess.run(["hyprctl", "monitors", "-j"], capture_output=True, text=True, timeout=5)
            monitors = json.loads(out.stdout) if out.stdout.strip() else []
            if not isinstance(monitors, list):
                monitors = []
        except Exception:
            monitors = []
        cx, cy = 0, 0
        try:
            cur = subprocess.run(["hyprctl", "cursorpos", "-j"], capture_output=True, text=True, timeout=5)
            pos = json.loads(cur.stdout)
            cx, cy = int(pos.get("x", 0)), int(pos.get("y", 0))
        except Exception:
            pass
        mon = None
        for m in monitors:
            if not isinstance(m, dict):
                continue
            if m.get("x", 0) <= cx < m.get("x", 0) + m.get("width", 0) and m.get("y", 0) <= cy < m.get("y", 0) + m.get("height", 0):
                mon = m
                break
        if mon is None and monitors:
            mon = next((m for m in monitors if isinstance(m, dict) and m.get("focused")), monitors[0])
        if mon is None:
            # Non-Hyprland session (Windows, X11, …): ask Qt for the primary screen.
            try:
                screen = QGuiApplication.primaryScreen()
                if screen is not None:
                    g = screen.geometry()
                    mon = {"name": "", "width": g.width(), "height": g.height(),
                           "scale": screen.devicePixelRatio() or 1.0}
            except Exception:
                pass
        self.monitor = mon if isinstance(mon, dict) else {"name": "", "width": 1440, "height": 900, "scale": 1.0}
        try:
            self.dpr = float(self.monitor.get("scale", 1.0) or 1.0)
        except Exception:
            self.dpr = 1.0
        self.pix = None
        name = str(self.monitor.get("name") or "")
        if name:
            try:
                raw = subprocess.run(["grim", "-t", "png", "-o", name, "-"], capture_output=True, timeout=15)
                pm = QPixmap()
                if raw.returncode == 0 and raw.stdout:
                    pm.loadFromData(raw.stdout, "PNG")
                if not pm.isNull():
                    pm.setDevicePixelRatio(self.dpr)
                    self.pix = pm
            except Exception:
                self.pix = None
        if self.pix is None and not name:
            # Windows / X11: grab the screen with Qt as a fallback.
            try:
                screen = QGuiApplication.primaryScreen()
                if screen is not None:
                    pm = screen.grabWindow(0)
                    if pm is not None and not pm.isNull():
                        pm.setDevicePixelRatio(self.dpr)
                        self.pix = pm
            except Exception:
                self.pix = None

    def _place_window(self):
        screens = QGuiApplication.screens()
        target = QGuiApplication.primaryScreen()
        for s in screens:
            g = s.geometry()
            if g.contains(QCursor.pos()):
                target = s
                break
        if target is None:
            return
        self.setScreen(target)
        self.setGeometry(target.geometry())
        if self.pix is None:
            # Capture failed (no grim, missing monitor, …): keep the overlay
            # usable with a correctly sized dark fallback image.
            g = target.geometry()
            pm = QPixmap(max(1, int(g.width() * self.dpr)), max(1, int(g.height() * self.dpr)))
            pm.fill(QColor("#050806"))
            pm.setDevicePixelRatio(self.dpr)
            self.pix = pm

    def _tick(self):
        self.t += 0.033
        if self.mode != "select":
            return
        # The idle select screen only animates the eye blink (and the
        # selection pulse while dragging/selected); avoid repainting the whole
        # screen at 30 fps when nothing moves.
        phase = self.t % 5.2
        wrapped = phase < self._last_blink_phase
        self._last_blink_phase = phase
        if self.selecting or self.has_selection or phase >= 4.7 or wrapped:
            self.update()

    # ---- painting (select mode) ----
    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        w, h = self.width(), self.height()

        if self.mode == "result":
            self._paint_result_backdrop(p, w, h)
            return

        if self.pix:
            p.drawPixmap(0, 0, self.pix)
        p.fillRect(0, 0, w, h, QColor(4, 7, 5, 150))

        # vignette
        vg = QRadialGradient(w / 2, h / 2, max(w, h) * 0.62)
        vg.setColorAt(0.55, QColor(0, 0, 0, 0))
        vg.setColorAt(1, QColor(0, 0, 0, 120))
        p.fillRect(0, 0, w, h, QBrush(vg))

        rect = self._selection_rect()
        if rect is not None:
            self._paint_selection(p, rect)
        elif not self.selecting:
            self._paint_magnifier(p)

        self._paint_topbar(p, w)
        self._paint_hint(p, w, h)

    def _selection_rect(self):
        if not self.selecting and not self.has_selection:
            return None
        a, b = self.start, self.end
        if a is None or b is None:
            return None
        r = QRectF(a, b).normalized()
        if r.width() < 2 or r.height() < 2:
            return None
        return r

    def _paint_selection(self, p, rect):
        # bright cutout
        path = QPainterPath()
        path.addRoundedRect(rect, 14, 14)
        p.save()
        p.setClipPath(path)
        if self.pix:
            p.drawPixmap(0, 0, self.pix)
        p.restore()

        # glow border
        pulse = 0.55 + 0.45 * abs(((self.t * 1.2) % 1.0) * 2 - 1)
        p.setBrush(Qt.NoBrush)
        for width, alpha in ((10, int(22 * pulse)), (5, int(46 * pulse))):
            p.setPen(QPen(QColor(125, 240, 184, alpha), width))
            p.drawRoundedRect(rect.adjusted(-1, -1, 1, 1), 15, 15)
        grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
        grad.setColorAt(0, QColor("#a8ffd4"))
        grad.setColorAt(1, QColor("#32d583"))
        p.setPen(QPen(QBrush(grad), 2))
        p.drawRoundedRect(rect, 14, 14)

        # corner brackets
        p.setPen(QPen(QColor("#c9ffe6"), 3))
        L = 16
        x1, y1, x2, y2 = rect.left(), rect.top(), rect.right(), rect.bottom()
        for (px, py, sx, sy) in ((x1, y1, 1, 1), (x2, y1, -1, 1), (x1, y2, 1, -1), (x2, y2, -1, -1)):
            p.drawLine(QPointF(px + 10 * sx, py), QPointF(px + (10 + L) * sx, py))
            p.drawLine(QPointF(px, py + 10 * sy), QPointF(px, py + (10 + L) * sy))

        # size badge inside top-left
        label = f"{int(rect.width())} × {int(rect.height())}"
        p.setFont(mono_font(11, True))
        fm = p.fontMetrics()
        tw = fm.horizontalAdvance(label)
        bx, by = rect.left() + 12, rect.top() + 12
        if rect.height() > 46:
            pill = QRectF(bx, by, tw + 20, 24)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(5, 8, 6, 200))
            p.drawRoundedRect(pill, 8, 8)
            p.setPen(QColor("#c9ffe6"))
            p.drawText(pill, Qt.AlignCenter, label)

    def _paint_magnifier(self, p):
        cp = self.hover
        R = 62
        zoom = self.magnifier_zoom
        # position lens away from cursor near screen edges
        dx, dy = 110, 110
        lx, ly = cp.x() + dx, cp.y() + dy
        if lx + R > self.width() - 12:
            lx = cp.x() - dx
        if ly + R > self.height() - 12:
            ly = cp.y() - dy
        lx = max(R + 12, min(self.width() - R - 12, lx))
        ly = max(R + 12, min(self.height() - R - 12, ly))

        p.save()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 90))
        p.drawEllipse(QPointF(lx, ly + 3), R + 2, R + 2)
        clip = QPainterPath()
        clip.addEllipse(QPointF(lx, ly), R, R)
        p.setClipPath(clip)
        # zoomed screen view around cursor
        p.translate(lx, ly)
        p.scale(zoom, zoom)
        p.translate(-cp.x(), -cp.y())
        if self.pix:
            p.drawPixmap(0, 0, self.pix)
        else:
            p.fillRect(QRectF(cp.x() - R, cp.y() - R, R * 2, R * 2), QColor("#0a140e"))
        p.restore()

        p.save()
        p.setBrush(Qt.NoBrush)
        # crosshair inside lens
        p.setPen(QPen(QColor(125, 240, 184, 120), 1))
        p.drawLine(QPointF(lx - 14, ly), QPointF(lx + 14, ly))
        p.drawLine(QPointF(lx, ly - 14), QPointF(lx, ly + 14))
        p.setPen(QPen(QColor(2, 6, 4, 160), 6))
        p.drawEllipse(QPointF(lx, ly), R, R)
        p.setPen(QPen(QColor("#7df0b8"), 2.2))
        p.drawEllipse(QPointF(lx, ly), R, R)
        # ticks
        p.setPen(QPen(QColor(125, 240, 184, 180), 1.4))
        for ang in range(0, 360, 45):
            a = math_rad(ang)
            p.drawLine(QPointF(lx + (R - 7) * a[0], ly + (R - 7) * a[1]),
                       QPointF(lx + (R - 2) * a[0], ly + (R - 2) * a[1]))
        p.restore()

        # zoom level badge at the bottom of the lens
        p.save()
        p.setFont(mono_font(9, True))
        zb = f"{zoom:.1f}×"
        fm = p.fontMetrics()
        bw = fm.horizontalAdvance(zb) + 14
        badge = QRectF(lx - bw / 2, ly + R - 22, bw, 18)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(5, 8, 6, 215))
        p.drawRoundedRect(badge, 9, 9)
        p.setPen(QColor("#c9ffe6"))
        p.drawText(badge, Qt.AlignCenter, zb)
        p.restore()

        # crosshair around cursor
        p.setPen(QPen(QColor(125, 240, 184, 90), 1))
        cx, cy = cp.x(), cp.y()
        p.drawLine(QPointF(cx - 20, cy), QPointF(cx - 6, cy))
        p.drawLine(QPointF(cx + 6, cy), QPointF(cx + 20, cy))
        p.drawLine(QPointF(cx, cy - 20), QPointF(cx, cy - 6))
        p.drawLine(QPointF(cx, cy + 6), QPointF(cx, cy + 20))

    def _paint_topbar(self, p, w):
        title = t("app_name")
        sub = t("topbar_sub")
        pill_h = 46
        top = 44  # keep the pill clear of the Omarchy bar, which stays above fullscreen windows
        ft = ui_font(14, QFont.Bold)
        fs = ui_font(12)
        tw = QFontMetrics(ft).horizontalAdvance(title)
        sw = QFontMetrics(fs).horizontalAdvance(sub)
        pill_w = min(max(300.0, 58.0 + tw + 12.0 + sw + 46.0), max(220.0, w - 32.0))
        x = (w - pill_w) / 2
        pill = QRectF(x, top, pill_w, pill_h)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(6, 12, 9, 215))
        p.drawRoundedRect(pill, 23, 23)
        p.setPen(QPen(QColor(214, 245, 227, 30), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(pill, 23, 23)

        rtl = ui_rtl()
        if not rtl:
            p.save()
            p.translate(x + 12, top + 9)
            draw_eye(p, 38, 28, self.t, self.selecting, (0, 0))
            p.restore()
            p.setPen(QColor("#d6f5e3"))
            p.setFont(ft)
            p.drawText(QRectF(x + 58, top, tw + 4, pill_h), Qt.AlignVCenter | Qt.AlignLeft, title)
            p.setPen(QColor("#8fb8a1"))
            p.setFont(fs)
            sub_w = max(10.0, pill_w - 58.0 - tw - 10.0 - 44.0)
            p.drawText(QRectF(x + 58 + tw + 10, top, sub_w, pill_h), Qt.AlignVCenter | Qt.AlignLeft, sub)
            p.setPen(QColor("#5f8a73"))
            p.setFont(mono_font(9))
            p.drawText(QRectF(x, top, pill_w - 18, pill_h), Qt.AlignVCenter | Qt.AlignRight, "ESC")
        else:
            p.save()
            p.translate(x + pill_w - 50, top + 9)
            draw_eye(p, 38, 28, self.t, self.selecting, (0, 0))
            p.restore()
            right_edge = x + pill_w - 58
            p.setPen(QColor("#d6f5e3"))
            p.setFont(ft)
            p.drawText(QRectF(right_edge - tw - 2, top, tw + 4, pill_h), Qt.AlignVCenter | Qt.AlignRight, title)
            p.setPen(QColor("#8fb8a1"))
            p.setFont(fs)
            sub_right = right_edge - tw - 10
            p.drawText(QRectF(sub_right - sw - 2, top, sw + 4, pill_h), Qt.AlignVCenter | Qt.AlignRight, sub)
            p.setPen(QColor("#5f8a73"))
            p.setFont(mono_font(9))
            p.drawText(QRectF(x + 14, top, 44, pill_h), Qt.AlignVCenter | Qt.AlignLeft, "ESC")

    def _paint_hint(self, p, w, h):
        if self._flash_text and time.monotonic() < self._flash_until:
            msg = self._flash_text
        elif self.selecting:
            msg = t("hint_selecting")
        elif self.has_selection:
            msg = t("hint_analyzing")
        else:
            msg = t("hint_idle") + "  •  " + t("hint_zoom")
        p.setFont(ui_font(12))
        fm = p.fontMetrics()
        tw = fm.horizontalAdvance(msg)
        box = QRectF((w - tw) / 2 - 16, h - 66, tw + 32, 34)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(6, 12, 9, 200))
        p.drawRoundedRect(box, 17, 17)
        p.setPen(QColor("#a9cdb9"))
        p.drawText(box, Qt.AlignCenter, msg)

    def _paint_result_backdrop(self, p, w, h):
        if self.pix:
            p.setOpacity(0.16)
            p.drawPixmap(0, 0, self.pix)
            p.setOpacity(1.0)
        p.fillRect(0, 0, w, h, QColor(4, 7, 5, 225))
        glow = QRadialGradient(w / 2, 0, max(w, h) * 0.6)
        glow.setColorAt(0, QColor(50, 213, 131, 36))
        glow.setColorAt(1, QColor(50, 213, 131, 0))
        p.fillRect(0, 0, w, h, QBrush(glow))

    # ---- mouse / keyboard ----
    def enterEvent(self, e):
        self.hover = QPointF(e.position())
        if self.mode == "select":
            self.update()
        super().enterEvent(e)

    def mousePressEvent(self, e):
        if self.mode != "select":
            return
        if e.button() == Qt.LeftButton:
            self.start = e.position()
            self.end = e.position()
            self.selecting = True
            self.has_selection = False
            self.setCursor(Qt.CrossCursor)
            self.update()
        elif e.button() == Qt.RightButton:
            self._reset_selection()
            self.update()

    def mouseMoveEvent(self, e):
        self.hover = e.position()
        if self.mode == "select":
            if self.selecting:
                self.end = e.position()
            self.update()

    def mouseReleaseEvent(self, e):
        if self.mode != "select" or not self.selecting or e.button() != Qt.LeftButton:
            return
        self.end = e.position()
        rect = self._selection_rect()
        if rect is None or rect.width() < 24 or rect.height() < 24:
            self._reset_selection()
            self.update()
            return
        self.selecting = False
        self.has_selection = True
        self._sel_rect = rect.normalized()
        self.update()
        QTimer.singleShot(70, self._confirm)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.close()
        elif e.key() in (Qt.Key_Return, Qt.Key_Enter) and self.mode == "select" and self.has_selection:
            self._confirm()
        elif e.key() == Qt.Key_R and self.mode == "select" and self.has_selection and not self.selecting:
            self._reset_selection()
            self.update()
        elif e.key() == Qt.Key_A and e.modifiers() & Qt.ControlModifier and self.mode == "select" and self.pix is not None:
            self._start_with_image(self.pix.toImage())
        elif e.key() == Qt.Key_V and e.modifiers() & Qt.ControlModifier and self.mode == "select":
            self._paste()
        elif self.mode == "select" and not (e.modifiers() & Qt.ControlModifier) and e.key() in (Qt.Key_Plus, Qt.Key_Equal):
            self.magnifier_zoom = min(5.0, self.magnifier_zoom + 0.25)
            self.update()
        elif self.mode == "select" and not (e.modifiers() & Qt.ControlModifier) and e.key() == Qt.Key_Minus:
            self.magnifier_zoom = max(1.5, self.magnifier_zoom - 0.25)
            self.update()
        else:
            super().keyPressEvent(e)

    def wheelEvent(self, e):
        if self.mode == "select":
            dy = e.angleDelta().y()
            if dy:
                self.magnifier_zoom = max(1.5, min(5.0, self.magnifier_zoom + (0.25 if dy > 0 else -0.25)))
                self.update()
                e.accept()
                return
        super().wheelEvent(e)

    def _flash(self, msg: str):
        self._flash_text = msg
        self._flash_until = time.monotonic() + 1.6
        self.update()
        QTimer.singleShot(1650, self._clear_flash)

    def _clear_flash(self):
        if self._flash_text and time.monotonic() >= self._flash_until:
            self._flash_text = None
            self.update()

    def _reset_selection(self):
        self.start = self.end = None
        self.selecting = False
        self.has_selection = False
        self._sel_rect = None

    def _paste(self):
        if self.mode != "select":
            return
        cb = QGuiApplication.clipboard()
        img = cb.image()
        if not img.isNull():
            self._start_with_image(img)
        else:
            self._flash(t("no_clipboard_image"))

    # ---- from selection to result ----
    def _confirm(self):
        if not self.isVisible() or self.mode != "select" or not self.has_selection:
            return
        rect = self._sel_rect
        if rect is None or self.pix is None:
            return
        d = self.dpr
        src = QRect(int(rect.left() * d), int(rect.top() * d), int(rect.width() * d), int(rect.height() * d))
        full = self.pix.toImage()
        if full.isNull():
            return
        src = src.intersected(full.rect())
        if src.width() < 1 or src.height() < 1:
            return
        self._start_with_image(full.copy(src))

    def _start_with_image(self, img: QImage):
        if img is None or img.isNull():
            return
        if img.devicePixelRatio() != 1.0:
            img = QImage(img)
            img.setDevicePixelRatio(1.0)
        self._reset_selection()
        self.crop = img
        self._enter_result(img)

    def _enter_result(self, img: QImage):
        self._cancel_worker()
        self.mode = "result"
        self.setCursor(Qt.ArrowCursor)
        self.setMouseTracking(False)

        if self.result is not None:
            self.result.hide()
            self.result.deleteLater()
            self.result = None

        self.result = QWidget(self)
        self.result.setGeometry(0, 0, self.width(), self.height())
        self.result.setAttribute(Qt.WA_TranslucentBackground, True)
        self.result.show()

        lay = QVBoxLayout(self.result)
        lay.setContentsMargins(28, 52, 28, 22)
        lay.setSpacing(12)

        card_row = QHBoxLayout()
        card_row.addStretch(1)
        pix = QPixmap.fromImage(img)
        self.card = ImageCard(pix)
        card_row.addWidget(self.card)
        card_row.addStretch(1)
        lay.addLayout(card_row)
        lay.addStretch(1)

        self.panel = AnswerPanel()
        self.panel.setFixedWidth(max(320, min(760, self.width() - 100)))
        self.panel.set_image(img)
        self.panel.set_model(self._model_label(self.cfg))
        self.panel.send.connect(self._ask)
        self.panel.rescan.connect(self._back_to_select)
        self.panel.closeRequested.connect(self.close)
        self.panel.settingsRequested.connect(self._open_settings)
        self.panel.retryRequested.connect(self._retry_last)
        panel_row = QHBoxLayout()
        panel_row.addStretch(1)
        panel_row.addWidget(self.panel)
        panel_row.addStretch(1)
        lay.addLayout(panel_row)
        self.result.raise_()
        self.result.setStyleSheet("background: transparent;")

        self.history = []
        self.last_question = ""
        self._ask(t("prompt_initial"))

    def closeEvent(self, e):
        self._cancel_worker()
        for w in (self.card, self.panel):
            try:
                if isinstance(w, ImageCard):
                    w.timer.stop()
                elif w is not None:
                    w._render_timer.stop()
            except RuntimeError:
                pass
        remove_pid_file()
        super().closeEvent(e)

    def _back_to_select(self):
        self._cancel_worker()
        for w in (self.card, self.panel):
            try:
                if isinstance(w, ImageCard):
                    w.timer.stop()
                elif w is not None:
                    w._render_timer.stop()
            except RuntimeError:
                pass
        if self.result is not None:
            self.result.hide()
            self.result.deleteLater()
            self.result = None
        self.panel = None
        self.card = None
        self.crop = None
        self.history = []
        self.last_question = ""
        self.mode = "select"
        self.setCursor(Qt.CrossCursor)
        self.setMouseTracking(True)
        self._reset_selection()
        self.update()
        self.setFocus()

    def _open_settings(self):
        dlg = SettingsDialog(self)
        dlg.exec()
        dlg.deleteLater()
        # Always re-read: reject() restores the previous language; accept()
        # stores the new one. Either way the UI must reflect the config.
        self.cfg = load_config()
        set_language(self.cfg.get("uiLang", "fa"), self.cfg.get("answerLang", "auto"))
        self._flash_text = None
        if self.panel is not None:
            self.panel.retranslate()
            self.panel.set_model(self._model_label(self.cfg))
        self.update()
        self.activateWindow()
        self.setFocus()

    def _retry_last(self):
        if self.panel is None or self.panel.busy or not self.last_question:
            return
        self._ask(self.last_question)

    def _cancel_worker(self):
        self._req_id += 1
        worker = self.worker
        self.worker = None
        if worker is not None:
            try:
                worker.cancel()
            except Exception:
                pass

    def _on_chunk(self, rid, worker, piece):
        if rid != self._req_id or worker is not self.worker or self.panel is None:
            return
        self.panel.append_chunk(piece)

    def _model_label(self, cfg: dict) -> str:
        if cfg.get("mode") == "service":
            meta = getattr(self, "_quota_meta", None) or {}
            acct = cfg.get("account") or {}
            plan = meta.get("plan_id") or acct.get("plan") or "free"
            parts = []
            name = acct.get("username") or ""
            if name:
                parts.append("@" + name)
            parts.append(service_plan_label(plan))
            rem = meta.get("quota_remaining")
            lim = meta.get("quota_limit")
            if rem is None:
                rem = acct.get("quota_remaining")
            if lim is None:
                lim = acct.get("quota_limit")
            if rem is not None and lim is not None:
                parts.append(f"{rem}/{lim}")
            model = meta.get("model") or ""
            if model:
                parts.append(model)
            return " · ".join(parts)
        return cfg.get("model", "")

    def _on_meta(self, rid, worker, meta):
        if rid != self._req_id or worker is not self.worker or self.panel is None:
            return
        if not isinstance(meta, dict):
            return
        self._quota_meta = meta
        try:
            acct = dict(self.cfg.get("account") or {})
            if meta.get("plan_id"):
                acct["plan"] = meta["plan_id"]
            if meta.get("quota_remaining") is not None:
                acct["quota_remaining"] = meta["quota_remaining"]
            if meta.get("quota_limit") is not None:
                acct["quota_limit"] = meta["quota_limit"]
            self.cfg["account"] = acct
        except Exception:
            pass
        self.panel.set_model(self._model_label(self.cfg))

    def _on_error(self, rid, worker, msg):
        if rid != self._req_id or worker is not self.worker or self.panel is None:
            return
        self.panel.show_error(msg)

    def _ask(self, text):
        if self.panel is None or self.panel.busy:
            return
        panel = self.panel
        cfg = load_config()
        if not config_ready(cfg):
            self._open_settings()
            cfg = load_config()
            if not config_ready(cfg):
                if panel is self.panel and not panel.input.text().strip():
                    panel.input.setText(text)
                return
        if not self.history and self.crop is None:
            return
        self.cfg = cfg
        self._quota_meta = None
        self.last_question = text
        if not self.history:
            user_item = {"role": "user", "text": text, "image": encode_image(self.crop)}
        else:
            user_item = {"role": "user", "text": text, "image": None}
        history_len = len(self.history)
        self.history.append(user_item)
        messages = build_messages(self.history)
        panel.set_model(self._model_label(cfg))
        panel.start_waiting()
        self._req_id += 1
        rid = self._req_id
        worker = Worker(cfg, messages)
        self.worker = worker
        worker.chunk.connect(lambda piece, r=rid, w=worker: self._on_chunk(r, w, piece))
        worker.error.connect(lambda msg, r=rid, w=worker: self._on_error(r, w, msg))
        worker.meta.connect(lambda meta, r=rid, w=worker: self._on_meta(r, w, meta))
        worker.finished.connect(lambda r=rid, hl=history_len, w=worker: self._worker_done(r, hl, w))
        worker.start()

    def _worker_done(self, rid, history_len, worker):
        if worker is self.worker:
            self.worker = None
        if rid != self._req_id or self.panel is None:
            return
        self._quota_meta = None
        panel = self.panel
        if not panel.raw and not panel.error:
            panel.error = t("err_empty")
        panel.stop_waiting()
        panel.finish()
        if panel.raw and not panel.error:
            self.history.append({"role": "assistant", "text": panel.raw, "image": None})
        elif history_len <= len(self.history):
            del self.history[history_len:]
        if self.card:
            self.card.stop_scan()


def math_rad(deg):
    import math
    r = math.radians(deg)
    return (math.cos(r), math.sin(r))


def main():
    if sys.platform.startswith("linux"):
        os.environ.setdefault("QT_QPA_PLATFORM", "wayland")
    app = QApplication(sys.argv)
    app.setApplicationName("lens-eye")
    app.setDesktopFileName("lens-eye")
    settings_only = "--settings" in sys.argv
    account_only = "--account" in sys.argv
    if not settings_only and not account_only:
        write_pid_file()
        atexit.register(remove_pid_file)

    def _quit(*_):
        QTimer.singleShot(0, app.quit)

    try:
        signal.signal(signal.SIGTERM, _quit)
        signal.signal(signal.SIGINT, _quit)
    except Exception:
        pass

    cfg = load_config()
    set_language(cfg.get("uiLang", "fa"), cfg.get("answerLang", "auto"))
    try:
        if account_only:
            dlg = AccountDialog(cfg=cfg)
            dlg.exec()
            return 0
        if settings_only or not config_ready(cfg):
            dlg = SettingsDialog()
            ok = dlg.exec()
            if settings_only or not ok:
                return 0
            # Let the dialog disappear completely before taking the screenshot.
            dlg.hide()
            dlg.deleteLater()
            app.processEvents()
            time.sleep(0.25)

        ov = Overlay()
        ov.showFullScreen()
        ov.raise_()
        ov.activateWindow()
        ov.setFocus()
        return app.exec()
    finally:
        remove_pid_file()


if __name__ == "__main__":
    sys.exit(main())
