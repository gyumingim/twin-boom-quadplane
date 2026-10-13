set -e
cd "$(dirname "$0")"
SDK=$HOME/android-sdk; ZIPS=/mnt/c/Users/a3162/AppData/Local/Temp/claude/c--Users-a3162-Desktop----/27548596-eef5-4a58-bd39-e92ba44d822c/scratchpad/android/sdk; mkdir -p $SDK
[ -f $SDK/android-35/android.jar ] || (cd $SDK && cp $ZIPS/platform-35_r02.zip . && python3 -c "import zipfile;zipfile.ZipFile('platform-35_r02.zip').extractall('.')")
[ -f $SDK/android-15/d8 ] || (cd $SDK && cp $ZIPS/build-tools_r35_linux.zip . && python3 -c "
import zipfile,os
z=zipfile.ZipFile('build-tools_r35_linux.zip')
for i in z.infolist():
    z.extract(i,'.'); m=i.external_attr>>16
    if m: os.chmod(i.filename,m)")
JAR=$SDK/android-35/android.jar; BT=$SDK/android-15
rm -rf build; mkdir -p build/classes
javac -source 8 -target 8 -classpath $JAR -d build/classes $(find src -name '*.java')
$BT/d8 --lib $JAR --min-api 28 --output build $(find build/classes -name '*.class')
$BT/aapt package -f -M AndroidManifest.xml -I $JAR -F build/unsigned.apk
NDK=$HOME/android-ndk-r27c
[ -d $NDK ] || (cd $HOME && unzip -q $ZIPS/android-ndk-r27c-linux.zip)
mkdir -p build/lib/arm64-v8a
$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android28-clang -O2 -shared -fPIC -Wl,-z,max-page-size=16384 -o build/lib/arm64-v8a/libimunative.so jni/imunative.c -landroid -llog -laaudio
(cd build && zip -q unsigned.apk classes.dex lib/arm64-v8a/libimunative.so)
$BT/zipalign -f 4 build/unsigned.apk build/aligned.apk
[ -f ./imurate.keystore ] || keytool -genkeypair -keystore ./imurate.keystore -storepass android -keypass android -alias debug -keyalg RSA -validity 3650 -dname CN=IMURate
$BT/apksigner sign --ks ./imurate.keystore --ks-pass pass:android --out build/imurate.apk build/aligned.apk
ls -la build/imurate.apk
