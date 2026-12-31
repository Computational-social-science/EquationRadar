"""Stream only the first AMI meeting from the OpenSLR 16 headset archive."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import io
import tarfile
import time
from urllib.request import Request, urlopen

HOSTS = ("www.openslr.org", "openslr.elda.org", "openslr.trmal.net")
SIZE = 24359488927
CHUNK = 4194304
HOME = Path("local/validation/headset-01")


def fetch(index):
    target = HOME / f"range-{index:03d}"
    if target.exists() and target.stat().st_size == CHUNK:
        return target
    start = index * CHUNK
    end = start + CHUNK - 1
    for attempt in range(5):
        host = HOSTS[(index + attempt) % len(HOSTS)]
        url = f"https://{host}/resources/16/headset.tar.gz"
        try:
            req = Request(url, headers={"Range": f"bytes={start}-{end}"})
            with urlopen(req, timeout=45) as reply:
                if reply.headers["Content-Range"] != f"bytes {start}-{end}/{SIZE}":
                    raise ValueError("Unexpected range")
                body = reply.read(CHUNK + 1)
                if len(body) != CHUNK:
                    raise ValueError("Truncated range")
            target.write_bytes(body)
            return target
        except (ValueError, OSError) as error:
            print("retry", index, host, type(error).__name__, flush=True)
            time.sleep(1 + attempt)
    raise OSError(index)


class Prefix(io.RawIOBase):
    def __init__(self, pool):
        self.pool = pool
        self.queue = [pool.submit(fetch, i) for i in range(8)]
        self.cursor = 0
        self.pending = io.BytesIO()
        self.start = time.monotonic()

    def readable(self):
        return True

    def readinto(self, buffer):
        if self.pending.tell() == len(self.pending.getbuffer()):
            i = self.cursor
            if i >= 160 or time.monotonic() - self.start > 1200:
                raise TimeoutError("Prefix budget reached")
            data = self.queue[i].result().read_bytes()
            self.pending = io.BytesIO(data)
            self.queue.append(self.pool.submit(fetch, i+8))
            self.cursor += 1
            if i % 8 == 0:
                print(i, round(time.monotonic()-self.start, 1), flush=True)
        return self.pending.readinto(buffer)


def main():
    HOME.mkdir(parents=True, exist_ok=True)
    wanted = {f"EN2001a/audio/EN2001a.Headset-{i}.wav" for i in range(5)}
    with ThreadPoolExecutor(8) as pool:
        with tarfile.open(fileobj=io.BufferedReader(Prefix(pool)), mode="r|gz", bufsize=524288) as archive:
            for entry in archive:
                if entry.name not in wanted or not entry.isfile() or entry.size > 180000000:
                    raise ValueError(entry.name)
                body = archive.extractfile(entry).read()
                if len(body) != entry.size or body[:4] != b"RIFF":
                    raise ValueError("Bad WAV")
                dest = HOME / Path(entry.name).name
                if dest.exists() and dest.read_bytes() != body:
                    raise ValueError("Member changed")
                if not dest.exists():
                    dest.write_bytes(body)
                print(entry.name, len(body), hashlib.sha256(body).hexdigest(), flush=True)
                wanted.remove(entry.name)
                if not wanted:
                    return
    raise ValueError("Incomplete channels")


if __name__ == "__main__":
    main()
