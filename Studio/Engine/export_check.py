"""Keep input-file tags out of a fresh MP4. Audit containers, never edit sources."""
import argparse
from pathlib import Path
import struct
import subprocess as sp
import tempfile
from imageio_ffmpeg import get_ffmpeg_exe

FF = get_ffmpeg_exe()
# Suppress automatic input tag and chapter inheritance. Set any editorial
# credits with explicit -metadata arguments AFTER these options.
FRESH_TAGS = ("-map_metadata", "-1", "-map_metadata:s", "-1", "-map_chapters", "-1")
MARKERS = {
    "C2PA": (b"c2pa", bytes.fromhex("d8fec3d61b0e483c92975828877ec481")),
    "JUMBF": (b"jumb",),
    "XMP": (b"x:xmpmeta", b"<?xpacket", b"http://ns.adobe.com/xap/",
            bytes.fromhex("be7acfcb97a942e89c71999491e3afac")),
    "generator tag": (b"nano banana", b"gemini", b"trainedalgorithmicmedia",
                      b"digitalsourcetype", b"ai-generated", b"generative ai"),
}


def inspect_mp4(path):
    """Best-effort marker check outside compressed media payloads."""
    path = Path(path)
    end = path.stat().st_size
    found, boxes = set(), set()
    with path.open("rb") as stream:
        while stream.tell() < end:
            start = stream.tell()
            head = stream.read(8)
            if len(head) != 8:
                raise ValueError("Incomplete MP4 box header")
            size, kind = struct.unpack(">I4s", head)
            boxes.add(kind)
            if size == 1:
                ext = stream.read(8)
                if len(ext) != 8:
                    raise ValueError("Incomplete MP4 box size")
                size = struct.unpack(">Q", ext)[0]
            stop = end if not size else start + size
            if not stream.tell() <= stop <= end:
                raise ValueError("Bad box length in MP4")
            if kind == b"mdat":
                stream.seek(stop)
                continue
            tail = head
            while stream.tell() < stop:
                chunk = stream.read(min(524288, stop - stream.tell()))
                if not chunk:
                    raise ValueError("Incomplete MP4")
                data = (tail + chunk).lower()
                for name, keys in MARKERS.items():
                    if any(k.lower() in data for k in keys):
                        found.add(name)
                tail = data[-64:]
    if not {b"moov", b"mdat"}.issubset(boxes):
        raise ValueError("Expected a complete MP4 / MOV file")
    return sorted(found)


def report(path):
    marks = inspect_mp4(path)
    print(Path(path).name, " | container markers:", ", ".join(marks) or "none found",
          "| does not test pixels or predict platform labels")
    return marks


def fingerprints(path):
    return sp.check_output([FF, "-v", "error", "-xerror", "-i", str(path),
                            "-map", "0:V:0", "-map", "0:a?", "-c", "copy",
                            "-f", "streamhash", "-hash", "sha256", "-"])


def delivery_copy(src, dest, credits=()):
    """Optional video/audio-only copy of an existing MP4 with verified streams."""
    src, dest = Path(src).resolve(strict=True), Path(dest).resolve()
    if dest.suffix.lower() != ".mp4" or src.suffix.lower() != ".mp4":
        raise ValueError("Use MP4 input and a separate MP4 output")
    if dest == src or dest.exists():
        raise FileExistsError("Choose a new output. Existing exports are preserved.")
    args = [t for item in credits for t in ("-metadata", item)]
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        temp = Path(tmp) / "delivery.mp4"
        sp.check_call([FF, "-v", "error", "-xerror", "-nostdin", "-i", str(src),
                       "-map", "0:V:0", "-map", "0:a?", *FRESH_TAGS, *args,
                       "-c", "copy", "-movflags", "+faststart", str(temp)])
        src_hash = fingerprints(src)
        if not src_hash or src_hash != fingerprints(temp):
            raise ValueError("Compressed picture or sound changed. Copy cancelled.")
        report(temp)
        # Link atomically so a concurrent run cannot overwrite another cut.
        dest.hardlink_to(temp)
    print(dest, "| original video and audio packets verified")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path)
    ap.add_argument("--copy", type=Path, help="new MP4 with picture and audio only")
    ap.add_argument("--credit", action="append", default=[], help="e.g. artist=Iggy")
    args = ap.parse_args()
    if args.credit and (not args.copy or any("=" not in x for x in args.credit)):
        ap.error("--credit needs --copy and a key=value pair")
    report(args.source)
    if args.copy:
        delivery_copy(args.source, args.copy, args.credit)
