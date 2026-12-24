# Maintainer: local build
pkgname=simple-live-desktop
_pkgname=simple_live_desktop
pkgver=1.1.0
_upstream_tag=1.1.0
pkgrel=1
pkgdesc="使用 Rust 和 GPUI 开发的 Simple Live 桌面直播客户端"
arch=('aarch64' 'x86_64')
url="https://github.com/xiaoyaocz/simple_live_desktop"
license=('GPL-3.0-only')
depends=(
  'ca-certificates'
  'fontconfig'
  'freetype2'
  'gcc-libs'
  'glibc'
  'hicolor-icon-theme'
  'libglvnd'
  'libpulse'
  'libva'
  'libxcb'
  'libxkbcommon'
  'libxkbcommon-x11'
  'openssl'
  'vulkan-icd-loader'
  'wayland'
)
makedepends=(
  'clang'
  'ffnvcodec-headers'
  'llvm'
  'nasm'
  'patchelf'
  'pkgconf'
  'rust'
)
optdepends=(
  'libsecret: secret-tool 管理 WebDAV 与登录凭据'
  'noto-fonts-cjk: 中文界面字体'
  'xdg-desktop-portal: 文件选择等桌面集成'
  'xdg-utils: 打开外部链接'
)
source=(
  "$_pkgname-$pkgver.tar.gz::$url/archive/refs/tags/$_upstream_tag.tar.gz"
  "ffmpeg-linux-source.tar.gz::$url/releases/download/$_upstream_tag/ffmpeg-linux-source.tar.gz"
)
sha256sums=(
  '328a696395064da015162a577e3071cdd77525db189670ed757df0ed58b70f9d'
  'a6bee51a50591e82561efd448282d839ae0cc6206cede770ab1b1ebd79f0682e'
)

_ffmpeg_libs=(
  libavformat.so.62
  libavcodec.so.62
  libavutil.so.60
  libswresample.so.6
  libswscale.so.9
)

prepare() {
  cd "$srcdir/$_pkgname-$pkgver"
}

build() {
  local ffmpeg_prefix="$srcdir/ffmpeg-prefix"
  local ffmpeg_build="$srcdir/ffmpeg-build"

  # 构建与上游 tools/build-ffmpeg-linux.sh 相同配置的私有 FFmpeg 共享库。
  mkdir -p "$ffmpeg_build"
  tar -xzf "$srcdir/ffmpeg-linux-source.tar.gz" --strip-components 1 -C "$ffmpeg_build"
  (
    cd "$ffmpeg_build"
    ./configure \
      --prefix="$ffmpeg_prefix" \
      --enable-shared --disable-static \
      --disable-debug --disable-doc --disable-programs --disable-autodetect \
      --disable-everything --disable-gpl --disable-nonfree --disable-network \
      --disable-avdevice --disable-avfilter --enable-swscale --enable-swresample \
      --enable-avutil --enable-avformat --enable-avcodec --enable-pthreads \
      --enable-vaapi --enable-ffnvcodec --enable-nvdec \
      --enable-hwaccel=h264_nvdec,hevc_nvdec,h264_vaapi,hevc_vaapi \
      --enable-decoder=h264,hevc,aac --enable-parser=h264,hevc,aac,aac_latm \
      --enable-demuxer=flv,mov,matroska,mpegts --enable-protocol=file
    # 避免把构建机的 SDK 绝对路径写入共享库。
    sed -E 's|^(#define FFMPEG_CONFIGURATION ")--prefix=.* --enable-shared |\1--enable-shared |' config.h > config.h.tmp
    mv config.h.tmp config.h
    make -j"$(nproc)"
    make install
  )

  cd "$srcdir/$_pkgname-$pkgver"
  export FFMPEG_DIR="$ffmpeg_prefix"
  export LIBCLANG_PATH="$(llvm-config --libdir)"
  export LD_LIBRARY_PATH="$ffmpeg_prefix/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
  cargo build --locked --release -p simple_live_desktop
}

