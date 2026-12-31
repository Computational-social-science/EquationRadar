"""Recover mapped Edinburgh headset tracks from the OpenSLR 16 archive prefix."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import io
import tarfile
from time import monotonic
import wave
from xml.etree import ElementTree

from scripts import headset_prefix as source
from scripts.ami_groups import METADATA, open_source
from scripts.channel_fetch import validate
from scripts.measure_speech import require, sha


class Reader(io.RawIOBase):
    def __init__(self, pool):
        self.pool = pool
        self.index = 0
        self.queue = [pool.submit(source.fetch, j) for j in range(8)]
        self.data = io.BytesIO()
        self.start = monotonic()

    def readable(self):
        return True

    def readinto(self, target):
        if self.data.tell() == len(self.data.getbuffer()):
            i = self.index
            require(i < 704 and monotonic()-self.start < 1800, "End of recovery budget.")
            path = self.queue[i].result()
            self.data = io.BytesIO(path.read_bytes())
            self.index += 1
            self.queue.append(self.pool.submit(source.fetch, i+8))
            if i % 32 == 0:
                print("Chunk", i, round(monotonic()-self.start, 2), flush=True)
        return self.data.readinto(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manual", type=Path)
    parser.add_argument("audio", type=Path)
    args = parser.parse_args()
    source.HOME.mkdir(parents=True, exist_ok=True)
    with open_source(args.manual) as z:
        roster = ElementTree.fromstring(z.read(METADATA))
        wanted = {f"{k}/audio/{k}.Headset-{a.get('channel')}.wav": k for m in roster
                  if (k := m.get("observation")).startswith("EN") for a in m}
    with ThreadPoolExecutor(6) as pool:
        with tarfile.open(fileobj=io.BufferedReader(Reader(pool)), mode="r|gz", bufsize=524288) as archive:
            for entry in archive:
                if not entry.name.startswith("EN"):
                    print("End of Edinburgh meetings", entry.name, flush=True)
                    break
                if entry.name not in wanted:
                    continue
                k = wanted.pop(entry.name)
                dest = source.HOME / Path(entry.name).name
                require(entry.isfile() and 0 < entry.size < 200000000, "Invalid archive member")
                tmp = dest.with_suffix(".slr")
                tmp.write_bytes(archive.extractfile(entry).read())
                with wave.open(str(args.audio / f"{k}.wav")) as mix:
                    validate(tmp, mix.getnframes())
                if dest.exists():
                    require(sha(tmp) == sha(dest), f"Different mirror bytes for {dest.name}")
                    tmp.unlink()
                else:
                    tmp.rename(dest)
                print("Checked", dest.name, len(wanted), flush=True)
                if not wanted:
                    return
    print("Unresolved", sorted(wanted), flush=True)


if __name__ == "__main__":
    main()
