[app]

# (str) Title of your application
title = 全球电台

# (str) Package name
package.name = worldradio

# (str) Package domain (needed for android/ios packaging)
package.domain = org.yanjize

# (str) Source code where the main.py live
source.dir = .

# (list) Source files to include (let empty to include all the files)
source.include_exts = py,png,jpg,kv,atlas,json,txt

# (list) List of inclusions using pattern matching
#source.include_patterns = assets/*,images/*.png

# (list) Source files to exclude (let empty to not exclude anything)
source.exclude_dirs = tests, bin, .git, __pycache__

# (str) Application versioning (method 1)
version = 1.0

# (list) Application requirements
# comma separated e.g. requirements = sqlite3,kivy
requirements = python3,kivy,requests,pyjnius,openssl,sqlite3

# (str) Custom source folders for requirements
#requirements.source.kivy = ../../kivy

# (list) Garden requirements
#garden_requirements =

# (str) Presplash of the application
#presplash.filename = %(source.dir)s/data/presplash.png

# (str) Icon of the application
#icon.filename = %(source.dir)s/data/icon.png

# (str) Supported orientation (one of landscape, portrait or all)
orientation = portrait

# (list) Permissions
android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,FOREGROUND_SERVICE,FOREGROUND_SERVICE_MEDIA_PLAYBACK,POST_NOTIFICATIONS,REQUEST_IGNORE_BATTERY_OPTIMIZATIONS,WAKE_LOCK

# (int) Target Android API, should be as high as possible.
android.api = 33

# (int) Minimum API required. Your application will not run on devices with Android API lower than this value.
android.minapi = 24

# (int) Android SDK version to use
#android.sdk = 33

# (str) Android NDK version to use
android.ndk = 25b
android.build_tools_version = 34.0.0
android.skip_update = True

# (bool) Use --private data storage (True) or --dir public storage (False)
#android.private_storage = True

# (str) Android NDK directory (if empty, it will be automatically downloaded.)
#android.ndk_path =

# (str) Android SDK directory (if empty, it will be automatically downloaded.)
#android.sdk_path =

# (str) ANT directory (if empty, it will be automatically downloaded.)
#android.ant_path =

# (bool) If True, then automatically accept SDK license
# agreements. This is intended for automation only. If set to False,
# the default, you will be shown the license when first running
# buildozer.
android.accept_sdk_license = True

# (list) Android entry point, default is ok for Kivy-based app
#android.entrypoint = org.kivy.android.PythonActivity

# (list) Android additional jars to add to the libs so that buildozer can compile
# OUYA specific jar file, needed to make an APK for OUYA consoles
#android.add_jars = foo.jar,bar.jar,path/to/more/*.jar

# (list) Android AAR archives to add
#android.add_aars =

# (list) Android Gradle dependencies to add
#android.gradle_dependencies =

# (bool) Enable AndroidX support. Enable when 'android.gradle_dependencies'
# contains an 'androidx' package, or any package from the Android
# support library.
android.enable_androidx = True

# (list) Android services to declare
android.services = Player:service.py:foreground

# (list) Android activity class to declare, by default PythonActivity
#android.activity_class_name = org.kivy.android.PythonActivity

# (list) Android architectures to build for, choices: armeabi-v7a, arm64-v8a, x86, x86_64
android.archs = arm64-v8a

# (bool) enables Android auto backup feature (Android API >=23)
android.allow_backup = True

# (str) The format used to package the app for release mode (aab or apk).
android.release_artifact = apk

# (bool) Whether or not to use the --window flag in SDL2
android.window = True

# (str) OUYA Console category. Should be one of GAME or APP
#android.ouya.category = APP

# (str) Filename of OUYA Console icon. It must be a 732x412 png image.
#android.ouya.icon.filename = %(source.dir)s/data/ouya_icon.png

# (dict) Android application meta-data to set (key=value format)
#android.meta_data =

# (list) Android logcat filters to use
#android.logcat_filters = *:S python:D

# (bool) Copy library instead of making a libpymodules.so
#android.copy_libs = 1

# (str) The Android AAB to use for release build
#android.aab =

# (str) Android app theme, default is ok for Kivy-based app
#android.apptheme = "@android:style/Theme.NoTitleBar"

# (str) Android app theme for launch screen
#android.launcher_theme =

# (str) Android app theme for launch screen (debug)
#android.launcher_theme_debug =

# (str) Android app theme for launch screen (release)
#android.launcher_theme_release =

# (list) Android resource directories to include
#android.add_resources =

# (list) Android resource files to include
#android.add_resource_files =

# (bool) Android usesCleartextTraffic
android.usesCleartextTraffic = True

# (bool) Android requestLegacyExternalStorage
#android.requestLegacyExternalStorage = True

#
# Python for android (p4a) specific
#

# (str) python-for-android branch to use, if not master, useful to test
# not yet merged features.
#p4a.branch = master

# (str) OUYA Console category. Should be one of GAME or APP
#p4a.ouya_category = APP

# (int) port number to use for p4a communication
#p4a.port =

# (str) bootstrap to use for android builds
p4a.bootstrap = sdl2

# (list) extra command line arguments to pass to p4a
#p4a.extra_args =

#
# iOS specific
#

# (str) Path to a custom kivy-ios folder
#ios.kivy_ios_dir = ../kivy-ios
#ios.ios_deploy_dir = ../ios-deploy
#ios.codesign.allowed = false


[buildozer]

# (int) Log level (0 = error only, 1 = info, 2 = debug (with command output))
log_level = 2

# (int) Display warning if buildozer is run as root (0 = False, 1 = True)
warn_on_root = 1

# (str) Path to build artifact storage, absolute or relative to spec file
#build_dir = ./.buildozer

# (str) Path to build output (i.e. .apk, .aab, .ipa) storage
#bin_dir = ./bin
