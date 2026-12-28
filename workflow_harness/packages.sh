#!/usr/bin/env bash
# packages.sh FOLDER PACKAGE...: gets packages of Ubuntu onto one of GitHub's computers. Their server now and then doesn't answer for minutes. So each try has an end, and the next one asks another server.
# What came is kept in FOLDER, which actions/cache carries to the next run on the same system. With it no server is needed at all.
set -u
kept=$1
shift
lists=${APT_LISTS:-/var/lib/apt/lists}
archives=${APT_ARCHIVES:-/var/cache/apt/archives}
servers=${APT_MIRRORS:-/etc/apt/apt-mirrors.txt}
patient=(-o Acquire::Retries=2 -o Acquire::http::Timeout=30)

if ls "$kept"/archives/*.deb > /dev/null 2>&1; then
  sudo cp -r "$kept/lists/." "$lists/"
  sudo cp "$kept"/archives/*.deb "$archives/"
  if sudo timeout 300 apt-get install -qy --no-install-recommends --no-download "$@"; then
    echo "Installed from what an earlier run had kept. No server was asked"
    exit 0
  fi
  echo "What was kept doesn't fit this system. The server is asked"
  sudo dpkg --configure -a || true
fi
for try in 1 2 3; do
  if sudo timeout 120 apt-get update -q "${patient[@]}" && sudo timeout 300 apt-get install -qy --no-install-recommends "${patient[@]}" "$@"; then
    mkdir -p "$kept/lists" "$kept/archives"
    cp "$archives"/*.deb "$kept/archives/" || true
    sudo cp -r "$lists/." "$kept/lists/"
    sudo rm -rf "$kept/lists/partial" "$kept/lists/lock"
    sudo chown -R "$(id -u)" "$kept"
    exit 0
  fi
  echo "No answer from the package server, try $try of 3"
  sudo dpkg --configure -a || true
  if [ "$(grep -c . "$servers" 2>/dev/null || true)" -gt 1 ] 2>/dev/null; then sudo sed -i 1d "$servers"; fi # the next one of GitHub's list. What is here already isn't fetched again
  sleep "${APT_PAUSE:-15}"
done
echo "::error title=Packages::Failed to fetch the packages of Ubuntu three times: $*"
exit 1
