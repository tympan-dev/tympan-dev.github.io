#!/bin/sh
# Installs Frisket, a formally verified document & slide typesetter for agents, from a GitHub release.
#
#   curl -fsSL https://tympan-dev.github.io/install-frisket.sh | sh
#   curl -fsSL https://tympan-dev.github.io/install-frisket.sh | sh -s -- --version 0.9.0
#
# Downloads the static musl archive and its SHA-256, checks one against the other, and only then
# writes one file, ~/.local/bin/frisket. No root, no network at runtime, no shell startup edits.
# To remove Frisket, delete that file. Linux x86_64 (WSL2 included); needs curl, tar, gzip, sha256sum.
#
#   --version X.Y.Z    that release instead of the latest (or FRISKET_VERSION=X.Y.Z)
#   FRISKET_BIN        the directory to install into (default ~/.local/bin)
#   FRISKET_BASE_URL   another host of the releases (a mirror, or a test server)
#
# Everything runs from main, called on the last line, so a script cut short in transit runs nothing.
set -eu

die() {
    echo "install-frisket.sh: $*" >&2
    exit 1
}

fetch() {
    case $1 in
        https://*) curl --proto '=https' --proto-redir '=https' -fsSL --retry 2 -o "$2" "$1" ;;
        *) curl -fsSL --retry 2 -o "$2" "$1" ;;
    esac
}

main() {
    base=${FRISKET_BASE_URL:-https://github.com/tympan-dev/frisket}
    version=${FRISKET_VERSION:-}
    while [ $# -gt 0 ]; do
        case $1 in
            --version)
                [ $# -ge 2 ] || die '--version needs a value, such as 0.9.0'
                version=$2
                shift 2
                ;;
            --help | -h)
                echo 'usage: install-frisket.sh [--version X.Y.Z]; FRISKET_BIN chooses the directory'
                exit 0
                ;;
            *) die "unknown argument: $1" ;;
        esac
    done

    system="$(uname -s) $(uname -m)"
    [ "$system" = 'Linux x86_64' ] ||
        die "Frisket runs on Linux x86_64 only, and this is $system. Nothing was installed."
    for tool in curl tar gzip sha256sum mktemp; do
        command -v "$tool" >/dev/null 2>&1 || die "$tool is needed and was not found. Nothing was installed."
    done
    if [ -z "${FRISKET_BIN:-}" ] && [ -z "${HOME:-}" ]; then
        die 'HOME is not set: set FRISKET_BIN to the directory to install into.'
    fi
    dest=${FRISKET_BIN:-$HOME/.local/bin}

    work=$(mktemp -d) || die 'cannot create a temporary directory'
    staged=
    trap 'rm -rf "$work"; [ -z "$staged" ] || rm -f "$staged"' EXIT
    trap 'exit 130' INT TERM

    if [ -z "$version" ]; then
        latest=$(curl -fsSL --retry 2 -o /dev/null -w '%{url_effective}' "$base/releases/latest") ||
            die "cannot reach $base/releases/latest to find the latest release. Nothing was installed."
        case $latest in
            */tag/v*) version=${latest##*/tag/v} ;;
            *) die "found no release at $base/releases/latest. Nothing was installed." ;;
        esac
    fi
    version=${version#v}
    case $version in
        '' | *[!0-9a-z.-]* | [!0-9]* | *..*) die "not a version: $version" ;;
    esac

    name=frisket-$version-x86_64-unknown-linux-musl
    url=$base/releases/download/v$version
    fetch "$url/$name.tar.gz.sha256" "$work/sum" ||
        die "cannot download $url/$name.tar.gz.sha256 (no network, or no release $version). Nothing was installed."
    fetch "$url/$name.tar.gz" "$work/$name.tar.gz" ||
        die "cannot download $url/$name.tar.gz. Nothing was installed."

    expected=
    read -r expected _ <"$work/sum" || true
    actual=$(sha256sum "$work/$name.tar.gz")
    actual=${actual%% *}
    case $expected in
        *[!0-9a-f]*) expected= ;;
    esac
    [ "${#expected}" -eq 64 ] || die "$name.tar.gz.sha256 holds no SHA-256. Nothing was installed."
    [ "$actual" = "$expected" ] ||
        die "checksum mismatch: $name.tar.gz is not the file its .sha256 describes (expected $expected, got $actual). Nothing was installed."

    tar -xzf "$work/$name.tar.gz" -C "$work" "$name/frisket" ||
        die "$name.tar.gz cannot be unpacked. Nothing was installed."
    mkdir -p "$dest" || die "cannot create $dest. Nothing was installed."
    staged=$(mktemp "$dest/.frisket.XXXXXX") || die "cannot write in $dest. Nothing was installed."
    cp "$work/$name/frisket" "$staged"
    chmod 755 "$staged"
    reported=$("$staged" --version) || die "the downloaded frisket does not run here. Nothing was installed."
    case $reported in
        "frisket $version" | "frisket $version "*) ;;
        *) die "the archive for $version holds '$reported'. Nothing was installed." ;;
    esac
    [ ! -d "$dest/frisket" ] || die "$dest/frisket is a directory. Nothing was installed."
    mv -f "$staged" "$dest/frisket" || die "cannot write $dest/frisket. Nothing was installed."
    staged=

    echo "installed $reported to $dest/frisket"
    echo "to remove it: rm $dest/frisket"
    case :${PATH:-}: in
        *:"$dest":*) echo 'start with: frisket guide' ;;
        *) echo "note: $dest is not on PATH; start with: $dest/frisket guide" ;;
    esac
}

main "$@"
