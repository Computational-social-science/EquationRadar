"""Extract the observations from a separately obtained, pinned NIST Chwirut1 file."""

import argparse
from hashlib import sha256
import math
from pathlib import Path

SOURCE = "https://www.itl.nist.gov/div898/strd/nls/data/LINKS/DATA/Chwirut1.dat"
WITNESS = "d9a055dfe5af71a8754c00f073ef00f8fed2e3fd1c6fd20cea8fd62d7cc3ed84"
CSV_SHA256 = "a6c84fc350bdd9b3a99be2713dfbe5800d64eab9782aaef87dde154b5e89a70d"


def extract(witness: bytes) -> bytes:
    if sha256(witness).hexdigest() != WITNESS:
        raise ValueError("Expected the original NIST bytes. Check the source and line endings.")
    records = [line.split() for line in witness.decode("ascii").splitlines()[60:274]]
    if len(records) != 214 or len({float(x) for _, x in records}) != 22:
        raise ValueError("Unexpected observation count or distance levels.")
    if any(not math.isfinite(float(item)) for row in records for item in row):
        raise ValueError("Invalid measurement.")
    csv = ("x,y\n" + "".join(f"{x},{y}\n" for y, x in records)).encode("ascii")
    if sha256(csv).hexdigest() != CSV_SHA256:
        raise ValueError("Observation export changed.")
    return csv


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=SOURCE)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = extract(args.source.read_bytes())
    if args.output.exists():
        if args.output.read_bytes() != data:
            raise FileExistsError("Choose an unused output path.")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("xb") as stream:
            stream.write(data)
    print(CSV_SHA256, args.output)


if __name__ == "__main__":
    main()
