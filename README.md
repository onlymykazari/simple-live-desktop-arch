# simple-live-desktop (Arch Linux PKGBUILD)

[Simple Live 桌面版](https://github.com/xiaoyaocz/simple_live_desktop) 的 Arch Linux 打包仓库，
主要面向 **Arch Linux ARM / Omarchy aarch64**（同时保留 x86_64 构建能力）。

上游目前只发布 Linux x86_64 的 deb / tar.gz，本仓库从源码构建：

- 使用上游对应 release 固定版本的 FFmpeg 源码（`ffmpeg-linux-source.tar.gz`）构建私有共享库，
  配置与上游 `tools/build-ffmpeg-linux.sh` 一致（VA-API、NVDEC、swscale、LGPL）。
- 使用系统 Rust 与归档里的 `Cargo.lock` 编译 `simple_live_desktop`。
- 安装到 `/usr/lib/simple-live-desktop`（含私有 `lib/`），创建 `/usr/bin/simple_live_desktop`，
  并安装桌面入口、SVG/PNG 图标和许可文件。

## 本地使用 yay 安装/重建

```sh
git clone https://github.com/onlymykazari/simple-live-desktop-arch.git
cd simple-live-desktop-arch
yay -Bi .
```

只构建不安装：

```sh
makepkg -f
```

生成的包位于当前目录（或 `dist/` 由 CI 生成）。安装后命令为 `simple_live_desktop`，
应用菜单中显示为 **Simple Live**，默认数据目录为 `~/.local/share/simple_live_desktop`。

## 自动跟版

`.github/workflows/update.yml` 每天定时（也可在 Actions 页面手动触发）执行
`scripts/update-upstream.py`：

1. 通过 GitHub API 查询 `xiaoyaocz/simple_live_desktop` 最新 Release；
2. 对比 `PKGBUILD` 里的 `pkgver`，如发现新版本则下载对应源码归档与 FFmpeg 源码归档；
3. 计算 SHA-256，更新 `PKGBUILD`（`pkgver`、`_upstream_tag`、`pkgrel`、`sha256sums`）与 `.SRCINFO`；
4. 提交并推送变更，然后通过 `workflow_dispatch` 触发打包并发布 Release。

## GitHub Actions 自动打包

`.github/workflows/build.yml` 在 push / PR / tag / 手动触发时运行：

- 使用 `ubuntu-24.04-arm` 原生 ARM64 runner；
- 下载 Arch Linux ARM aarch64 rootfs，在 chroot 中安装 `PKGBUILD` 声明的依赖并执行 `makepkg`；
- 上传安装包与 `SHA256SUMS` 作为 workflow artifact（保留 30 天）；
- 在推送 `v*` tag 或手动触发 `release=true` 时，自动创建 GitHub Release 并附加安装包。

> `ubuntu-24.04-arm` 对公开仓库免费提供。若仓库改为私有，需要自带 ARM runner 或改用 QEMU 方案。

## 备注

- AUR 现有的 `simple-live-app` / `simple-live-app-bin` 是 Flutter 版，不是这个 Rust 桌面版。
- Linux 客户端通过 GPUI 的 wgpu 后端渲染（Vulkan/OpenGL），需要可用的图形驱动。
- 播放时按 `I` 可查看实际使用的解码器；VA-API 不可用时自动回退软件解码。
- 保存登录状态与 WebDAV 凭据需要已解锁的 Secret Service 密钥环。
