import json
import os
import socket
import threading
import time
import urllib.request
import webbrowser
from urllib.parse import urlparse, parse_qs

from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.properties import StringProperty, BooleanProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView

# ثبات جهت صفحه روی حالت عمودی
try:
    Window.orientation = 'portrait'
except Exception:
    pass

CURRENT_APP_VERSION = "1.0.0"
VERSION_CHECK_URL = "https://raw.githubusercontent.com/amir3114/telegram-proxy-test/main/version.json"
CHANNEL_URL = "https://t.me/proxy_tester_app"
DONATE_WALLET = "0xCA51d83ACc5DB493f4d427226a93F4C3F82dDB0c"

# بارگذاری فونت محلی
FONT_NAME = "Roboto"
if os.path.exists("font.ttf"):
    LabelBase.register(name="AppFont", fn_regular="font.ttf")
    FONT_NAME = "AppFont"

# ----------------- موتور پیشرفته شکل‌دهی و مرتب‌سازی متون فارسی/عربی -----------------
ARABIC_FORMS = {
    'آ': ('\u0622', '\u0622', '\uFE82', '\uFE82'),
    'أ': ('\u0623', '\u0623', '\uFE84', '\uFE84'),
    'إ': ('\u0625', '\u0625', '\uFE88', '\uFE88'),
    'ا': ('\u0627', '\u0627', '\uFE8E', '\uFE8E'),
    'ب': ('\u0628', '\uFE8F', '\uFE92', '\uFE90'),
    'پ': ('\u067E', '\uFB56', '\uFB58', '\uFB57'),
    'ت': ('\u062A', '\uFE95', '\uFE98', '\uFE96'),
    'ث': ('\u062B', '\uFE99', '\uFE9C', '\uFE9A'),
    'ج': ('\u062C', '\uFE9D', '\uFEA0', '\uFE9E'),
    'چ': ('\u0686', '\uFB7A', '\uFB7C', '\uFB7B'),
    'ح': ('\u062D', '\uFEA1', '\uFEA4', '\uFEA2'),
    'خ': ('\u062E', '\uFEA5', '\uFEA8', '\uFEA6'),
    'د': ('\u062F', '\u062F', '\uFEAA', '\uFEAA'),
    'ذ': ('\u0630', '\u0630', '\uFEAC', '\uFEAC'),
    'ر': ('\u0631', '\u0631', '\uFEAE', '\uFEAE'),
    'ز': ('\u0632', '\u0632', '\uFEB0', '\uFEB0'),
    'ژ': ('\u0698', '\u0698', '\uFB8B', '\uFB8B'),
    'س': ('\u0633', '\uFEB1', '\uFEB4', '\uFEB2'),
    'ش': ('\u0634', '\uFEB5', '\uFEB8', '\uFEB6'),
    'ص': ('\u0635', '\uFEB9', '\uFEBC', '\uFEBA'),
    'ض': ('\u0636', '\uFEBD', '\uFEC0', '\uFEBE'),
    'ط': ('\u0637', '\uFEC1', '\uFEC4', '\uFEC2'),
    'ظ': ('\u0638', '\uFEC5', '\uFEC8', '\uFEC6'),
    'ع': ('\u0639', '\uFEC9', '\uFECC', '\uFECA'),
    'غ': ('\u063A', '\uFECD', '\uFED0', '\uFECE'),
    'ف': ('\u0641', '\uFED1', '\uFED4', '\uFED2'),
    'ق': ('\u0642', '\uFED5', '\uFED8', '\uFED6'),
    'ک': ('\u06A9', '\uFB8E', '\uFB90', '\uFB8F'),
    'گ': ('\u06AF', '\uFB92', '\uFB94', '\uFB93'),
    'ل': ('\u0644', '\uFED9', '\uFEDC', '\uFEDA'),
    'م': ('\u0645', '\uFEDD', '\uFEE0', '\uFEDE'),
    'ن': ('\u0646', '\uFEE1', '\uFEE4', '\uFEE2'),
    'و': ('\u0648', '\u0648', '\uFEEE', '\uFEEE'),
    'ه': ('\u0647', '\uFEEB', '\uFEEE', '\uFEEC'),
    'ی': ('\u06CC', '\uFBFC', '\uFBFE', '\uFBFD'),
    'ي': ('\u064A', '\uFEF1', '\uFEF4', '\uFEF2'),
    'ئ': ('\u0626', '\uFE89', '\uFE8C', '\uFE8A'),
    'ء': ('\u0621', '\u0621', '\u0621', '\u0621'),
    'ة': ('\u0629', '\uFE93', '\uFE94', '\uFE94'),
    'و': ('\u0648', '\u0648', '\uFEEE', '\uFEEE'),
}
NON_CONNECTING_AFTER = set('أإآدذرزژوؤء')

