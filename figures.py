import functools
import html
import json
import re
import urllib.parse
import urllib.request

COMMONS = "https://commons.wikimedia.org"


def text(value):
    return html.unescape(re.sub(r"<[^>]*>", "", value or "")).strip()


def trusted_link(value, host):
    url = urllib.parse.urlsplit(value or "")
    return url.scheme == "https" and url.netloc == host


@functools.lru_cache(maxsize=128)
def find_figure(query):
    if not re.fullmatch(r"[\w][\w .()'’–+,-]{2,119}", query):
        return None
    params = urllib.parse.urlencode({
        "action": "query", "format": "json", "formatversion": 2,
        "generator": "search", "gsrsearch": 'intitle:"' + query + '"', "gsrnamespace": 6, "gsrlimit": 8,
        "prop": "imageinfo", "iiprop": "url|mime|extmetadata",
        "iiextmetadatafilter": "Artist|LicenseShortName", "iiurlwidth": 640,
    })
    request = urllib.request.Request(
        COMMONS + "/w/api.php?" + params,
        headers={"User-Agent": "BrevityStudy/1.0 (local study app; Wikimedia Commons illustration lookup)"},
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        pages = json.load(response).get("query", {}).get("pages", [])
    terms = set(re.findall(r"\w+", query.lower()))
    for page in sorted(pages, key=lambda item: item.get("index", 999)):
        title = page["title"].removeprefix("File:")
        title_terms = set(re.findall(r"\w+", title.lower()))
        if not terms <= title_terms:
            continue
        info = (page.get("imageinfo") or [{}])[0]
        if info.get("mime") not in {"image/svg+xml", "image/png", "image/jpeg", "image/webp"}:
            continue
        image = info.get("thumburl") or info.get("url")
        source = info.get("descriptionurl")
        if not trusted_link(image, "upload.wikimedia.org") or not trusted_link(source, "commons.wikimedia.org"):
            continue
        metadata = info.get("extmetadata") or {}
        license_name = text(metadata.get("LicenseShortName", {}).get("value"))
        if not license_name:
            continue
        return {
            "title": title.rsplit(".", 1)[0],
            "image": image,
            "source": source,
            "credit": text(metadata.get("Artist", {}).get("value"))[:200],
            "license": license_name,
        }
    return None
