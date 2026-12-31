#!/bin/bash
set -euo pipefail
arch=$(uname -m)
test "$arch" = "$1"
mkdir -p Rack.iconset
for n in 16 32 128 256 512; do
  sips -z "$n" "$n" Timecode-Rack.png --out "Rack.iconset/icon_${n}x${n}.png"
  sips -z "$((2*n))" "$((2*n))" Timecode-Rack.png --out "Rack.iconset/icon_${n}x${n}@2x.png"
done
iconutil -c icns Rack.iconset -o Timecode-Rack.icns
python -m PyInstaller --noconfirm macOS.spec
app="dist/Timecode Rack.app"
codesign --verify --deep --strict "$app"
lipo "$app/Contents/MacOS/Timecode Rack" -verify_arch "$arch"
test "$(plutil -extract CFBundleShortVersionString raw "$app/Contents/Info.plist")" = 0.5.0
QT_QPA_PLATFORM=offscreen "$app/Contents/MacOS/Timecode Rack" --smoke-test
mkdir -p image
ditto "$app" "image/Timecode Rack.app"
ln -s /Applications image/Applications
dmg="Timecode-Rack-0.5.0-macOS-$arch.dmg"
hdiutil create -volname "Timecode Rack" -srcfolder image -format UDZO "$dmg"
hdiutil verify "$dmg"
shasum -a 256 "$dmg" > "$dmg.sha256"
