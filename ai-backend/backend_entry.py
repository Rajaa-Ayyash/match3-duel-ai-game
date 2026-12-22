import multiprocessing
import os

import uvicorn

from main import app


def main():

    host = "127.0.0.1"

    port = int(
        os.environ.get("BACKEND_PORT", "8000")
    )

    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info",
        access_log=True,
        reload=False,
        workers=1
    )


if __name__ == "__main__":

    multiprocessing.freeze_support()

    main()