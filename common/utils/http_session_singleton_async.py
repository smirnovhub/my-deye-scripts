import aiohttp
import asyncio
import logging

from typing import Optional

class HttpSessionSingletonAsync:
  """
  Async singleton for a shared aiohttp.ClientSession.
  """
  _lock = asyncio.Lock()
  _instance: Optional["HttpSessionSingletonAsync"] = None
  _session: Optional[aiohttp.ClientSession] = None

  KEEPALIVE_TIMEOUT = 180

  def __new__(cls) -> "HttpSessionSingletonAsync":
    if cls._instance is None:
      cls._instance = super().__new__(cls)
    return cls._instance

  @classmethod
  async def get_session(cls) -> aiohttp.ClientSession:
    async with cls._lock:
      if cls._session is None or cls._session.closed:
        timeout = aiohttp.ClientTimeout(total = 10)
        keepalive_timeout = max(15, HttpSessionSingletonAsync.KEEPALIVE_TIMEOUT - 5)
        connector = aiohttp.TCPConnector(keepalive_timeout = keepalive_timeout)

        cls._session = aiohttp.ClientSession(
          timeout = timeout,
          connector = connector,
        )

        logging.getLogger().info("Created shared aiohttp session.")
    return cls._session

  @classmethod
  async def close_session(cls) -> None:
    async with cls._lock:
      if cls._session and not cls._session.closed:
        logging.getLogger().info("Closing shared aiohttp session...")
        await cls._session.close()
        cls._session = None
