"""Validate the public profile and its feedback forms without GitHub credentials."""
from html.parser import HTMLParser
from pathlib import Path
import struct

from markdown_it import MarkdownIt
import yaml

ISSUES = "https://github.com/AACSearchOS/.github/issues"
ASSETS = "https://raw.githubusercontent.com/AACSearchOS/.github/main/assets/"
FORMS = {
    "bug.yml": {"area", "observed", "reproduce"},
    "feature.yml": {"problem", "outcome", "audience"},
}


class Profile(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()
        self.images = set()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "a":
            self.links.add(values.get("href"))
        if tag == "img":
            if not (values.get("alt") or "").strip():
                raise ValueError("Missing alternative text")
            self.images.add(values.get("src"))


def check_forms():
    directory = Path(".github/ISSUE_TEMPLATE")
    for filename, required in FORMS.items():
        form = yaml.safe_load((directory / filename).read_text())
        fields = {}
        for item in form["body"]:
            if item["type"] == "markdown":
                continue
            field = item["id"]
            if not field or field in fields or not item["attributes"]["label"].strip():
                raise ValueError(f"{filename}: missing or duplicate field")
            if item["type"] == "dropdown" and not item["attributes"].get("options"):
                raise ValueError(f"{filename}: empty list")
            fields[field] = item.get("validations", {}).get("required") is True
        if not all(fields.get(key) for key in required):
            raise ValueError(f"{filename}: required answers missing")


def png_size(name):
    with (Path("assets") / name).open("rb") as fp:
        header = fp.read(24)
    if not header.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"):
        raise ValueError(f"{name}: expected PNG")
    return struct.unpack(">II", header[16:])


def check():
    profile = Profile()
    profile.feed(MarkdownIt("commonmark").render(Path("profile/README.md").read_text()))
    profile.close()
    # Add a new destination here only after verifying public access.
    expected = {ISSUES, *(ISSUES + "/new?template=" + name for name in FORMS)}
    if profile.links != expected:
        raise ValueError("Check public destinations and form URLs")
    if profile.images != {ASSETS + "mark.png", ASSETS + "cover.png"}:
        raise ValueError("Check public image URLs")
    width, height = png_size("mark.png")
    if not width or width != height:
        raise ValueError("Expected a square mark")
    width, height = png_size("cover.png")
    if not height or width <= height or png_size("social-preview.png") != (1280, 640):
        raise ValueError("Check cover and social preview dimensions")
    check_forms()
    print("Public profile, images and issue forms OK")


if __name__ == "__main__":
    check()
