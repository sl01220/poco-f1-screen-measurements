#!/usr/bin/env bash
# Notch calibration tool APK (separate from the Optic app). Output: build/notchcal.apk
set -euo pipefail
T="$(cd "$(dirname "$0")" && pwd)"; B="$T/build"
BT="${BUILD_TOOLS:?set BUILD_TOOLS to an Android build-tools dir}"; PLAT="${ANDROID_JAR:?set ANDROID_JAR to platforms/android-35/android.jar}"
KS="${KEYSTORE:-$HOME/.android/debug.keystore}"
rm -rf "$B"; mkdir -p "$B/classes"
javac --release 8 -nowarn -cp "$PLAT" -d "$B/classes" "$T"/java/com/optic/notchcal/*.java
"$BT/d8" --release --min-api 29 --lib "$PLAT" --output "$B" $(find "$B/classes" -name '*.class')
"$BT/aapt2" link -o "$B/base.apk" -I "$PLAT" --manifest "$T/AndroidManifest.xml" --min-sdk-version 29 --target-sdk-version 35 --version-code 1 --version-name 1.0
cp "$B/base.apk" "$B/unsigned.apk"; ( cd "$B" && zip -q -X unsigned.apk classes.dex )
"$BT/zipalign" -f -p 4 "$B/unsigned.apk" "$B/aligned.apk"
"$BT/apksigner" sign --ks "$KS" --ks-pass pass:android --key-pass pass:android --out "$B/notchcal.apk" "$B/aligned.apk"
echo "BUILT $B/notchcal.apk"
