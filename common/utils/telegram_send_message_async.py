import logging

from http import HTTPStatus
from typing import Optional

from common.utils.async_retry import async_retry
from common.utils.env_utils import EnvUtils
from common.utils.http_session_singleton_async import HttpSessionSingletonAsync

class TelegramAsync:
  NON_RETRYABLE_HTTP_STATUSES = [
    HTTPStatus.BAD_REQUEST, # 400
    HTTPStatus.UNAUTHORIZED, # 401
    HTTPStatus.FORBIDDEN, # 403
    HTTPStatus.NOT_FOUND, # 404
    HTTPStatus.METHOD_NOT_ALLOWED, # 405
    HTTPStatus.CONFLICT, # 409
    HTTPStatus.UNPROCESSABLE_ENTITY, # 422
    HTTPStatus.TOO_MANY_REQUESTS, # 429
  ]

  @staticmethod
  async def send_private_telegram_message(
    message: str,
    logger: Optional[logging.Logger] = None,
  ) -> None:
    logger = logger or logging.getLogger()

    try:
      token = EnvUtils.get_telegram_bot_api_token()
      chat_id = EnvUtils.get_telegram_private_chat_id()

      await TelegramAsync._send_telegram_message(
        message = message,
        token = token,
        chat_id = chat_id,
        message_type = "private",
        logger = logger,
      )
    except Exception:
      # Caught a specific exception or generic error to prevent crash
      logger.exception("Failed to send private telegram message")

  @staticmethod
  async def send_public_telegram_message(
    message: str,
    logger: Optional[logging.Logger] = None,
  ) -> None:
    logger = logger or logging.getLogger()

    try:
      token = EnvUtils.get_telegram_bot_api_token()
      chat_id = EnvUtils.get_telegram_public_chat_id()

      await TelegramAsync._send_telegram_message(
        message = message,
        token = token,
        chat_id = chat_id,
        message_type = "public",
        logger = logger,
      )
    except Exception:
      # Caught a specific exception or generic error to prevent crash
      logger.exception("Failed to send public telegram message")

  @staticmethod
  @async_retry(retries = 3, delay = 1, multiplier = 2)
  async def _send_telegram_message(
    message: str,
    token: str,
    chat_id: str,
    message_type: str,
    logger: logging.Logger,
  ) -> None:
    payload = {
      "chat_id": chat_id,
      "text": message[:3072],
      "parse_mode": "HTML",
    }

    session = await HttpSessionSingletonAsync.get_session()
    async with session.post(TelegramAsync._get_api_url(token), data = payload) as response:
      if response.status != HTTPStatus.OK:
        text = await response.text()

        error_message = (f"Failed to send {message_type} telegram message '{message}', "
                         f"chat_id = {chat_id}, status {response.status}: {text}")

        if response.status in TelegramAsync.NON_RETRYABLE_HTTP_STATUSES:
          logger.error(error_message)
        else:
          raise RuntimeError(error_message)
      else:
        logger.info(f"Sent {message_type} telegram message: '{message}'")

  @staticmethod
  def _get_api_url(token: str) -> str:
    api_url = "https://api.telegram.org/bot{0}/sendMessage"
    return api_url.format(token)
