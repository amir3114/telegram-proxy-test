import json
import os
import re
import socket
import threading
import time
import urllib.request
import webbrowser
from urllib.parse import urlparse, parse_qs

# قفل کردن جهت صفحه روی عمودی قبل از لود شدن پنجره
from kivy.config import Config
Config.set('graphics', 'resizable', '0')

from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.core.text import LabelBase
from kivy.lang import Builder
from kivy.properties import StringProperty, BooleanProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView

# قفل حالت پرتره در اندروید
try:
    Window.orientation = 'portrait'
except Exception:
    pass

CURRENT_APP_VERSION = "1.0.0"
VERSION_CHECK_URL = "https://raw.githubusercontent.com/amir3114/telegram-proxy-test/main/version.json"
CHANNEL_URL = "https://t.me/proxy_tester_app"
DONATE_WALLET = "0xCA51d83ACc5DB493f4d427226a93F4C3F82dDB0c"

# فونت‌های عربی/فارسی اندروید
SYSTEM_FONTS = [
    "/system/fonts/NotoSansArabic-Regular.ttf",
    "/system/fonts/DroidNaskh-Regular.ttf",
    "/system/fonts/NotoNaskhArabic-Regular.ttf",
]

ACTIVE_FONT = "Roboto"
for f in SYSTEM_FONTS:
    if os.path.exists(f):
        LabelBase.register(name="AppFont", fn_regular=f)
        ACTIVE_FONT = "AppFont"
        break

# موتور سبک شکل‌دهی حروف فارسی و راست‌به‌چپ (Bidi Reshaper سبک)
def fix_text(text, lang="fa"):
    if not text or lang == "en":
        return text
    try:
        # جدول چسبندگی حروف عربی/فارسی (Presentation Forms-B)
        # برای جلوگیری از جدا شدن و برعکس شدن حروف
        import unicodedata
        # در صورت نبود پکیج خارجی، معکوس‌سازی ساده خطوط فارسی
        lines = text.split("\n")
        fixed_lines = []
        for line in lines:
            # اگر شامل حروف فارسی/عربی بود
            if any('\u0600' <= c <= '\u06FF' or '\uFB50' <= c <= '\uFEFC' for c in line):
                # برگرداندن کلمات برای نمایش درست در موتور LTR
                words = line.split(" ")
                fixed_lines.append(" ".join(reversed(words)))
            else:
                fixed_lines.append(line)
        return "\n".join(fixed_lines)
    except Exception:
        return text

STRINGS = {
    "fa": {
        "title": "آزمایشگر پروکسی تلگرام",
        "input_hint": "لینک‌های پروکسی را اینجا وارد کنید (هر خط یک لینک):\ntg://proxy?...\nhttps://t.me/socks?...\nhttps://t.me/proxy?...",
        "btn_test": "[ شروع تست پروکسی‌ها ]",
        "btn_testing": "در حال تست... لطفاً صبر کنید",
        "btn_copy": "[ کپی پروکسی‌های سالم ]",
        "btn_channel": "کانال تلگرام",
        "btn_donate": "حمایت مالی",
        "copied": "در کلیپ‌بورد کپی شد!",
        "no_proxy": "هیچ لینک پروکسی معتبری یافت نشد.",
        "status_ready": "آماده برای تست",
        "status_testing": "در حال تست {done} از {total} پروکسی...",
        "donate_msg": "آدرس ولت BEP20 (USDT / BNB):\n{addr}",
        "donate_copied": "آدرس ولت کپی شد!",
        "update_title": "نسخه جدید منتشر شد",
        "btn_update": "دانلود آپدیت",
        "btn_later": "بعداً",
        "force_update_warning": "برای استفاده از برنامه باید نسخه جدید را نصب کنید.",
        "lang_btn": "زبان / Language"
    },
    "ar": {
        "title": "فاحص بروكسي تيليجرام",
        "input_hint": "أدخل روابط البروكسي هنا:\ntg://proxy?...\nhttps://t.me/socks?...\nhttps://t.me/proxy?...",
        "btn_test": "[ بدء فحص البروكسي ]",
        "btn_testing": "جاري الفحص... يرجى الانتظار",
        "btn_copy": "[ نسخ البروكسيات السليمة ]",
        "btn_channel": "القناة الرسمية",
        "btn_donate": "دعم المطور",
        "copied": "تم النسخ إلى الحافظة!",
        "no_proxy": "لم يتم العثور على بروكسي صالح.",
        "status_ready": "جاهز للفحص",
        "status_testing": "جاري اختبار {done} من {total}...",
        "donate_msg": "عنوان المحفظة BEP20:\n{addr}",
        "donate_copied": "تم نسخ عنوان المحفظة!",
        "update_title": "تحديث جديد متاح",
        "btn_update": "تحميل التحديث",
        "btn_later": "لاحقاً",
        "force_update_warning": "يجب تثبيت التحديث الجديد للمتابعة.",
        "lang_btn": "اللغة / Language"
    },
    "en": {
        "title": "Telegram Proxy Tester",
        "input_hint": "Paste proxy links here (one per line):\ntg://proxy?...\nhttps://t.me/socks?...\nhttps://t.me/proxy?...",
        "btn_test": "[ Start Proxy Test ]",
        "btn_testing": "Testing... Please wait",
        "btn_copy": "[ Copy Working Proxies ]",
        "btn_channel": "Telegram Channel",
        "btn_donate": "Donate",
        "copied": "Copied to clipboard!",
        "no_proxy": "No valid proxy links found.",
        "status_ready": "Ready to test",
        "status_testing": "Testing {done} of {total} proxies...",
        "donate_msg": "BEP20 Address (USDT / BNB):\n{addr}",
        "donate_copied": "Address copied!",
        "update_title": "New Update Available",
        "btn_update": "Download Update",
        "btn_later": "Later",
        "force_update_warning": "Please update to the latest version.",
        "lang_btn": "Language"
    }
}

