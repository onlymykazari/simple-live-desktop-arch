#!/usr/bin/env python3
"""Check the latest upstream Simple Live release and update PKGBUILD/.SRCINFO."""
import hashlib
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

UPSTREAM = "xiaoyaocz/simple_live_desktop"
ROOT = Path(__file__).resolve().parents[1]
PKGBUILD = ROOT / "PKGBUILD"
SRCINFO = ROOT / ".SRCINFO"


def download_headers(url: str) -> dict[str, str]:
    headers = {"User-Agent": "simple-live-desktop-arch-updater", "Accept-Encoding": "identity"}
    if "api.github.com" in url:
        headers["Accept"] = "application/vnd.github+json"
        token = os.environ.get("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"
    return headers


def retry_download(url: str, action, attempts: int = 5):
    for attempt in range(1, attempts + 1):
        try:
            req = urllib.request.Request(url, headers=download_headers(url))
            with urllib.request.urlopen(req, timeout=300) as resp:
                return action(resp)
        except Exception as exc:  # 网络抖动时重试整个下载
            if attempt == attempts:
                raise
            wait = attempt * 3
            print(f"下载失败 ({attempt}/{attempts}): {exc}，{wait}s 后重试", file=sys.stderr)
            time.sleep(wait)


def fetch_bytes(url: str) -> bytes:
    return retry_download(url, lambda resp: resp.read())


def sha256_url(url: str) -> str:
    def hash_stream(resp) -> str:
        expected = resp.headers.get("Content-Length")
        expected = int(expected) if expected and expected.isdigit() else None
        digest = hashlib.sha256()
        size = 0
        while True:
            chunk = resp.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            digest.update(chunk)
        if expected is not None and size != expected:
            raise IOError(f"下载不完整: {size}/{expected} 字节")
        return digest.hexdigest()

    return retry_download(url, hash_stream)


def version_key(version: str) -> tuple[int, ...]:
    parts = re.findall(r"\d+", version)
    if not parts:
        raise ValueError(f"无效版本号: {version}")
    return tuple(int(p) for p in parts)


def main() -> int:
    pkgbuild = PKGBUILD.read_text(encoding="utf-8")
    match = re.search(r"^pkgver=(.+)$", pkgbuild, re.M)
    if not match:
        raise SystemExit("PKGBUILD 缺少 pkgver")
    current = match.group(1).strip()

    release = json.loads(fetch_bytes(f"https://api.github.com/repos/{UPSTREAM}/releases/latest"))
    tag = release["tag_name"].strip()
    if not re.fullmatch(r"v?\d+(?:\.\d+)*", tag):
        raise SystemExit(f"上游标签格式不符合预期: {tag}")
    version = tag[1:] if tag.startswith("v") else tag

    if version_key(version) <= version_key(current):
        print(f"已是最新版本: 当前 {current}，上游 {tag}")
        return 0

    asset_names = {a["name"] for a in release.get("assets", [])}
    if "ffmpeg-linux-source.tar.gz" not in asset_names:
        print("警告: 上游 release 未找到 ffmpeg-linux-source.tar.gz，仍尝试下载", file=sys.stderr)

    source_url = f"https://github.com/{UPSTREAM}/archive/refs/tags/{tag}.tar.gz"
    ffmpeg_url = f"https://github.com/{UPSTREAM}/releases/download/{tag}/ffmpeg-linux-source.tar.gz"
    print(f"发现新版本 {tag}: 下载源码计算 SHA-256 ...")
    source_hash = sha256_url(source_url)
    ffmpeg_hash = sha256_url(ffmpeg_url)

    pkgbuild = re.sub(r"^pkgver=.*$", f"pkgver={version}", pkgbuild, count=1, flags=re.M)
    if re.search(r"^_upstream_tag=", pkgbuild, re.M):
        pkgbuild = re.sub(r"^_upstream_tag=.*$", f"_upstream_tag={tag}", pkgbuild, count=1, flags=re.M)
    else:
        pkgbuild = re.sub(
            r"^(pkgver=.*)$", rf"\1\n_upstream_tag={tag}", pkgbuild, count=1, flags=re.M
        )
    pkgbuild = re.sub(r"^pkgrel=.*$", "pkgrel=1", pkgbuild, count=1, flags=re.M)
    pkgbuild = re.sub(
        r"sha256sums=\([^)]*\)",
        f"sha256sums=(\n  '{source_hash}'\n  '{ffmpeg_hash}'\n)",
        pkgbuild,
        count=1,
        flags=re.S,
    )
    PKGBUILD.write_text(pkgbuild, encoding="utf-8")

    srcinfo = SRCINFO.read_text(encoding="utf-8")
    srcinfo = re.sub(r"^(\tpkgver = ).*$", rf"\g<1>{version}", srcinfo, count=1, flags=re.M)
    srcinfo = re.sub(r"^(\tpkgrel = ).*$", r"\g<1>1", srcinfo, count=1, flags=re.M)
    srcinfo = re.sub(
        r"^\tsource = simple_live_desktop-.*$",
        f"\tsource = simple_live_desktop-{version}.tar.gz::{source_url}",
        srcinfo,
        count=1,
        flags=re.M,
    )
    srcinfo = re.sub(
        r"^\tsource = ffmpeg-linux-source\.tar\.gz::.*$",
        f"\tsource = ffmpeg-linux-source.tar.gz::{ffmpeg_url}",
        srcinfo,
        count=1,
        flags=re.M,
    )
    hashes = iter((source_hash, ffmpeg_hash))
    srcinfo = re.sub(
        r"^(\tsha256sums = )[0-9a-f]{64}$",
        lambda m: m.group(1) + next(hashes),
        srcinfo,
        flags=re.M,
    )
    SRCINFO.write_text(srcinfo, encoding="utf-8")
    print(f"已更新到 {version}: source={source_hash} ffmpeg={ffmpeg_hash}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