def fix_text(text, lang="fa"):
    if not text or lang == "en":
        return text
    
    lines = text.split("\n")
    fixed_lines = []
    for line in lines:
        words = line.split(" ")
        shaped_words = []
        for w in words:
            if not any('\u0600' <= c <= '\u06FF' or '\uFB50' <= c <= '\uFEFC' for c in w):
                shaped_words.append(w)
                continue
            
            n = len(w)
            word_chars = list(w)
            shaped = []
            for i in range(n):
                ch = word_chars[i]
                if ch not in ARABIC_FORMS:
                    shaped.append(ch)
                    continue
                prev_connects = (i > 0 and word_chars[i-1] in ARABIC_FORMS and word_chars[i-1] not in NON_CONNECTING_AFTER)
                next_connects = (i < n - 1 and word_chars[i+1] in ARABIC_FORMS)

                isolated, initial, medial, final = ARABIC_FORMS[ch]
                if prev_connects and next_connects:
                    shaped.append(medial)
                elif prev_connects and not next_connects:
                    shaped.append(final)
                elif not prev_connects and next_connects:
                    shaped.append(initial)
                else:
                    shaped.append(isolated)
            # در سیستم نمایش LTR کیوی، برای خوانش راست‌به‌چپ کاراکترها معکوس می‌شوند
            shaped_words.append("".join(reversed(shaped)))
        
        # ترتیب کلمات از راست به چپ
        fixed_lines.append(" ".join(reversed(shaped_words)))
    return "\n".join(fixed_lines)

STRINGS = {
    "fa": {
        "title": "آزمایشگر پروکسی تلگرام",
        "input_hint": "لینک‌های پروکسی را اینجا وارد کنید (هر خط یک لینک):\ntg://proxy?...\nhttps://t.me/socks?...",
        "btn_test": "شروع تست پروکسی‌ها",
        "btn_testing": "در حال تست... لطفاً صبر کنید",
        "btn_copy": "کپی پروکسی‌های سالم",
        "btn_channel": "کانال تلگرام",
        "btn_donate": "حمایت مالی",
        "copied": "در کلیپ‌بورد کپی شد!",
        "no_proxy": "هیچ پروکسی معتبری یافت نشد.",
        "status_ready": "آماده برای تست.",
        "status_testing": "در حال تست {done} از {total} پروکسی...",
        "donate_msg": "آدرس ولت BEP20 (USDT / BNB):\n{addr}",
        "donate_copied": "آدرس کپی شد!",
        "update_title": "به‌روزرسانی جدید",
        "btn_update": "دریافت نسخه جدید",
        "btn_later": "بعداً",
        "force_update_warning": "این نسخه قدیمی شده است. لطفاً نسخه جدید را نصب کنید.",
        "lang_btn": "تغییر زبان"
    },
    "ar": {
        "title": "فاحص بروكسي تيليجرام",
        "input_hint": "أدخل روابط البروكسي هنا:\ntg://proxy?...\nhttps://t.me/socks?...",
        "btn_test": "بدء فحص البروكسي",
        "btn_testing": "جاري الفحص... يرجى الانتظار",
        "btn_copy": "نسخ البروكسيات السليمة",
        "btn_channel": "القناة الرسمية",
        "btn_donate": "دعم المطور",
        "copied": "تم النسخ إلى الحافظة!",
        "no_proxy": "لم يتم العثور على روابط صالحة.",
        "status_ready": "جاهز للفحص.",
        "status_testing": "جاري اختبار {done} من {total} بروكسي...",
        "donate_msg": "عنوان المحفظة BEP20:\n{addr}",
        "donate_copied": "تم نسخ عنوان المحفظة!",
        "update_title": "تحديث جديد",
        "btn_update": "تحميل التحديث",
        "btn_later": "لاحقاً",
        "force_update_warning": "هذا الإصدار قديم، يرجى التحديث للمتابعة.",
        "lang_btn": "تغيير اللغة"
    },
    "en": {
        "title": "Telegram Proxy Tester",
        "input_hint": "Paste proxy links here (one per line):\ntg://proxy?...\nhttps://t.me/socks?...",
        "btn_test": "Start Testing",
        "btn_testing": "Testing... Please wait",
        "btn_copy": "Copy Working Proxies",
        "btn_channel": "Telegram Channel",
        "btn_donate": "Donate",
        "copied": "Copied to clipboard!",
        "no_proxy": "No valid proxy links found.",
        "status_ready": "Ready to test.",
        "status_testing": "Testing {done} of {total} proxies...",
        "donate_msg": "BEP20 Wallet Address (USDT / BNB):\n{addr}",
        "donate_copied": "Wallet address copied!",
        "update_title": "New Update Available",
        "btn_update": "Download Update",
        "btn_later": "Later",
        "force_update_warning": "This version is outdated. Please update to continue.",
        "lang_btn": "Language"
    }
}

