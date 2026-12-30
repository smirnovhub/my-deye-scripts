from common.utils.env_utils import EnvUtils
from deye_telebot.src.users.telebot_base_users import TelebotBaseUsers
from deye_telebot.src.users.telebot_real_users import TelebotRealUsers
from deye_telebot.src.users.telebot_test_users import TelebotTestUsers

class TelebotUsersFactory:
  @staticmethod
  def create() -> TelebotBaseUsers:
    if EnvUtils.is_tests_on():
      return TelebotTestUsers()
    return TelebotRealUsers()
