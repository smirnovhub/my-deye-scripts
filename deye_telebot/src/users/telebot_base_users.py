from typing import List, Optional
from abc import ABC, abstractmethod

from common.utils.env_utils import EnvUtils
from deye.src.registers.deye_registers import DeyeRegisters
from deye_telebot.src.users.telebot_user import TelebotUser

class TelebotBaseUsers(ABC):
  def __init__(self) -> None:
    self.registers = DeyeRegisters()
    self._admin_user_id = EnvUtils.get_telegram_admin_user_id()

  @property
  def admin_user_id(self) -> int:
    return self._admin_user_id

  @property
  @abstractmethod
  def allowed_users(self) -> List[TelebotUser]:
    pass

  @property
  @abstractmethod
  def blocked_users(self) -> List[TelebotUser]:
    pass

  def is_user_admin(self, user_id: int) -> bool:
    return user_id == self._admin_user_id

  def is_user_allowed(self, user_id: int) -> bool:
    if self.is_user_admin(user_id):
      return True
    return any(user.id == user_id for user in self.allowed_users)

  def get_allowed_user(self, user_id: int) -> Optional[TelebotUser]:
    for user in self.allowed_users:
      if user.id == user_id:
        return user
    return None

  def is_user_blocked(self, user_id: int) -> bool:
    if self.is_user_admin(user_id):
      return False
    return any(user.id == user_id for user in self.blocked_users)

  def _validate_users(self, users: List[TelebotUser], text: str) -> None:
    """Validate that all users in the list have unique IDs."""
    ids = [user.id for user in users]
    duplicates = {i for i in ids if ids.count(i) > 1}
    if duplicates:
      raise ValueError(f"Duplicated user IDs detected in {text}: {duplicates}")
