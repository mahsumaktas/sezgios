"""Install and verify the pinned offline Rust references (Python 3.9+)."""

import hashlib
import os
import shutil
import sys
import tarfile
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from urllib.request import urlopen


CACHE = Path(__file__).resolve().parent / ".cache"
VERSION = "1.100.0"
DOCS = f"rust-docs-{VERSION}-aarch64-apple-darwin"


@dataclass(frozen=True)
class Package:
    root: str
    url: str
    archive_hash: str
    tree_hash: str
    destination: Path


def crate(name, version, archive_hash, tree_hash):
    root = f"{name}-{version}"
    return Package(root, f"https://static.crates.io/crates/{name}/{root}.crate",
                   archive_hash, tree_hash, CACHE / "crates" / root)


PACKAGES = (
    Package(DOCS, f"https://static.rust-lang.org/dist/2026-11-12/{DOCS}.tar.xz",
            "b2a5c5744559f823338f74bed8ea31de9e71a373cac86f7a3123d1dac0e4adf3",
            "1f3d53ff70ca865774485d7ba90b6b1ae3da9d94313dfef9b7839b5f3452a181",
            CACHE / VERSION),
    crate("aarch64-cpu", "11.2.0",
          "44171e22925ec72b63d86747bc3655c7849a5b8d865c980222128839f45ac034",
          "1f95e8609829812951ae583f7852313245481017fdef76693e4d8d7f752a938a"),
    crate("heapless", "0.9.4",
          "411fdef4df93751117bd9ef8caa0e7f99c65dafec5bd84313eb8e2fdd75e32f2",
          "e0b89fdee91d13a321bb6ca296bc82d19dbd33faf67f5b52a61ef5f9736327d4"),
    crate("embedded-hal", "1.0.0",
          "361a90feb7004eca4019fb28352a9465666b24f840f5c3cddf0ff13920590b89",
          "125b66922cd8f296941150e7cdc3522704ec87ba2841e5f4596ea3c6bd32b1d3"),
)


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            result.update(chunk)
    return result.digest()


def verify_tree(package, directory):
    entries = {}
    size = 0
    for path in directory.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Unexpected link: {path}")
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError(f"Unexpected entry: {path}")
        entries[path.relative_to(directory).as_posix()] = digest(path)
        size += path.stat().st_size
    # Hash sorted UTF-8 paths and file digests from the official archive.
    result = hashlib.sha256()
    for name in sorted(entries):
        result.update(name.encode() + b"\0" + entries[name])
    if result.hexdigest() != package.tree_hash:
        raise ValueError(f"Package differs from official files: {directory}. "
                         "Move this directory aside, then rerun.")
    return len(entries), size


def extract(archive, root, directory):
    with tarfile.open(archive, "r:*") as tar:
        for member in tar:
            parts = PurePosixPath(member.name).parts
            if (not parts or parts[0] != root or ".." in parts
                    or "\\" in member.name or ":" in member.name):
                raise ValueError(f"Invalid archive path: {member.name}")
            target = directory.joinpath(*parts[1:])
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                target.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(member) as source, target.open("xb") as output:
                    shutil.copyfileobj(source, output)
            else:
                raise ValueError(f"Unsupported archive member: {member.name}")


def prepare(package):
    destination = package.destination
    if destination.is_symlink():
        raise ValueError(f"Unexpected link: {destination}")
    if destination.exists():
        return verify_tree(package, destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as scratch:
        stage = Path(scratch)
        archive = CACHE / package.url.rsplit("/", 1)[1]
        if not archive.exists() or digest(archive).hex() != package.archive_hash:
            download = stage / "download"
            with urlopen(package.url, timeout=60) as source, download.open("wb") as output:
                shutil.copyfileobj(source, output)
            if digest(download).hex() != package.archive_hash:
                raise ValueError(f"SHA-256 mismatch: {package.url}")
            os.replace(download, archive)
        content = stage / "content"
        content.mkdir()
        extract(archive, package.root, content)
        counts = verify_tree(package, content)
        try:
            content.rename(destination)
        except OSError:
            if not destination.is_dir() or destination.is_symlink():
                raise
            return verify_tree(package, destination)
        return counts


def main():
    for package in PACKAGES:
        count, size = prepare(package)
        print(f"{package.destination}: {count:,} files, {size:,} bytes", flush=True)
    print(CACHE / VERSION / "rust-docs/share/doc/rust/html/index.html")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, tarfile.TarError) as error:
        sys.exit(str(error))
