"""Fetch mapped AMI natural-meeting headset WAVs with resumable byte ranges."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import monotonic, sleep
from urllib.request import Request, urlopen
from xml.etree import ElementTree
import argparse
import http.client
import wave

from scripts.ami_groups import METADATA, inventory, open_source
from scripts.measure_speech import require

URL = "https://groups.inf.ed.ac.uk/ami/AMICorpusMirror/amicorpus/{k}/audio/{k}.Headset-{i}.wav"


def validate(file, frames):
    with wave.open(str(file)) as audio:
        require((audio.getnchannels(), audio.getsampwidth(), audio.getframerate(), audio.getnframes())
                == (1, 2, 16000, frames), "Unexpected track header.")
        audio.setpos(frames-1)
        require(len(audio.readframes(1)) == 2, "Truncated track.")


def fetch(job):
    folder, k, i, frames, start = job
    name = f"{k}.Headset-{i}.wav"
    target = folder / name
    part = folder / (name + ".part")
    if target.exists():
        validate(target, frames)
        return
    url = URL.format(k=k, i=i)
    size = None
    for attempt in range(8):
        offset = part.stat().st_size if part.exists() else 0
        if monotonic() - start > 3000:
            break
        try:
            request = Request(url, headers={"Range": f"bytes={offset}-"})
            with urlopen(request, timeout=60) as response:
                size = offset + int(response.headers["Content-Length"])
                require(frames*2+44 <= size < frames*2+65536, "Unexpected size.")
                expected = f"bytes {offset}-{size-1}/{size}"
                require(response.headers["Content-Range"] == expected or
                        (offset == 0 and response.status == 200), "Unexpected range.")
                with part.open("ab") as out:
                    while chunk := response.read(262144):
                        out.write(chunk)
            require(part.stat().st_size == size, "Short read.")
            validate(part, frames)
            part.rename(target)
            print("Complete", name, size, round(monotonic()-start, 1), flush=True)
            return
        except (OSError, RuntimeError, http.client.HTTPException, ValueError, TypeError) as error:
            print("Retry", name, attempt, str(error)[:80], flush=True)
            sleep(min(10, 1+attempt))
    print("Missing", name, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("manual", "audio", "tracks"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 13), default=8)
    args = parser.parse_args()
    args.tracks.mkdir(exist_ok=True, parents=True)
    with open_source(args.manual) as archive:
        groups = inventory(archive).clusters["natural"]
        roster = {m.get("observation"): sorted(int(a.get("channel")) for a in m)
                  for m in ElementTree.fromstring(archive.read(METADATA)) if m.get("observation")[1] == "N"}
    held = [g for g in groups if "EN2001a" not in g]
    order = [g[i] for i in range(max(map(len, held))) for g in held if i < len(g)]
    order += [k for g in groups if "EN2001a" in g for k in g]
    jobs = []
    start = monotonic()
    for k in order:
        with wave.open(str(args.audio / f"{k}.wav")) as mix:
            frames = mix.getnframes()
        jobs.extend((args.tracks, k, i, frames, start) for i in roster[k])
    print("Scheduled", len(jobs), round(sum(j[3]*2 for j in jobs)/1e9, 3), "GB", flush=True)
    with ThreadPoolExecutor(args.workers) as pool:
        list(pool.map(fetch, jobs))


if __name__ == "__main__":
    main()
