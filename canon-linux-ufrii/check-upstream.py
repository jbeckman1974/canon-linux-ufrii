#!/usr/bin/python3
"""Compare Canon's rendered North American release listing with the reviewed manifest."""

import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener


LISTING = "https://support.canon.ca/article/0100923702"
CANON_HOSTS = {"pdisp01.c-wss.com", "gdlp01.c-wss.com"}


def official(url):
    parts = urlsplit(url)
    return parts.scheme == "https" and parts.netloc in CANON_HOSTS


class CanonRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not official(newurl):
            raise ValueError("Unexpected download origin. Review the Canon listing.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Downloads(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            url = dict(attrs).get("href") or ""
            if official(url) and ("WWUFORedirectTarget.do" in url or url.endswith(".tar.gz")):
                self.links.add(url)


def discover_url():
    if os.geteuid() == 0:
        raise ValueError("Run the upstream check as an ordinary user.")
    chrome = shutil.which("google-chrome-stable") or shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        raise ValueError("The maintainer check uses Chromium or Google Chrome to read Canon's listing.")
    parser = Downloads()
    with tempfile.TemporaryDirectory() as profile:
        page = subprocess.run([chrome, "--headless", "--disable-gpu", "--disable-dev-shm-usage",
                               "--no-first-run", "--user-data-dir=" + profile,
                               "--virtual-time-budget=25000", "--dump-dom", LISTING],
                              capture_output=True, timeout=90)
        if page.returncode:
            diagnostic = page.stderr.decode("utf-8", errors="replace").splitlines()
            raise ValueError("Browser failed to load Canon's listing: " + " ".join(diagnostic[-3:]))
        parser.feed(page.stdout.decode("utf-8", errors="replace"))
    if len(parser.links) != 1:
        raise ValueError("Expected one official Canon download link. Check the listing manually.")
    return parser.links.pop()


def fetch(url, output=None):
    if not official(url):
        raise ValueError("Expected an official Canon download")
    with build_opener(CanonRedirect()).open(url, timeout=90) as response:
        url = response.geturl()
        if not official(url) or not urlsplit(url).path.endswith(".tar.gz"):
            raise ValueError("Canon returned an unexpected artifact.")
        digest = hashlib.sha256()
        while block := response.read(1024 * 1024):
            digest.update(block)
            if output is not None:
                output.write(block)
    return url, digest.hexdigest()


def check():
    release = json.loads(Path(__file__).with_name("release.json").read_text())
    url, digest = fetch(discover_url())
    if (url, digest) != (release["url"], release["archive_sha256"]):
        print(f"Candidate needs maintainer review:\n{url}\nSHA-256 {digest}")
        return 1
    print(f"Canon still serves the reviewed US release {release['version_release']}.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(check())
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Unable to check Canon: {error}", file=sys.stderr)
        sys.exit(2)
