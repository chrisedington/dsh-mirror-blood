#!/bin/sh
# Installs dsh-mirror-blood from its GitHub releases:
#
#   curl -fsSL https://github.com/chrisedington/dsh-mirror-blood/raw/main/install.sh | sh
#
# VERSION=v0.2.0 picks a release, and BIN=/some/folder says where it goes (~/.local/bin).
# The whole script is one function, so a download that breaks off half-way runs nothing.
set -eu

fail() {
  echo "install: $1" >&2
  exit 1
}

# GitHub's link to the latest release can fail for a moment after a new one, so try again.
download() {
  curl -fsSL --retry 5 --retry-delay 2 --retry-all-errors "$1" -o "$2" 2> /dev/null || fail "couldn't download $1. Please try again in a minute."
}

main() {
  case "$(uname -s)-$(uname -m)" in
    Darwin-arm64) platform=macos-arm64 ;;
    Linux-x86_64) platform=linux-x64 ;;
    Linux-aarch64 | Linux-arm64) platform=linux-arm64 ;;
    *) fail "there is no build for $(uname -s) on $(uname -m). See 'Build it yourself' in the README." ;;
  esac
  bin=${BIN:-$HOME/.local/bin}
  releases=https://github.com/chrisedington/dsh-mirror-blood/releases
  from=$releases/latest/download
  [ -z "${VERSION:-}" ] || from=$releases/download/$VERSION
  file=dsh-mirror-blood-$platform.tar.gz

  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
  download "$from/$file" "$work/$file"
  download "$from/SHA256SUMS" "$work/SHA256SUMS"
  cd "$work"
  grep " $file\$" SHA256SUMS > sum || fail "the checksums don't list $file"
  if command -v sha256sum > /dev/null; then sha256sum -c sum; else shasum -a 256 -c sum; fi > /dev/null || fail "$file is damaged"
  tar -xzf "$file"
  ./dsh-mirror-blood --version > /dev/null || fail "the program doesn't run here. On Linux it needs glibc 2.36 or newer."
  mkdir -p "$bin"
  # Moving it into place leaves a mirror that is running alone.
  cp dsh-mirror-blood "$bin/.dsh-mirror-blood.new"
  mv "$bin/.dsh-mirror-blood.new" "$bin/dsh-mirror-blood"

  echo "Installed dsh-mirror-blood $("$bin/dsh-mirror-blood" --version) in $bin"
  case ":$PATH:" in
    *":$bin:"*) echo "Start it in your project's folder: dsh-mirror-blood" ;;
    *) echo "That folder isn't in your PATH yet. Add it, or start $bin/dsh-mirror-blood" ;;
  esac
  command -v npx > /dev/null || echo "To start DSH for you, it also needs Node.js: https://nodejs.org"
}

main
