"""Prepare offline release copy without contacting any accounts."""

import csv
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

studio = Path(__file__).resolve().parents[1]
if len(sys.argv) != 2 or not re.fullmatch(r"[A-Za-z0-9_-]+", sys.argv[1]):
    sys.exit("Supply a project slug")
project = studio / "Projects" / sys.argv[1]
source = project / "release.json"
if not source.exists():
    sys.exit(
        "Copy Publishing/template.json to the project as release.json and fill it in"
    )
data = json.loads(source.read_text(encoding="utf-8-sig"))
video = studio.parent / data["video"]
if not video.is_file():
    sys.exit(f"Missing video {video}")
url = urlparse(data["youtube_url"])
public = (
    data["youtube_public"] is True
    and url.scheme == "https"
    and url.hostname in ("youtube.com", "www.youtube.com", "youtu.be")
    and len(url.path.strip("/")) > 0
)
handle = data["verified_youtube_handle"]
cta = ""
if public and data["tiktok_link_checked"] is True:
    cta = "\n\nyoutube link in bio"
elif public and re.fullmatch(r"@[\w.-]+", handle):
    cta = f"\n\nfind me on youtube as {handle}"
tags = " ".join("#" + t.lstrip("#") for t in data["tags"])
caption = data["caption"]
detail = data["detail"]
copy = f"""# Release drafts

[{video.name}]({video.resolve().as_uri()})

## YouTube Shorts

{data["title"]}

{caption}

{detail}

{data["credits"]}

{tags}

## TikTok

{caption}{cta}

{tags}

## Instagram Reels

{detail}

{tags}

## Facebook Reels

{caption}

{detail}

## Pinned comment

{data["comment"]}

## Before posting

- Music review — {data["music_review"]}
- Art review — {data["art_review"]}
- Check claims, notices, disclosure settings, cover crop, volume and visibility for each upload. Review any YouTube potential limitation in Studio.
- Confirm the public YouTube destination from a signed-out window. Check TikTok's profile editor for YouTube linking. Open the saved link from the viewer profile before marking it checked. If unavailable, confirm the exact channel handle for the bio.
- Record results in metrics.csv after 24 hours and 7 days. Compare watch time and shares within the same platform. Leave unavailable figures blank.
"""
out = project / "drafts.md"
out.write_text(copy, encoding="utf-8")
metrics = project / "metrics.csv"
if not metrics.exists():
    with metrics.open("x", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(
            "platform url hours views average_seconds likes shares profile_visits follows outbound_clicks notes".split()
        )
print(out)
