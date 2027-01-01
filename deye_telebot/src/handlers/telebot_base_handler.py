from abc import ABC, abstractmethod

class TelebotBaseHandler(ABC):
  """
  Base class for Telegram bot handlers
  """
  @abstractmethod
  def register_handlers(self) -> None:
    """
    Register message or callback handlers for the bot
    """
    pass
