import threading
import time
from kivy.app import App
from kivy.lang import Builder
from kivy.uix.boxlayout import BoxLayout
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard

# ایمپورت ایمن برای جلوگیری از کرش هنگام بارگذاری
try:
    import socks
    import requests
    MODULES_OK = True
    LOAD_ERROR = ""
except Exception as e:
    MODULES_OK = False
    LOAD_ERROR = str(e)

KV = '''
<Root>:
    orientation: 'vertical'
    padding: 15
    spacing: 10

    Label:
        text: "Telegram Proxy Tester"
        font_size: '22sp'
        bold: True
        size_hint_y: None
        height: '40dp'

    Label:
        text: "پروکسی‌ها را وارد کنید (هر خط یکی - tg:// یا t.me/socks):"
        font_size: '14sp'
        size_hint_y: None
        height: '30dp'

    TextInput:
        id: proxy_input
        multiline: True
        hint_text: "tg://socks?server=...\\nhttps://t.me/socks?server=..."
        size_hint_y: 0.35

    Button:
        id: test_btn
        text: "شروع تست سرعت"
        font_size: '16sp'
        size_hint_y: None
        height: '48dp'
        on_press: root.start_testing()

    Label:
        id: status_label
        text: "وضعیت: آماده"
        font_size: '14sp'
        size_hint_y: None
        height: '30dp'

    TextInput:
        id: output_area
        readonly: True
        multiline: True
        text: ""
        size_hint_y: 0.35

    Button:
        id: copy_btn
        text: "کپی بهترین پروکسی در کلیپ‌بورد"
        font_size: '16sp'
        size_hint_y: None
        height: '48dp'
        disabled: True
        on_press: root.copy_best()
'''

class Root(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.best_proxy = None
        Clock.schedule_once(self.check_modules, 0.5)

    def check_modules(self, dt):
        if not MODULES_OK:
            self.ids.status_label.text = "خطا در ماژول‌ها!"
            self.ids.output_area.text = f"خطا در بارگذاری پیش‌نیازها:\n{LOAD_ERROR}\n\nلطفاً بیلد را بررسی کنید."
            self.ids.test_btn.disabled = True

    def start_testing(self):
        text = self.ids.proxy_input.text.strip()
        if not text:
            self.ids.status_label.text = "لطفاً ابتدا چند پروکسی وارد کنید."
            return

        proxies = [p.strip() for p in text.splitlines() if p.strip()]
        self.ids.test_btn.disabled = True
        self.ids.copy_btn.disabled = True
        self.ids.output_area.text = "در حال شروع تست..."
        self.ids.status_label.text = f"در حال تست {len(proxies)} پروکسی..."

        threading.Thread(target=self.run_tests, args=(proxies,), daemon=True).Thread = None
        threading.Thread(target=self.run_tests, args=(proxies,), daemon=True).start()

    def run_tests(self, proxies):
        results = []
        for i, proxy in enumerate(proxies):
            Clock.schedule_once(lambda dt, idx=i+1, total=len(proxies): 
                                self.update_status(f"تست پروکسی {idx} از {total}..."), 0)
            
            # استخراج سرور و پورت ساده
            server, port = self.parse_proxy(proxy)
            if not server or not port:
                results.append((proxy, 99999, "فرمت نامعتبر"))
                continue

            # سنجش پینگ TCP
            ping = self.test_connection(server, port)
            if ping is not None:
                results.append((proxy, ping, f"{int(ping * 1000)}ms"))
            else:
                results.append((proxy, 99999, "قطع/ناموفق"))

        # مرتب‌سازی بر اساس پینگ
        results.sort(key=lambda x: x[1])
        valid = [r for r in results if r[1] < 99999]

        if valid:
            self.best_proxy = valid[0][0]
            output_text = "نتیجه تست (بهترین‌ها به ترتیب):\n"
            for p, ping, desc in results:
                output_text += f"[{desc}] {p}\n"
        else:
            self.best_proxy = None
            output_text = "هیچ‌کدام از پروکسی‌ها متصل نشدند یا پاسخ ندادند."

        Clock.schedule_once(lambda dt: self.finish_tests(output_text, bool(valid)), 0)

    def parse_proxy(self, proxy_str):
        try:
            import urllib.parse as urlparse
            parsed = urlparse.urlparse(proxy_str)
            params = dict(urlparse.parse_qsl(parsed.query))
            server = params.get('server')
            port = params.get('port')
            if server and port:
                return server, int(port)
        except Exception:
            pass
        return None, None

    def test_connection(self, server, port):
        import socket
        try:
            start = time.time()
            s = socket.create_connection((server, port), timeout=3)
            s.close()
            return time.time() - start
        except Exception:
            return None

    def update_status(self, text):
        self.ids.status_label.text = text

    def finish_tests(self, output_text, has_valid):
        self.ids.status_label.text = "تست پایان یافت."
        self.ids.output_area.text = output_text
        self.ids.test_btn.disabled = False
        if has_valid:
            self.ids.copy_btn.disabled = False

    def copy_best(self):
        if self.best_proxy:
            Clipboard.copy(self.best_proxy)
            self.ids.status_label.text = "بهترین پروکسی در کلیپ‌بورد کپی شد!"


class ProxyTesterApp(App):
    def build(self):
        Builder.load_string(KV)
        return Root()


if __name__ == '__main__':
    ProxyTesterApp().run()