KV = f"""
#:set FONT "{FONT_NAME}"

<ModernButton@Button>:
    font_name: FONT
    font_size: '15sp'
    background_normal: ''
    background_color: 0, 0, 0, 0
    canvas.before:
        Color:
            rgba: (0.45, 0.22, 0.95, 1) if self.state == 'normal' else (0.35, 0.15, 0.8, 1)
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [10]

<SecondaryButton@Button>:
    font_name: FONT
    font_size: '13sp'
    background_normal: ''
    background_color: 0, 0, 0, 0
    canvas.before:
        Color:
            rgba: (0.16, 0.22, 0.45, 0.9) if self.state == 'normal' else (0.12, 0.16, 0.35, 1)
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [8]

<RootWidget>:
    orientation: 'vertical'
    padding: ['14dp', '14dp', '14dp', '14dp']
    spacing: '10dp'
    canvas.before:
        Color:
            rgba: 0.06, 0.07, 0.14, 1
        Rectangle:
            pos: self.pos
            size: self.size

    # نوار بالا
    BoxLayout:
        size_hint_y: None
        height: '42dp'
        spacing: '8dp'

        Label:
            text: app.get_str('title')
            font_name: FONT
            font_size: '16sp'
            bold: True
            color: 0.9, 0.92, 1, 1
            halign: 'right'
            valign: 'middle'
            text_size: self.size

        Button:
            text: app.get_str('lang_btn')
            font_name: FONT
            font_size: '12sp'
            size_hint_x: None
            width: '100dp'
            background_normal: ''
            background_color: 0.2, 0.25, 0.45, 0.85
            on_release: app.open_language_selector()

    # ورودی متن
    TextInput:
        id: txt_input
        font_name: FONT
        hint_text: app.get_str('input_hint')
        size_hint_y: 0.32
        multiline: True
        background_color: 0.1, 0.12, 0.22, 0.95
        foreground_color: 0.92, 0.95, 1, 1
        hint_text_color: 0.5, 0.55, 0.7, 1
        padding: ['10dp', '10dp']

    # دکمه تست
    ModernButton:
        size_hint_y: None
        height: '48dp'
        text: app.get_str('btn_testing') if app.busy else app.get_str('btn_test')
        disabled: app.busy
        on_release: app.start_test(txt_input.text)

    # وضعیت
    Label:
        text: app.status_text
        font_name: FONT
        size_hint_y: None
        height: '24dp'
        font_size: '13sp'
        color: 0.4, 0.8, 1, 1
        halign: 'right'
        text_size: self.size

    # خروجی پروکسی‌ها
    TextInput:
        id: txt_output
        font_name: FONT
        text: app.results_text
        readonly: True
        size_hint_y: 0.38
        multiline: True
        background_color: 0.08, 0.1, 0.18, 0.95
        foreground_color: 0.3, 1, 0.6, 1
        padding: ['10dp', '10dp']

    # دکمه کپی
    SecondaryButton:
        size_hint_y: None
        height: '44dp'
        text: app.get_str('btn_copy')
        on_release: app.copy_results()

    # دکمه‌های پایین
    BoxLayout:
        size_hint_y: None
        height: '40dp'
        spacing: '8dp'

        SecondaryButton:
            text: app.get_str('btn_channel')
            on_release: app.open_url(app.channel_url)

        SecondaryButton:
            text: app.get_str('btn_donate')
            on_release: app.show_donate_popup()
"""