package() {
  local appdir="$pkgdir/usr/lib/$pkgname"
  local srcdir_src="$srcdir/$_pkgname-$pkgver"

  install -d "$appdir/lib" "$pkgdir/usr/bin" \
    "$pkgdir/usr/share/applications" \
    "$pkgdir/usr/share/pixmaps" \
    "$pkgdir/usr/share/icons/hicolor/64x64/apps" \
    "$pkgdir/usr/share/icons/hicolor/scalable/apps" \
    "$pkgdir/usr/share/licenses/$pkgname/ffmpeg" \
    "$pkgdir/usr/share/doc/$pkgname"

  install -Dm755 "$srcdir_src/target/release/simple_live_desktop" "$appdir/simple_live_desktop"
  patchelf --set-rpath '$ORIGIN/lib' "$appdir/simple_live_desktop"

  local lib
  for lib in "${_ffmpeg_libs[@]}"; do
    install -m644 "$srcdir/ffmpeg-prefix/lib/$lib" "$appdir/lib/$lib"
    patchelf --set-rpath '$ORIGIN' "$appdir/lib/$lib"
  done

  ln -s "../lib/$pkgname/simple_live_desktop" "$pkgdir/usr/bin/simple_live_desktop"

  install -Dm644 "$srcdir_src/tools/package/simple_live_desktop.desktop" \
    "$pkgdir/usr/share/applications/simple_live_desktop.desktop"
  install -Dm644 "$srcdir_src/crates/player-ui/assets/simple_live_desktop.png" \
    "$pkgdir/usr/share/pixmaps/simple_live_desktop.png"
  install -Dm644 "$srcdir_src/crates/simple_live_fluent/src/simple_live_desktop.png" \
    "$pkgdir/usr/share/icons/hicolor/64x64/apps/simple_live_desktop.png"
  install -Dm644 "$srcdir_src/crates/player-ui/assets/simple_live_desktop.svg" \
    "$pkgdir/usr/share/icons/hicolor/scalable/apps/simple_live_desktop.svg"

  install -Dm644 "$srcdir_src/LICENSE" "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
  install -Dm644 "$srcdir_src/THIRD_PARTY_NOTICES.md" \
    "$pkgdir/usr/share/licenses/$pkgname/THIRD_PARTY_NOTICES.md"
  install -m644 "$srcdir/ffmpeg-build/COPYING.LGPLv2.1" \
    "$srcdir/ffmpeg-build/LICENSE.md" "$pkgdir/usr/share/licenses/$pkgname/ffmpeg/"
  cat > "$pkgdir/usr/share/licenses/$pkgname/ffmpeg/SOURCE.txt" <<EOF
Simple Live 动态链接 FFmpeg，许可见 COPYING.LGPLv2.1。
上游源码 $url/releases/download/$_upstream_tag/ffmpeg-linux-source.tar.gz
SHA-256 ${sha256sums[1]}
构建参数见 PKGBUILD 的 build()，与上游 tools/build-ffmpeg-linux.sh 一致。
EOF
  [[ -f /usr/share/licenses/ffnvcodec-headers/LICENSE ]] &&
    install -m644 /usr/share/licenses/ffnvcodec-headers/LICENSE \
      "$pkgdir/usr/share/licenses/$pkgname/ffmpeg/ffnvcodec-headers-LICENSE" || true
  [[ -f /usr/share/licenses/libva/COPYING ]] &&
    install -m644 /usr/share/licenses/libva/COPYING \
      "$pkgdir/usr/share/licenses/$pkgname/ffmpeg/libva-COPYING" || true

  install -Dm644 "$srcdir_src/tools/package/README-linux.md" "$pkgdir/usr/share/doc/$pkgname/README-linux.md"
  install -Dm644 "$srcdir_src/tools/build-ffmpeg-linux.sh" "$pkgdir/usr/share/doc/$pkgname/build-ffmpeg-linux.sh"
}
