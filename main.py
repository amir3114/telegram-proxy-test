# -*- coding: utf-8 -*-
import threading, time
from urllib.parse import urlparse, parse_qs, quote
import requests
import socks
from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.lang import Builder
from kivy.properties import StringProperty
from kivy.uix.boxlayout import BoxLayout

KV = """
<Root>:
    orientation: 'vertical'
    padding: '14dp'
    spacing: '8dp'
    Label:
        text: 'آزمایش پراکسی تلگرام'
        size_hint_y: None
        height: '42dp'
        font_size: '22sp'
    Label:
        text: 'لینک‌ها را وارد کنید؛ هر خط یک لینک'
        size_hint_y: None
        height: '28dp'
        halign: 'right'
        text_size: self.size
    TextInput:
        id: links
        hint_text: 'tg://proxy?... ، https://t.me/socks?... یا socks5://...'
        multiline: True
        size_hint_y: .35
    BoxLayout:
        size_hint_y: None
        height: '48dp'
        spacing: '8dp'
        Button:
            text: 'آزمایش'
            on_release: app.start_test(links.text)
        Button:
            text: 'کپی نتایج'
            on_release: app.copy_results()
    Label:
        text: 'نتایج به شبکه موبایل/Wi-Fi فعلی وابسته‌اند و Cloudflare ممکن است در دسترس نباشد. سرعت MTProto قابل اندازه‌گیری نیست؛ فقط اتصال و RTT بررسی می‌شود. Tkinter برای APK مناسب نیست؛ این برنامه از Kivy استفاده می‌کند.'
        size_hint_y: None
        height: '105dp'
        font_size: '13sp'
        halign: 'right'
        valign: 'middle'
        text_size: self.width, None
    TextInput:
        id: output
        text: app.status
        readonly: True
        multiline: True
        size_hint_y: .65
        halign: 'left'
class Root(BoxLayout):
    pass
"""

def parse_proxy(line):
    line = line.strip().strip('"\'')
    try:
        u = urlparse(line); scheme = u.scheme.lower()
        if scheme in ('tg','https') and u.path.rstrip('/').split('/')[-1] in ('proxy','socks'):
            kind = u.path.rstrip('/').split('/')[-1]; q = parse_qs(u.query)
            host = (q.get('server') or [''])[0]; port = (q.get('port') or [''])[0]
            if kind == 'proxy':
                secret = (q.get('secret') or [''])[0]
                if host and port and secret: return {'type':'mtproto','host':host,'port':int(port),'link':line}
            else:
                user=(q.get('user') or [''])[0]; password=(q.get('pass') or [''])[0]
                if host and port: return {'type':'socks5','host':host,'port':int(port),'user':user,'password':password,'link':line}
        if scheme == 'socks5' and u.hostname and u.port:
            return {'type':'socks5','host':u.hostname,'port':u.port,'user':u.username or '', 'password':u.password or '', 'link':line}
    except (ValueError, TypeError):
        return None
    return None

def unique_proxies(text):
    seen=set(); result=[]
    for line in text.splitlines():
        p=parse_proxy(line)
        if p:
            key=(p['type'],p['host'].lower(),p['port'],p.get('user',''),p.get('password',''))
            if key not in seen: seen.add(key); result.append(p)
    return result

def socks_download(p, amount, timeout=12):
    auth=(quote(p['user'],safe='')+':'+quote(p['password'],safe='')+'@') if p['user'] else ''
    url='socks5h://{}{}:{}'.format(auth,p['host'],p['port'])
    start=time.monotonic()
    with requests.get('https://speed.cloudflare.com/__down?bytes={}'.format(amount), proxies={'http':url,'https':url}, timeout=timeout, stream=True) as response:
        response.raise_for_status(); received=0
        for chunk in response.iter_content(16384):
            if chunk:
                received += len(chunk)
                if received >= amount: break
    if not received: raise RuntimeError('پاسخی دریافت نشد')
    return time.monotonic()-start, min(received,amount)

def tcp_check(p, timeout=8):
    import socket
    start=time.monotonic()
    with socket.create_connection((p['host'],p['port']),timeout=timeout): pass
    return time.monotonic()-start

class ProxyTesterApp(App):
    status=StringProperty('آماده؛ لینک‌های پراکسی را وارد کنید.')
    busy=False
    def build(self):
        self.title='آزمایش پراکسی'; Builder.load_string(KV); return Root()
    def start_test(self,text):
        if self.busy: return
        proxies=unique_proxies(text)
        if not proxies: self.status='لینک پراکسی معتبر پیدا نشد.'; return
        self.busy=True; self.status='آزمایش آغاز شد...'
        threading.Thread(target=self.run_tests,args=(proxies,),daemon=True).start()
    def run_tests(self,proxies):
        lines=['خلاصه آزمایش پراکسی','تعداد یکتا: {}'.format(len(proxies)),'']; good=[]
        for p in proxies:
            label='{}:{}'.format(p['host'],p['port'])
            if p['type']=='mtproto':
                try: lines.append('MTProto {} — فقط اتصال: موفق، RTT {:.0f} ms'.format(label,tcp_check(p)*1000))
                except Exception as e: lines.append('MTProto {} — فقط اتصال: ناموفق ({})'.format(label,e))
            else:
                try:
                    elapsed,size=socks_download(p,128*1024); speed=size/elapsed/1024
                    good.append((p,speed)); lines.append('SOCKS5 {} — غربال 128 KiB: {:.1f} KiB/s'.format(label,speed))
                except Exception as e: lines.append('SOCKS5 {} — دانلود ناموفق: {}'.format(label,e))
        finalists=sorted(good,key=lambda x:x[1],reverse=True)[:5]; ranked=[]
        if finalists: lines += ['', 'بازآزمایی 1 MiB برای حداکثر پنج SOCKS5 سریع‌تر:']
        for p,_ in finalists:
            label='{}:{}'.format(p['host'],p['port'])
            try:
                elapsed,size=socks_download(p,1024*1024,20); speed=size/elapsed/1024
                ranked.append((p,speed)); lines.append('{} — {:.1f} KiB/s'.format(label,speed))
            except Exception as e: lines.append('{} — بازآزمایی ناموفق: {}'.format(label,e))
        ranked.sort(key=lambda x:x[1],reverse=True)
        lines += ['', 'لینک‌های منتخب SOCKS5 بر اساس بازآزمایی:']
        lines += [p['link'] for p,_ in ranked] if ranked else ['مورد موفقی برای رتبه‌بندی نیست.']
        lines += ['', 'MTProto سرعت‌سنجی نشده؛ نتیجه فقط اتصال TCP و RTT است.']
        Clock.schedule_once(lambda dt:self.finish('\n'.join(lines)),0)
    def finish(self,text): self.status=text; self.busy=False
    def copy_results(self): Clipboard.copy(self.status); self.status += '\n\nنتایج به کلیپ‌بورد کپی شد.'
if __name__=='__main__': ProxyTesterApp().run()
