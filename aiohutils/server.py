from pathlib import Path

from aiohttp.web import Application, FileResponse, Request


def serve_static(app: Application, file: Path) -> None:
    async def handler(_: Request) -> FileResponse:
        return FileResponse(
            file,
            headers={'Cache-Control': 'max-age=31536000, immutable'},
        )

    app.router.add_get(f'/static/{file.name}', handler)
