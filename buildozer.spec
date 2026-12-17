[app]
title = 磁力搜索
package.name = magnetsearch
package.domain = org.yanjize
source.dir = .
source.include_exts = py
version = 1.0
requirements = python3,kivy==2.3.0,requests,urllib3,idna,chardet,charset-normalizer,certifi,pysocks,pyjnius,android
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,ACCESS_NETWORK_STATE
android.api = 33
android.minapi = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = True
android.extra_manifest_application_arguments = manifest_extra.xml
p4a.branch = v2024.01.21

[buildozer]
log_level = 2
warn_on_root = 1
