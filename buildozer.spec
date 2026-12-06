[app]
title = Telegram Proxy Tester
package.name = proxytester
package.domain = org.proxytester.app
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,json

version = 1.0.0
requirements = python3,kivy,requests,PySocks,urllib3,charset_normalizer,idna,arabic-reshaper,python-bidi==0.4.2

orientation = portrait

android.permissions = INTERNET
android.api = 33
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a
android.accept_sdk_license = True