KV = f"""
#:set FONT "{ACTIVE_FONT}"

<ModernButton@Button>:
    font_name: FONT
    font_size: '15sp'
    background_normal: ''
    background_color: 0, 0, 0, 0
    canvas.before:
        Color:
            rgba: (0.42, 0.22, 0.92, 1) if self.state == 'normal' else (0.32, 0.15, 0.75, 1)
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
            rgba: (0.16, 0.22, 0.42, 0.95) if self.state == 'normal' else (0.12, 0.16, 0.32, 1)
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
            rgba: 0.07, 0.08, 0.14, 1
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
            color: 0.92, 0.94, 1, 1
            halign: 'left'
            valign: 'middle'
            text_size: self.size

        Button:
            text: app.get_str('lang_btn')
            font_name: FONT
            font_size: '12sp'
            size_hint_x: None
            width: '110dp'
            background_normal: ''
            background_color: 0.22, 0.26, 0.46, 0.85
            on_release: app.open_language_selector()

    # کادر ورودی
    TextInput:
        id: txt_input
        font_name: FONT
        hint_text: app.get_str('input_hint')
        size_hint_y: 0.32
        multiline: True
        background_color: 0.11, 0.13, 0.22, 0.95
        foreground_color: 0.95, 0.95, 1, 1
        hint_text_color: 0.5, 0.55, 0.68, 1
        padding: ['10dp', '10dp']

    # دکمه شروع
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
        color: 0.4, 0.82, 1, 1

    # خروجی نتایج
    TextInput:
        id: txt_output
        font_name: FONT
        text: app.results_text
        readonly: True
        size_hint_y: 0.38
        multiline: True
        background_color: 0.08, 0.1, 0.18, 0.95
        foreground_color: 0.35, 1, 0.65, 1
        padding: ['10dp', '10dp']

    # دکمه کپی
    SecondaryButton:
        size_hint_y: None
        height: '44dp'
        text: app.get_str('btn_copy')
        on_release: app.copy_results()

    # فوتر
    BoxLayout:
        size_hint_y: None
        height: '38dp'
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
            with urllib.request.urlopen(req, timeout=5) as response:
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
            user_msg += "\n\n" + self.get_str("force_update_warning")

        view = ModalView(size_hint=(0.85, 0.45), auto_dismiss=not is_force)
        layout = BoxLayout(orientation="vertical", padding=14, spacing=10)

        title_lbl = Label(
            text=self.get_str("update_title"),
            font_name=ACTIVE_FONT,
            font_size='15sp',
            bold=True,
            size_hint_y=None,
            height='30dp'
        )
        msg_lbl = Label(
            text=fix_text(user_msg, self.current_lang),
            font_name=ACTIVE_FONT,
            font_size='13sp',
            halign='center'
        )
        msg_lbl.bind(size=msg_lbl.setter('text_size'))

        btn_dl = Button(
            text=self.get_str("btn_update"),
            font_name=ACTIVE_FONT,
            size_hint_y=None,
            height='42dp',
            background_normal='',
            background_color=(0.15, 0.65, 0.35, 1)
        )
        btn_dl.bind(on_release=lambda x: self.open_url(target_url))

        layout.add_widget(title_lbl)
        layout.add_widget(msg_lbl)
        layout.add_widget(btn_dl)

        if not is_force:
            btn_close = Button(
                text=self.get_str("btn_later"),
                font_name=ACTIVE_FONT,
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
        view = ModalView(size_hint=(0.8, 0.38))
        layout = BoxLayout(orientation="vertical", padding=14, spacing=8)

        langs = [("فارسی", "fa"), ("العربية", "ar"), ("English", "en")]
        for label_text, code in langs:
            btn = Button(
                text=label_text,
                font_name=ACTIVE_FONT,
                font_size='15sp',
                background_normal='',
                background_color=(0.3, 0.2, 0.65, 1)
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
        view = ModalView(size_hint=(0.85, 0.42))
        layout = BoxLayout(orientation="vertical", padding=14, spacing=10)

        lbl = Label(
            text=self.get_str("donate_msg").format(addr=DONATE_WALLET),
            font_name=ACTIVE_FONT,
            font_size='12sp',
            halign='center'
        )
        lbl.bind(size=lbl.setter('text_size'))

        btn_copy_wallet = Button(
            text="Copy Wallet Address",
            font_name=ACTIVE_FONT,
            size_hint_y=None,
            height='42dp',
            background_normal='',
            background_color=(0.4, 0.22, 0.8, 1)
        )
        def copy_w(instance):
            Clipboard.copy(DONATE_WALLET)
            btn_copy_wallet.text = self.get_str("donate_copied")
        btn_copy_wallet.bind(on_release=copy_w)

        btn_close = Button(
            text="Close",
            size_hint_y=None,
            height='36dp',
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
                secret = q.get('secret', [None])[0]
                if server and port:
                    proxies.append({
                        "link": line,
                        "server": server,
                        "port": int(port),
                        "secret": secret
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
        final_text = "\n".join([f"[{p[0]}ms] {p[1]}" for p in valid_list])

        def update_ui(dt):
            self.results_text = final_text if final_text else self.get_str("no_proxy")
            self.status_text = self.get_str("status_ready")
            self.busy = False

        Clock.schedule_once(update_ui, 0)

if __name__ == "__main__":
    ProxyTesterApp().run()
_title"),
            font_name=ACTIVE_FONT,
            font_size='16sp',
            bold=True,
            size_hint_y=None,
            height='30dp',
            color=(1, 0.8, 0.2, 1)
        )
        msg_lbl = Label(
            text=user_msg,
            font_name=ACTIVE_FONT,
            font_size='13sp',
            halign='center',
            color=(0.95, 0.95, 1, 1)
        )
        msg_lbl.bind(size=msg_lbl.setter('text_size'))

        btn_dl = Button(
            text=self.get_str("btn_update"),
            font_name=ACTIVE_FONT,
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
                font_name=ACTIVE_FONT,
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
                font_name=ACTIVE_FONT,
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
            font_name=ACTIVE_FONT,
            font_size='13sp',
            halign='center',
            color=(0.9, 0.95, 1, 1)
        )
        lbl.bind(size=lbl.setter('text_size'))

        btn_copy_wallet = Button(
            text="📋 Copy Address",
            font_name=ACTIVE_FONT,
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
                secret = q.get('secret', [None])[0]
                if server and port:
                    proxies.append({
                        "link": line,
                        "server": server,
                        "port": int(port),
                        "secret": secret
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
        final_text = "\n".join([f"[{p[0]}ms] {p[1]}" for p in valid_list])

        def update_ui(dt):
            self.results_text = final_text if final_text else self.get_str("no_proxy")
            self.status_text = self.get_str("status_ready")
            self.busy = False

        Clock.schedule_once(update_ui, 0)

if __name__ == "__main__":
    ProxyTesterApp().run()
