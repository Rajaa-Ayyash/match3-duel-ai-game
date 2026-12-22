import json
import time
from urllib.request import Request, urlopen
from urllib.error import URLError

from launcher.config import (
    OLLAMA_URL,
    HEALTH_URL,
    CUSTOM_MODEL,
    SERVICE_TIMEOUT,
    MODEL_TIMEOUT,
)


def request_json(url, payload=None, timeout=5):

    data = None

    if payload is not None:
        data = json.dumps(payload).encode("utf-8")

    request = Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST" if payload is not None else "GET",
    )

    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def is_ollama_ready():

    try:
        result = request_json(f"{OLLAMA_URL}/api/tags")
        return isinstance(result.get("models"), list)

    except (OSError, URLError, ValueError):
        return False


def is_model_available(model=CUSTOM_MODEL):

    try:
        result = request_json(f"{OLLAMA_URL}/api/tags")

        expected = model if ":" in model else f"{model}:latest"

        return any(
            item.get("name") == expected
            for item in result.get("models", [])
        )

    except (OSError, URLError, ValueError):
        return False


def is_backend_ready():

    try:
        result = request_json(HEALTH_URL)

        return (
            result.get("status") == "healthy"
            and result.get("service") == "Match-3 Duel AI Backend"
        )

    except (OSError, URLError, ValueError):
        return False


def wait_until_ready(check, timeout=SERVICE_TIMEOUT):

    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:

        if check():
            return True

        time.sleep(1)

    return False


def warm_up_model():

    try:
        result = request_json(
            f"{OLLAMA_URL}/api/generate",
            payload={
                "model": CUSTOM_MODEL,
                "prompt": "",
                "stream": False,
                "keep_alive": "15m",
                "options": {
                    "num_ctx": 4096
                },
            },
            timeout=MODEL_TIMEOUT,
        )

        return result.get("done") is True

    except (OSError, URLError, ValueError):
        return False
