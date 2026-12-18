[app]
title = BT下载器
package.name = btdownloader
package.domain = org.yanjize
source.dir = .
source.include_exts = py
version = 1.0
requirements = python3,kivy==2.3.0,requests,urllib3,idna,chardet,charset-normalizer,certifi,pyjnius,android
orientation = portrait
services = Aria2:service.py:foreground:sticky
fullscreen = 0
android.permissions = INTERNET,FOREGROUND_SERVICE,POST_NOTIFICATIONS,REQUEST_IGNORE_BATTERY_OPTIMIZATIONS,RECEIVE_BOOT_COMPLETED,WAKE_LOCK,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,CHANGE_WIFI_MULTICAST_STATE
android.api = 33
android.minapi = 24
android.archs = arm64-v8a
android.add_libs_arm64_v8a = libs/arm64-v8a/*.so
android.accept_sdk_license = True
android.allow_backup = True
android.extra_manifest_application_arguments = manifest_extra.xml
android.manifest.intent_filters = intent_filters.xml
android.manifest.launch_mode = singleTask
p4a.branch = v2024.01.21

[buildozer]
log_level = 2
warn_on_root = 1
