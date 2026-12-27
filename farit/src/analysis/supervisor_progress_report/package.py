"""Package the supervisor report and its offline viewers using verified relative links."""
from collections import deque
import csv
import posixpath
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_DEFLATED, ZipFile

from bs4 import BeautifulSoup

from build import ROOT, OUT

ENTRY = "START_HERE.html"
ARCHIVE = OUT.with_name("sds_progress_report_20261113.zip")


def start_page(report_path):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SDS progress report</title>
<style>body{{max-width:44rem;margin:4rem auto;padding:0 1.2rem;font:17px/1.55 system-ui;color:#183341}}a{{color:#076c70}}</style></head>
<body><h1>SDS progress report</h1>
<p>Farit Sharafutdinov · Follow-up to the 5 November feedback</p>
<p><a href="{report_path}">Open the research progress report</a></p>
<p><a href="{report_path}#viewers">Open the case viewer index</a></p>
<p>The report, viewers, and cited development PDFs open locally after extracting this folder.</p>
</body></html>"""


def linked_files(html, parent):
    for node in BeautifulSoup(html, "html.parser").select("[href], [src]"):
        value = node.get("href", node.get("src"))
        if value.startswith(("data:", "#")):
            continue
        parsed = urlsplit(value)
        if parsed.scheme or parsed.netloc or parsed.path.startswith("/"):
            raise ValueError(f"Expected a relative offline link in {parent}: {value}")
        path = posixpath.normpath(posixpath.join(parent, unquote(parsed.path)))
        if path.startswith("../") or path == "..":
            raise ValueError(f"Link leaves package root: {value}")
        yield path


def main():
    with (ROOT / "data/manifest.csv").open(newline="") as handle:
        dev = {row["document"] for row in csv.DictReader(handle) if row["split"] == "dev"}
    report_path = OUT.relative_to(ROOT).as_posix()
    entry = start_page(report_path)
    pending = deque([report_path])
    included = {}
    while pending:
        relative = pending.popleft()
        if relative in included:
            continue
        path = ROOT / relative
        if relative.startswith("documents/"):
            assert path.parent == ROOT / "documents" and path.name in dev
        else:
            assert relative.startswith("farit/results/") and path.suffix == ".html"
        assert path.is_file() and path.resolve().is_relative_to(ROOT)
        included[relative] = path
        if path.suffix == ".html":
            pending.extend(linked_files(path.read_text(), posixpath.dirname(relative)))
    assert set(linked_files(entry, "")) == {report_path}
    with ZipFile(ARCHIVE, "w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
        archive.writestr(ENTRY, entry)
        for relative, path in sorted(included.items()):
            archive.write(path, relative)
    print(f"{ARCHIVE} · {len(included) + 1} files · {ARCHIVE.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