class RootWidget(BoxLayout):
    pass

class ProxyTesterApp(App):
    current_lang = StringProperty("fa")
    busy = BooleanProperty(False)
    status_text = StringProperty("")
    results_text = StringProperty("")
    channel_url = StringProperty(CHANNEL_URL)

    def build(self):
        self.title = "Telegram Proxy Tester"
        self.status_text = self.get_str("status_ready")
        Builder.load_string(KV)
        root = RootWidget()
        Clock.schedule_once(lambda dt: self.check_updates_background(), 2)
        return root

    def get_str(self, key):
        raw = STRINGS.get(self.current_lang, STRINGS["en"]).get(key, "")
        return fix_text(raw, self.current_lang)

    def open_url(self, url):
        try:
            webbrowser.open(url)
        except Exception:
            pass

    def check_updates_background(self):
        threading.Thread(target=self._fetch_version_info, daemon=True).start()

    def _fetch_version_info(self):
        try:
            req = urllib.request.Request(
                VERSION_CHECK_URL,
                headers={"User-Agent": "TelegramProxyTesterApp"}
            )
            with urllib.request.urlopen(req, timeout=6) as response:
                if response.status == 200:
                    data = json.loads(response.read().decode("utf-8"))
                    latest = data.get("latest_version", CURRENT_APP_VERSION)
                    if latest != CURRENT_APP_VERSION:
                        Clock.schedule_once(lambda dt: self.show_update_popup(data), 0)
        except Exception:
            pass

    def show_update_popup(self, update_data):
        is_force = update_data.get("force_update", False)
        target_url = update_data.get("download_url", CHANNEL_URL)
        msg_key = f"message_{self.current_lang}"
        user_msg = update_data.get(msg_key, update_data.get("message_fa", ""))
        if is_force:
            user_msg += "\n\n" + STRINGS.get(self.current_lang, STRINGS["en"])["force_update_warning"]

        view = ModalView(size_hint=(0.85, 0.45), auto_dismiss=not is_force, background_color=[0, 0, 0, 0.88])
        layout = BoxLayout(orientation="vertical", padding=16, spacing=12)

        title_lbl = Label(
            text=self.get_str("update_title"),
            font_name=FONT_NAME,
            font_size='16sp',
            bold=True,
            size_hint_y=None,
            height='30dp',
            color=(1, 0.8, 0.2, 1)
        )
        msg_lbl = Label(
            text=fix_text(user_msg, self.current_lang),
            font_name=FONT_NAME,
            font_size='13sp',
            halign='center',
            color=(0.95, 0.95, 1, 1)
        )
        msg_lbl.bind(size=msg_lbl.setter('text_size'))

        btn_dl = Button(
            text=self.get_str("btn_update"),
            font_name=FONT_NAME,
            size_hint_y=None,
            height='44dp',
            background_normal='',
            background_color=(0.1, 0.7, 0.35, 1)
        )
        btn_dl.bind(on_release=lambda x: self.open_url(target_url))

        layout.add_widget(title_lbl)
        layout.add_widget(msg_lbl)
        layout.add_widget(btn_dl)

        if not is_force:
            btn_close = Button(
                text=self.get_str("btn_later"),
                font_name=FONT_NAME,
                size_hint_y=None,
                height='36dp',
                background_normal='',
                background_color=(0.25, 0.28, 0.38, 1)
            )
            btn_close.bind(on_release=view.dismiss)
            layout.add_widget(btn_close)

        view.add_widget(layout)
        view.open()

    def open_language_selector(self):
        view = ModalView(size_hint=(0.78, 0.4), background_color=[0, 0, 0, 0.85])
        layout = BoxLayout(orientation="vertical", padding=14, spacing=10)

        langs = [("فارسی", "fa"), ("العربية", "ar"), ("English", "en")]
        for label_text, code in langs:
            btn = Button(
                text=label_text,
                font_name=FONT_NAME,
                font_size='16sp',
                background_normal='',
                background_color=(0.28, 0.18, 0.65, 1)
            )
            def set_l(instance, c=code):
                self.current_lang = c
                self.status_text = self.get_str("status_ready")
                view.dismiss()
            btn.bind(on_release=set_l)
            layout.add_widget(btn)

        view.add_widget(layout)
        view.open()

    def show_donate_popup(self):
        view = ModalView(size_hint=(0.85, 0.45), background_color=[0, 0, 0, 0.85])
        layout = BoxLayout(orientation="vertical", padding=16, spacing=12)

        lbl = Label(
            text=self.get_str("donate_msg").format(addr=DONATE_WALLET),
            font_name=FONT_NAME,
            font_size='13sp',
            halign='center',
            color=(0.9, 0.95, 1, 1)
        )
        lbl.bind(size=lbl.setter('text_size'))

        btn_copy_wallet = Button(
            text="Copy Address",
            font_name=FONT_NAME,
            size_hint_y=None,
            height='44dp',
            background_normal='',
            background_color=(0.4, 0.2, 0.8, 1)
        )
        def copy_w(instance):
            Clipboard.copy(DONATE_WALLET)
            btn_copy_wallet.text = self.get_str("donate_copied")
        btn_copy_wallet.bind(on_release=copy_w)

        btn_close = Button(
            text="Close",
            size_hint_y=None,
            height='38dp',
            background_normal='',
            background_color=(0.2, 0.25, 0.35, 1)
        )
        btn_close.bind(on_release=view.dismiss)

        layout.add_widget(lbl)
        layout.add_widget(btn_copy_wallet)
        layout.add_widget(btn_close)
        view.add_widget(layout)
        view.open()

    def copy_results(self):
        if self.results_text:
            Clipboard.copy(self.results_text)
            self.status_text = self.get_str("copied")

    def parse_links(self, text):
        proxies = []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                u = urlparse(line)
                q = parse_qs(u.query)
                server = q.get('server', [None])[0]
                port = q.get('port', [None])[0]
                secret_val = q.get('secret', [None])[0]
                if server and port:
                    proxies.append({
                        "link": line,
                        "server": server,
                        "port": int(port),
                        "secret": secret_val
                    })
            except Exception:
                continue
        return proxies

    def check_tcp(self, server, port, timeout=3.5):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(timeout)
            start = time.time()
            s.connect((server, port))
            ping = int((time.time() - start) * 1000)
            s.close()
            return ping
        except Exception:
            return None

    def start_test(self, text):
        if self.busy:
            return
        proxies = self.parse_links(text)
        if not proxies:
            self.status_text = self.get_str("no_proxy")
            return

        self.busy = True
        self.results_text = ""
        threading.Thread(target=self.run_tests_thread, args=(proxies,), daemon=True).start()

    def run_tests_thread(self, proxies):
        total = len(proxies)
        valid_list = []

        for idx, p in enumerate(proxies):
            msg = self.get_str("status_testing").format(done=idx + 1, total=total)
            Clock.schedule_once(lambda dt, m=msg: setattr(self, 'status_text', m), 0)

            ping = self.check_tcp(p["server"], p["port"])
            if ping is not None:
                valid_list.append((ping, p["link"]))

        valid_list.sort(key=lambda x: x[0])
        final_text = "\n".join([f"{p[0]}ms  ->  {p[1]}" for p in valid_list])

        def update_ui(dt):
            self.results_text = final_text if final_text else self.get_str("no_proxy")
            self.status_text = self.get_str("status_ready")
            self.busy = False

        Clock.schedule_once(update_ui, 0)

