#!/usr/bin/env bash
set -e

ANDROID_HOME="${ANDROID_HOME:-$HOME/android-sdk}"
if ! command -v javac >/dev/null 2>&1 && [ -x "$ANDROID_HOME/jdk/bin/javac" ]; then
  export JAVA_HOME="$ANDROID_HOME/jdk"
  export PATH="$JAVA_HOME/bin:$PATH"
fi
BUILD_TOOLS="$ANDROID_HOME/build-tools/35.0.0"
ANDROID_JAR="$ANDROID_HOME/platforms/android-15/android.jar"

SRC_DIR="app/src/main"
BUILD_DIR="build"
GEN_DIR="$BUILD_DIR/gen"
OBJ_DIR="$BUILD_DIR/obj"
RES_ZIP="$BUILD_DIR/res.zip"
UNSIGNED_APK="$BUILD_DIR/unsigned.apk"
ALIGNED_APK="$BUILD_DIR/aligned.apk"
FINAL_APK="$BUILD_DIR/HondaAppCenter_A1.apk"
KEYSTORE="$BUILD_DIR/debug.keystore"

echo "==> 1. Rydder gammel build-mappe..."
rm -rf "$GEN_DIR" "$OBJ_DIR" "$RES_ZIP" "$UNSIGNED_APK" "$ALIGNED_APK" "$FINAL_APK"
mkdir -p "$GEN_DIR" "$OBJ_DIR"

echo "==> 2. Kompilerer ressourcer (aapt2)..."
"$BUILD_TOOLS/aapt2" compile --dir "$SRC_DIR/res" -o "$RES_ZIP"
"$BUILD_TOOLS/aapt2" link \
  -I "$ANDROID_JAR" \
  --manifest "$SRC_DIR/AndroidManifest.xml" \
  --java "$GEN_DIR" \
  --min-sdk-version 15 \
  --target-sdk-version 15 \
  -o "$UNSIGNED_APK" \
  "$RES_ZIP"

echo "==> 3. Kompilerer Java-kode (javac)..."
find "$SRC_DIR/java/dk/hrv/udpinfo" "$GEN_DIR" -name "*.java" > "$BUILD_DIR/sources.txt"
javac -g:none -source 1.8 -target 1.8 \
  -cp "$ANDROID_JAR" \
  -d "$OBJ_DIR" \
  @"$BUILD_DIR/sources.txt"

echo "==> 4. Konverterer til Dalvik-bytecode (d8 til API 15)..."
"$BUILD_TOOLS/d8" \
  --min-api 15 \
  --lib "$ANDROID_JAR" \
  --output "$BUILD_DIR" \
  $(find "$OBJ_DIR" -name "*.class")

echo "==> 5. Pakker classes.dex ind i APK..."
zip -j "$UNSIGNED_APK" "$BUILD_DIR/classes.dex"

echo "==> 6. Zipalign..."
"$BUILD_TOOLS/zipalign" -f 4 "$UNSIGNED_APK" "$ALIGNED_APK"

if [ ! -f "$KEYSTORE" ]; then
  echo "==> 7. Opretter lokal signeringsnøgle (første gang)..."
  keytool -genkeypair -v \
    -keystore "$KEYSTORE" \
    -storepass android -keypass android \
    -alias hrvdash \
    -keyalg RSA -keysize 2048 -validity 10000 \
    -dname "CN=HRV Dash, OU=DIY, O=Local, L=DK, S=DK, C=DK"
fi

echo "==> 8. Signerer APK med V1-signatur til Android 4.0.4..."
"$BUILD_TOOLS/apksigner" sign \
  --ks "$KEYSTORE" \
  --ks-key-alias hrvdash \
  --ks-pass pass:android \
  --key-pass pass:android \
  --v1-signing-enabled true \
  --v2-signing-enabled false \
  --out "$FINAL_APK" \
  "$ALIGNED_APK"

echo ""
echo "SUCCES! Din APK er klar her:"
echo "  $(pwd)/$FINAL_APK"
