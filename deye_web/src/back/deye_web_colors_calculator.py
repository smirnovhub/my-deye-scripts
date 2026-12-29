import os
import json
import tempfile

from typing import Dict, cast

from common.locker.deye_file_with_lock import DeyeFileWithLock
from deye_web.src.deye_web_color import DeyeWebColor
from deye_web.src.deye_web_constants import DeyeWebConstants
from deye_web.src.deye_web_utils import DeyeWebUtils
from deye_web.src.front.deye_web_registers_section import DeyeWebRegistersSection
from deye_web.src.front.deye_web_sections_holder import DeyeWebSectionsHolder

class DeyeWebColorsCalculator:
  def __init__(
    self,
    sections_holder: DeyeWebSectionsHolder,
    session_id: str,
  ) -> None:
    self._sections_holder = sections_holder
    self._fname = os.path.join(tempfile.gettempdir(), f"deye_web_colors_{session_id}.json")

  def get_sections_colors(
    self,
    colors: Dict[str, DeyeWebColor],
  ) -> Dict[str, str]:
    max_color = DeyeWebColor.gray
    all_colors: Dict[str, DeyeWebColor] = {}
    result: Dict[str, str] = {}

    for section in self._sections_holder.sections:
      color = DeyeWebColor.gray

      if isinstance(section, DeyeWebRegistersSection):
        for register in section.registers:
          next_color = colors.get(register.name, DeyeWebColor.gray)
          if next_color.id > color.id:
            color = next_color

      if color.id > max_color.id:
        max_color = color

      if color == DeyeWebColor.green:
        color = DeyeWebColor.gray

      all_colors[section.section.id] = color

    for section in self._sections_holder.sections:
      color = all_colors[section.section.id]
      id = DeyeWebUtils.short(DeyeWebConstants.tab_color_template.format(section.section.id))
      if color == DeyeWebColor.gray:
        if max_color == DeyeWebColor.yellow:
          result[id] = DeyeWebColor.light_yellow.color
        elif max_color == DeyeWebColor.red:
          result[id] = DeyeWebColor.light_red.color
        else:
          result[id] = color.color
      else:
        result[id] = color.color

    return result

  def save_colors(self, colors: Dict[str, DeyeWebColor]) -> None:
    # Persist colors in a file because we also support a serverless
    # mode where state needs to be preserved across requests.
    data_to_save = {k: v.name for k, v in colors.items()}
    with DeyeFileWithLock(self._fname, "w") as f:
      json.dump(
        data_to_save,
        f,
        ensure_ascii = False,
      )

      # Flush to physical storage
      f.flush()

  def load_colors(self) -> Dict[str, DeyeWebColor]:
    # Load colors from a file because we also support a serverless
    # mode where state needs to be persisted across requests
    with DeyeFileWithLock(self._fname, "r") as f:
      content = f.read()

    if not content:
      return {}

    js = json.loads(content)
    saved_colors = cast(Dict[str, str], js)
    return self._restore_colors(saved_colors)

  def _restore_colors(self, obj: Dict[str, str]) -> Dict[str, DeyeWebColor]:
    # Map stored member names back to Enum instances, skipping unknown keys.
    restored: Dict[str, DeyeWebColor] = {}
    for key, name in obj.items():
      try:
        restored[key] = DeyeWebColor[name]
      except KeyError:
        continue
    return restored