if __name__ == "__main__":
    ProxyTesterApp().run()
, 0.8, 1, 1

    # خروجی پروکسی‌ها (بدون تغییر جهت)
    TextInput:
        id: txt_output
        font_name: FONT
        text: app.results_text
        readonly: True
        size_hint_y: 0.38
        multiline: True
        background_color: 0.08, 0.1, 0.18, 0.95
        foreground_color: 0.3, 1, 0.6, 1
        padding: ['10dp', '10dp']

    # دکمه کپی
    SecondaryButton:
        size_hint_y: None
        height: '44dp'
        text: app.get_str('btn_copy')
        on_release: app.copy_results()

    # دکمه‌های پایین
    BoxLayout:
        size_hint_y: None
        height: '40dp'
        spacing: '8dp'

        SecondaryButton:
            text: app.get_str('btn_channel')
            on_release: app.open_url(app.channel_url)

        SecondaryButton:
            text: app.get_str('btn_donate')
            on_release: app.show_donate_popup()
"""

class RootWidget(BoxLayout):
    pass

class ProxyTesterApp(App):
    current_lang = StringProperty("fa")
    busy = BooleanProperty(False)
    status_text = StringProperty("")
    results_text = StringProperty("")
    channel_url = StringProperty(CHANNEL_URL)

    def build(self):
        self.title = "Telegram Proxy Tester"
        self.status_text = self.get_str("status_ready")
        Builder.load_string(KV)
        root = RootWidget()
        Clock.schedule_once(lambda dt: self.check_updates_background(), 2)
        return root

    def get_str(self, key):
        raw = STRINGS.get(self.current_lang, STRINGS["en"]).get(key, "")
        return fix_text(raw, self.current_lang)

    def open_url(self, url):
        try:
            webbrowser.open(url)
        except Exception:
            pass

    def check_updates_background(self):
        threading.Thread(target=self._fetch_version_info, daemon=True).start()

    def _fetch_version_info(self):
        try:
            req = urllib.request.Request(
                VERSION_CHECK_URL,
                headers={"User-Agent": "TelegramProxyTesterApp"}
            )
            with urllib.request.urlopen(req, timeout=6) as response:
                if response.status == 200:
                    data = json.loads(response.read().decode("utf-8"))
                    latest = data.get("latest_version", CURRENT_APP_VERSION)
                    if latest != CURRENT_APP_VERSION:
                        Clock.schedule_once(lambda dt: self.show_update_popup(data), 0)
        except Exception:
            pass

    def show_update_popup(self, update_data):
        is_force = update_data.get("force_update", False)
        target_url = update_data.get("download_url", CHANNEL_URL)
        msg_key = f"message_{self.current_lang}"
        user_msg = update_data.get(msg_key, update_data.get("message_fa", ""))
        if is_force:
            user_msg += "\n\n" + STRINGS.get(self.current_lang, STRINGS["en"])["force_update_warning"]

        view = ModalView(size_hint=(0.85, 0.45), auto_dismiss=not is_force, background_color=[0, 0, 0, 0.88])
        layout = BoxLayout(orientation="vertical", padding=16, spacing=12)

        title_lbl = Label(
            text=self.get_str("update_title"),
            font_name=FONT_NAME,
            font_size='16sp',
            bold=True,
            size_hint_y=None,
            height='30dp',
            color=(1, 0.8, 0.2, 1)
        )
        msg_lbl = Label(
            text=fix_text(user_msg, self.current_lang),
            font_name=FONT_NAME,
            font_size='13sp',
            halign='center',
            color=(0.95, 0.95, 1, 1)
        )
        msg_lbl.bind(size=msg_lbl.setter('text_size'))

        btn_dl = Button(
            text=self.get_str("btn_update"),
            font_name=FONT_NAME,
            size_hint_y=None,
            height='44dp',
            background_normal='',
            background_color=(0.1, 0.7, 0.35, 1)
        )
        btn_dl.bind(on_release=lambda x: self.open_url(target_url))

        layout.add_widget(title_lbl)
        layout.add_widget(msg_lbl)
        layout.add_widget(btn_dl)

        if not is_force:
            btn_close = Button(
                text=self.get_str("btn_later"),
                font_name=FONT_NAME,
                size_hint_y=None,
                height='36dp',
                background_normal='',
                background_color=(0.25, 0.28, 0.38, 1)
            )
            btn_close.bind(on_release=view.dismiss)
            layout.add_widget(btn_close)

        view.add_widget(layout)
        view.open()

    def open_language_selector(self):
        view = ModalView(size_hint=(0.78, 0.4), background_color=[0, 0, 0, 0.85])
        layout = BoxLayout(orientation="vertical", padding=14, spacing=10)

        langs = [("فارسی", "fa"), ("العربية", "ar"), ("English", "en")]
        for label_text, code in langs:
            btn = Button(
                text=label_text,
                font_name=FONT_NAME,
                font_size='16sp',
                background_normal='',
                background_color=(0.28, 0.18, 0.65, 1)
            )
            def set_l(instance, c=code):
                self.current_lang = c
                self.status_text = self.get_str("status_ready")
                view.dismiss()
            btn.bind(on_release=set_l)
            layout.add_widget(btn)

        view.add_widget(layout)
        view.open()

    def show_donate_popup(self):
        view = ModalView(size_hint=(0.85, 0.45), background_color=[0, 0, 0, 0.85])
        layout = BoxLayout(orientation="vertical", padding=16, spacing=12)

        lbl = Label(
            text=self.get_str("donate_msg").format(addr=DONATE_WALLET),
            font_name=FONT_NAME,
            font_size='13sp',
            halign='center',
            color=(0.9, 0.95, 1, 1)
        )
        lbl.bind(size=lbl.setter('text_size'))

        btn_copy_wallet = Button(
            text="Copy Address",
            font_name=FONT_NAME,
            size_hint_y=None,
            height='44dp',
            background_normal='',
            background_color=(0.4, 0.2, 0.8, 1)
        )
        def copy_w(instance):
            Clipboard.copy(DONATE_WALLET)
            btn_copy_wallet.text = self.get_str("donate_copied")
        btn_copy_wallet.bind(on_release=copy_w)

        btn_close = Button(
            text="Close",
            size_hint_y=None,
            height='38dp',
            background_normal='',
            background_color=(0.2, 0.25, 0.35, 1)
        )
        btn_close.bind(on_release=view.dismiss)

        layout.add_widget(lbl)
        layout.add_widget(btn_copy_wallet)
        layout.add_widget(btn_close)
        view.add_widget(layout)
        view.open()

    def copy_results(self):
        if self.results_text:
            Clipboard.copy(self.results_text)
            self.status_text = self.get_str("copied")

    def parse_links(self, text):
        proxies = []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                u = urlparse(line)
                q = parse_qs(u.query)
                server = q.get('server', [None])[0]
                port = q.get('port', [None])[0]
                secret_param = q.get('secret', [None])[0]
                if server and port:
                    proxies.append({
                        "link": line,
                        "server": server,
                        "port": int(port),
                        "secret": secret_param
                    })
            except Exception:
                continue
        return proxies

    def check_tcp(self, server, port, timeout=3.5):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(timeout)
            start = time.time()
            s.connect((server, port))
            ping = int((time.time() - start) * 1000)
            s.close()
            return ping
        except Exception:
            return None

    def start_test(self, text):
        if self.busy:
            return
        proxies = self.parse_links(text)
        if not proxies:
            self.status_text = self.get_str("no_proxy")
            return

        self.busy = True
        self.results_text = ""
        threading.Thread(target=self.run_tests_thread, args=(proxies,), daemon=True).start()

    def run_tests_thread(self, proxies):
        total = len(proxies)
        valid_list = []

        for idx, p in enumerate(proxies):
            msg = self.get_str("status_testing").format(done=idx + 1, total=total)
            Clock.schedule_once(lambda dt, m=msg: setattr(self, 'status_text', m), 0)

            ping = self.check_tcp(p["server"], p["port"])
            if ping is not None:
                valid_list.append((ping, p["link"]))

        valid_list.sort(key=lambda x: x[0])
        final_text = "\n".join([f"{p[0]}ms  ->  {p[1]}" for p in valid_list])

        def update_ui(dt):
            self.results_text = final_text if final_text else self.get_str("no_proxy")
            self.status_text = self.get_str("status_ready")
            self.busy = False

        Clock.schedule_once(update_ui, 0)

if __name__ == "__main__":
    ProxyTesterApp().run()
