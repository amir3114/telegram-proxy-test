[app]
title = Proxy Tester
package.name = proxytester
package.domain = org.example
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 1.0
requirements = python3,kivy,requests, PySocks
orientation = portrait
fullscreen = 0
android.permissions = INTERNET
android.api = 33
android.sdk = 33
android.ndk = 25b
android.accept_sdk_license = True
android.minapi = 21
android.archs = arm64-v8a, armeabi-v7a

[buildozer]
log_level = 2
warn_on_root = 1
