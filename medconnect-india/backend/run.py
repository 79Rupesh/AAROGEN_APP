import sys
import asyncio
import selectors
import uvicorn
from uvicorn.config import Config
from uvicorn.server import Server

async def run_server():
    cfg = Config("app.main:app", host="127.0.0.1", port=8000, reload=False, loop="none")
    server = Server(config=cfg)
    await server.serve()

if __name__ == "__main__":
    if sys.platform == "win32":
        loop_factory = lambda: asyncio.SelectorEventLoop(selectors.SelectSelector())
        asyncio.run(run_server(), loop_factory=loop_factory)
    else:
        asyncio.run(run_server())
