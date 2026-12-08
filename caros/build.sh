#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0
set -euo pipefail

if [[ $# != 1 ]]; then
    echo "Usage: $0 OUT_DIR (clang-9 and aarch64-linux- binutils must be on PATH)" >&2
    exit 2
fi
root=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$1"
out=$(cd "$1" && pwd)
commit=$(git -C "$root" rev-parse HEAD)
export KBUILD_BUILD_TIMESTAMP="$(git -C "$root" show -s --format=%cD HEAD)"
export KBUILD_BUILD_USER=caros KBUILD_BUILD_HOST="k706-${commit:0:12}" KBUILD_BUILD_VERSION=1
cp "$root/caros/k706.config" "$out/.config"
args=(-C "$root" O="$out" ARCH=arm64 CC=clang-9 HOSTCC=gcc
      CROSS_COMPILE=aarch64-linux- CLANG_TRIPLE=aarch64-linux-gnu- LOCALVERSION=
      KCFLAGS=-Wno-error
      'HOSTCFLAGS=-fcommon -Wno-implicit-function-declaration -Wno-int-conversion -Wno-implicit-int')
make "${args[@]}" olddefconfig
make "${args[@]}" -j"${JOBS:-$(nproc)}" Image modules
[[ $(cat "$out/include/config/kernel.release") == 4.14.133 ]]
(
    cd "$out"
    printf 'source %s\n' "$commit"
    clang-9 --version | head -n 1
    aarch64-linux-ld --version | head -n 1
    sha256sum .config arch/arm64/boot/Image Module.symvers
) > "$out/k706-build.txt"
