import asyncio
import functools
import logging

from typing import Awaitable, Callable, Optional, ParamSpec, Tuple, Type, TypeVar

P = ParamSpec("P")
R = TypeVar("R")

def async_retry(
  retries: int = 3,
  delay: float = 1.0,
  multiplier: float = 2.0,
  exceptions: Tuple[Type[Exception], ...] = (Exception, ),
  logger: Optional[logging.Logger] = None,
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
  """
  Retry an asynchronous callable with geometric backoff on matching exceptions.

  Args:
    retries: Maximum number of retry attempts after the initial call.
    delay: Initial backoff delay in seconds before the first retry.
    multiplier: Factor used to scale the delay after each retry.
    exceptions: Tuple of exception types that trigger a retry.
    logger: Optional logger instance; defaults to the wrapped function's module logger.

  Returns:
    A decorator preserving the signature and return type of the wrapped coroutine function.

  Raises:
    ValueError: If retries, delay, or multiplier falls outside its allowed range.
  """
  if not 0 <= retries <= 10:
    raise ValueError("retries must be between 0 and 10")

  if not 0 <= delay <= 15:
    raise ValueError("delay must be between 0 and 15")

  if not 1 <= multiplier <= 2:
    raise ValueError("multiplier must be between 1 and 2")

  def decorator(func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
    @functools.wraps(func)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
      log = logger or logging.getLogger(func.__module__)
      attempts = max(1, retries + 1)
      delay_sec = delay

      for attempt in range(1, attempts + 1):
        try:
          return await func(*args, **kwargs)
        except exceptions as exc:
          if attempt == attempts:
            raise

          # Log before sleeping so transient errors remain visible in telemetry.
          log.warning(f"Retry {attempt}/{retries} for {func.__qualname__} "
                      f"after error: {exc}. Sleeping {delay_sec:.2f}s")

          await asyncio.sleep(delay_sec)

          # Scale delay geometrically after each failed attempt.
          delay_sec *= multiplier

      raise RuntimeError("Unreachable")

    return wrapper

  return decorator
