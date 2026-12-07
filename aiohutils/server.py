from pathlib import Path

from aiohttp.web import Application, FileResponse, Request


def serve_static(app: Application, file: Path) -> None:
    async def handler(_: Request) -> FileResponse:
        return FileResponse(
            file,
            headers={'Cache-Control': 'max-age=31536000, immutable'},
        )

    app.router.add_get(f'/static/{file.name}', handler)


def serve_static_versioned(app: Application, file: Path) -> str:
    """Register a versioned static file route and return its URL.

    The file's modification time and size determine its version.
    Files should not change while the application is running.
    Filenames must be unique among registered static files.
    """
    stat = file.stat()
    url = f'/static/{file.stem}.{stat.st_mtime_ns:x}-{stat.st_size:x}{file.suffix}'

    async def handler(_: Request) -> FileResponse:
        return FileResponse(
            file,
            headers={'Cache-Control': 'public, max-age=31536000, immutable'},
        )

    app.router.add_get(url, handler)
    return url
