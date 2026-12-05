[app]

# (string) Title of your application
title = Telegram Proxy Tester

# (string) Package name
package.name = proxytester

# (string) Package domain (needed for android packaging)
package.domain = org.example

# (str) Source code where the main.py lives
source.dir = .

# (list) List of inclusions using pattern matching
source.include_exts = py,png,jpg,kv,atlas,json,ttf

# (string) Application versioning
version = 1.0.0

# (list) Application requirements
# comma separated e.g. requirements = sqlite3,kivy
requirements = python3,kivy,requests,PySocks

# (list) Supported orientations
# Valid options are: landscape, portrait, portrait-reverse, landscape-reverse
orientation = portrait

# (int) 0 to disable fullscreen, 1 to enable
fullscreen = 0

# (list) Permissions
android.permissions = INTERNET

# (int) Target Android API, should be as high as possible.
android.api = 33

# (int) Minimum API your APK will support.
android.minapi = 21

# (int) Android SDK version to use
android.sdk = 33

# (str) Android NDK version to use
android.ndk = 25b

# (bool) Automatically accept SDK licenses
android.accept_sdk_license = True

# (list) The Android architectures to build for
android.archs = arm64-v8a

[buildozer]

# (int) Log level (0 = error only, 1 = info, 2 = debug with command output)
log_level = 2

# (int) Display warning if buildozer is run as root (0 = False, 1 = True)
warn_on_root = 1
