import logging

from typing import Any, List, Optional

from common.exceptions.deye_exceptions import DeyeNotImplementedException
from common.utils.env_utils import EnvUtils
from deye.src.registers.deye_registers import DeyeRegisters
from deye_telebot.src.users.telebot_user import TelebotUser

class TelebotBaseUsers:
  _instance = None
  _registers = DeyeRegisters()

  def __new__(cls, *args: Any, **kwargs: Any): # noqa: ANN204
    if cls._instance is None:
      if EnvUtils.is_tests_on():
        from deye_telebot.src.users.telebot_test_users import TelebotTestUsers
        cls._instance = super().__new__(TelebotTestUsers) # type: ignore
        cls.__init__(cls._instance)
      else:
        cls._instance = super().__new__(cls) # type: ignore

    return cls._instance

  def __init__(self) -> None:
    self.registers = TelebotBaseUsers._registers
    self._admin_user_id = EnvUtils.get_telegram_admin_user_id()
    self._validate_users(self.allowed_users, "allowed users")
    self._validate_users(self.blocked_users, "blocked users")

  @property
  def admin_user_id(self) -> int:
    return self._admin_user_id

  @property
  def allowed_users(self) -> List[TelebotUser]:
    raise DeyeNotImplementedException("allowed_users")

  @property
  def blocked_users(self) -> List[TelebotUser]:
    raise DeyeNotImplementedException("blocked_users")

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
      log = logging.getLogger()
      msg = f"ERROR: duplicated user IDs detected in {text}: {duplicates}"
      log.error(msg)
      raise ValueError(msg)
