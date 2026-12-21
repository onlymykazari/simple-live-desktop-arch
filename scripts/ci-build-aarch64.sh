#!/usr/bin/env bash
# Build the package inside an Arch Linux ARM aarch64 rootfs (for GitHub Actions).
set -euo pipefail

REPO_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
RUNNER_TEMP=${RUNNER_TEMP:-/tmp}
ROOTFS_TARBALL="$RUNNER_TEMP/ArchLinuxARM-aarch64-latest.tar.gz"
ROOTFS="$RUNNER_TEMP/archlinuxarm-rootfs"
DIST="$REPO_ROOT/dist"

as_root() {
  if [[ ${EUID} -eq 0 ]]; then
    "$@"
  else
    sudo "$@"
  fi
}

# Dependencies are read from PKGBUILD so the workflow stays in sync.
mapfile -t DEPS < <(
  bash -c 'source "$1"; printf "%s\n" "${depends[@]}" "${makedepends[@]}"' _ "$REPO_ROOT/PKGBUILD" |
    sort -u
)

if [[ ! -f "$ROOTFS_TARBALL" ]]; then
  echo "Downloading Arch Linux ARM aarch64 rootfs..."
  curl -fL --retry 3 --connect-timeout 30 --retry-delay 5 \
    -o "$ROOTFS_TARBALL" \
    http://os.archlinuxarm.org/os/ArchLinuxARM-aarch64-latest.tar.gz
fi

as_root rm -rf "$ROOTFS"
mkdir -p "$ROOTFS"
echo "Extracting rootfs..."
as_root tar -xzf "$ROOTFS_TARBALL" -C "$ROOTFS" --numeric-owner
mkdir -p "$ROOTFS/proc" "$ROOTFS/sys" "$ROOTFS/dev" "$ROOTFS/etc"
as_root rm -f "$ROOTFS/etc/resolv.conf"
as_root cp /etc/resolv.conf "$ROOTFS/etc/resolv.conf"
# Pacman 7 在 chroot 中无法正确探测 cachedir 挂载点，关闭磁盘空间预检查。
as_root sed -i 's/^CheckSpace/#CheckSpace/' "$ROOTFS/etc/pacman.conf"

cleanup() {
  as_root umount "$ROOTFS/dev" 2>/dev/null || true
  as_root umount "$ROOTFS/sys" 2>/dev/null || true
  as_root umount "$ROOTFS/proc" 2>/dev/null || true
}
trap cleanup EXIT

as_root mount --bind /proc "$ROOTFS/proc"
as_root mount --bind /sys "$ROOTFS/sys"
as_root mount --bind /dev "$ROOTFS/dev"

as_root mkdir -p "$ROOTFS/home/builder/repo"
tar -C "$REPO_ROOT" \
  --exclude=.git --exclude=dist --exclude=src --exclude=pkg \
  --exclude='*.pkg.tar.*' --exclude='*.tar.gz' \
  -cf - . | as_root tar -xf - -C "$ROOTFS/home/builder/repo"

echo "Installing base-devel and package dependencies in chroot..."
as_root chroot "$ROOTFS" /usr/bin/bash -ceu '
  pacman-key --init
  pacman-key --populate archlinuxarm
  pacman -Syu --noconfirm --needed --ignore 'linux-aarch64,linux-firmware*'
  pacman -S --noconfirm --needed base-devel curl gnupg "$@"
  if ! id -u builder >/dev/null 2>&1; then
    useradd -m builder
  fi
' _ "${DEPS[@]}"

uid=$(as_root chroot "$ROOTFS" id -u builder)
gid=$(as_root chroot "$ROOTFS" id -g builder)
as_root chown -R "$uid:$gid" "$ROOTFS/home/builder"

echo "Building package as builder..."
as_root chroot --userspec="$uid:$gid" "$ROOTFS" /usr/bin/env \
  HOME=/home/builder USER=builder \
  PATH=/usr/local/sbin:/usr/local/bin:/usr/bin:/bin \
  /usr/bin/bash -ceu '
    cd /home/builder/repo
    makepkg -f --noconfirm
  '

rm -rf "$DIST"
mkdir -p "$DIST"
as_root find "$ROOTFS/home/builder/repo" -maxdepth 1 -type f -name '*.pkg.tar.*' \
  -exec cp -t "$DIST" {} +
as_root chown -R "$(id -u):$(id -g)" "$DIST"

if ! compgen -G "$DIST/*.pkg.tar.*" >/dev/null; then
  echo "未生成安装包" >&2
  exit 1
fi
(cd "$DIST" && sha256sum *.pkg.tar.* > SHA256SUMS)
echo "构建完成:"
ls -lh "$DIST"
