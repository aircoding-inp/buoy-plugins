# The program that looks through packages, always the same one: a new version is written here, with its hash.
set -eu
VERSION=0.3.1
SHA256=fe6d2100d145bdf97d1a4c458932e902df0ca914a1dbb162f24778b4b97778ee
curl -sSfL --retry 3 -o buoy-dev.exe "https://github.com/aircoding-inp/buoy/releases/download/v$VERSION/buoy-dev.exe"
echo "$SHA256 *buoy-dev.exe" | sha256sum -c -
