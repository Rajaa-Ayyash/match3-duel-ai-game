import hashlib
import os
import ssl
import certifi
from pathlib import Path
from urllib.request import Request, urlopen


def download_file(
    url,
    destination,
    progress=print,
    expected_sha256=None,
):

    destination = Path(destination)
    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    def checksum(path):
        digest = hashlib.sha256()

        with path.open("rb") as file:
            for chunk in iter(
                lambda: file.read(1024 * 1024),
                b"",
            ):
                digest.update(chunk)

        return digest.hexdigest()

    if destination.is_file():
        if (
            expected_sha256
            and checksum(destination) == expected_sha256.lower()
        ):
            progress(f"Already available: {destination.name}")
            return destination

        if not expected_sha256 and destination.stat().st_size > 0:
            progress(f"Already available: {destination.name}")
            return destination

    temporary = destination.with_name(
        destination.name + ".part"
    )

    request = Request(
        url,
        headers={
            "User-Agent": "Match3Duel-Launcher/1.0"
        },
    )

    progress(f"Downloading {destination.name}...")

    try:
        context = ssl.create_default_context()
        context.load_verify_locations(cafile=certifi.where())

        with urlopen(request, timeout=60, context=context) as response:

            total = int(
                response.headers.get("Content-Length") or 0
            )

            downloaded = 0
            last_percentage = -1

            with temporary.open("wb") as file:

                while True:

                    chunk = response.read(1024 * 1024)

                    if not chunk:
                        break

                    file.write(chunk)
                    downloaded += len(chunk)

                    if total:
                        percentage = int(
                            downloaded * 100 / total
                        )

                        if percentage != last_percentage:
                            progress(
                                f"{destination.name}: "
                                f"{percentage}%"
                            )

                            last_percentage = percentage

            if downloaded == 0:
                raise RuntimeError("Empty download.")

            if total and downloaded != total:
                raise RuntimeError("Incomplete download.")

        if expected_sha256:
            if checksum(temporary) != expected_sha256.lower():
                raise RuntimeError("Checksum mismatch.")

        os.replace(temporary, destination)

        progress(f"Completed: {destination.name}")

        return destination

    except Exception:

        temporary.unlink(missing_ok=True)
        raise