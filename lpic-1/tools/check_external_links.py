"""HEAD/GET every http(s) link in the LPIC-1 notes and README. Exit 1 if any fail."""

from __future__ import annotations

import pathlib
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
LINK = re.compile(r"https?://[^\s)>\"]+")
SKIP_SUFFIX = {".png", ".jpg", ".svg", ".gif"}
SKIP_HOSTS = {"localhost", "127.0.0.1", "example.org", "www.example.org", "example.com"}


def urls() -> list[str]:
    found: set[str] = set()
    files = [ROOT / "README.md", *sorted((ROOT / "notes").glob("*.md"))]
    for file in files:
        for match in LINK.findall(file.read_text()):
            url = match.rstrip(".,;`'\"")
            host = urllib.parse.urlparse(url).hostname or ""
            if host in SKIP_HOSTS or pathlib.Path(url).suffix.lower() in SKIP_SUFFIX:
                continue
            found.add(url)
    return sorted(found)


def check(url: str) -> str | None:
    context = ssl.create_default_context()
    headers = {"User-Agent": "bashos-lpic-1-link-check"}
    last = f"unreachable {url}"
    for _attempt in range(3):
        for method in ("HEAD", "GET"):
            request = urllib.request.Request(url, method=method, headers=headers)
            try:
                with urllib.request.urlopen(request, timeout=20, context=context) as response:
                    if 200 <= response.status < 400:
                        return None
                    last = f"{response.status} {url}"
                    break
            except urllib.error.HTTPError as error:
                if method == "HEAD" and error.code in {403, 405, 501}:
                    continue
                return f"{error.code} {url}"
            except Exception as error:  # noqa: BLE001 — report the URL, then fail the job
                last = f"{type(error).__name__}: {url} ({error})"
                if method == "HEAD":
                    continue
                break
        else:
            continue
    return last


def main() -> int:
    problems = [problem for url in urls() if (problem := check(url))]
    print("\n".join(problems) if problems else f"external links: {len(urls())} ok")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
