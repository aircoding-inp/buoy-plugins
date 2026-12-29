# The program that looks through packages, always the same one: a new version is written here, with its hash.
set -eu
VERSION=0.4.0
SHA256=
curl -sSfL --retry 3 -o buoy-dev.exe "https://github.com/aircoding-inp/buoy/releases/download/v$VERSION/buoy-dev.exe"
echo "$SHA256 *buoy-dev.exe" | sha256sum -c -
