#!/usr/bin/python3

import os
import sys

from pathlib import Path
from typing import List

current_path = Path(__file__).parent.resolve()
modules_path = (current_path / 'modules').resolve()

sys.path.append(str(modules_path))

from common_modules import (
  modules,
  modules_dir,
)

# Substrings matched against normalized POSIX paths to exclude directories or projects
EXCLUDE_LIST = [
  '.git',
  '__pycache__',
  'docker_socket_proxy',
]

settings_text = """{
  "python.pythonPath": ".venv/bin/python",
  "python.analysis.extraPaths": [
    "!REPO_ROOT!",
    !MODULES!
  ],
  "python.analysis.useImportHeuristic": true,
  "python.languageServer": "Pylance",
  "python.linting.enabled": true,
  "python.linting.pylintEnabled": true,
  "python.linting.flake8Enabled": false,
  "python.formatting.provider": "yapf",
  "python.analysis.autoSearchPaths": false,
  "python.envFile": "${workspaceFolder}/.env",
  "python.analysis.diagnosticSeverityOverrides": {
    "reportArgumentType": "error",
    "reportReturnType": "error",
    "reportGeneralTypeIssues": "warning",
    "reportOptionalMemberAccess": "none",
    "reportOptionalSubscript": "none",
    "reportOptionalCall": "none",
    "reportMissingTypeStubs": "none",
    "reportPrivateUsage": "none",
    "reportUnusedImport": "warning"
  },
  "python-envs.defaultEnvManager": "ms-python.python:system"
}
"""

style_yapf_text = """[style]
based_on_style = pep8
blank_line_before_class_docstring = false
blank_line_before_module_docstring = false
blank_line_before_nested_class_or_def = false
blank_lines_around_top_level_definition = 1
blank_lines_between_top_level_imports_and_variables = 1
column_limit = 120
continuation_indent_width = 2
indent_width = 2
spaces_around_default_or_named_assign = true
spaces_before_comment = 1
"""

def is_excluded(path: Path, exclude_list: List[str]) -> bool:
  # Normalize separators and check substring match against the path
  return any(sub in path.as_posix() for sub in exclude_list if sub)

def process(project_dir: Path):
  resolved_project_dir = project_dir.resolve()
  # Compute relative path from project root to repository root
  rel_root = os.path.relpath(current_path, resolved_project_dir).replace('\\', '/')
  # Calculate relative path from the project root to modules_dir
  rel_modules = os.path.relpath(modules_dir, resolved_project_dir).replace('\\', '/')

  modules_str = f'"{rel_modules}",\n' + '    "' + rel_modules + '/' + (f'",\n    "{rel_modules}/'.join(modules)) + '"'

  text = settings_text.replace('!REPO_ROOT!', rel_root)
  text = text.replace('!MODULES!', modules_str)
  text = text.replace('\\', '/')

  settings_path = project_dir / '.vscode' / 'settings.json'

  try:
    with open(settings_path, 'w', newline = '') as f:
      f.write(text)
      f.flush()
  except Exception as e:
    print(f"Failed to write settings to: {settings_path.resolve()}")
    print(str(e))

  style_path = project_dir / '.style.yapf'

  try:
    with open(style_path, 'w', newline = '') as f:
      f.write(style_yapf_text)
      f.flush()
  except Exception as e:
    print(f"Failed to write style to: {style_path.resolve()}")
    print(str(e))

def find_projects(root_dir: Path, exclude_list: List[str]) -> List[Path]:
  projects: List[Path] = []

  for dirpath, dirnames, filenames in os.walk(root_dir):
    current = Path(dirpath)

    # Prune excluded subdirectories in place before descending
    dirnames[:] = [d for d in dirnames if not is_excluded(current / d, exclude_list)]
    if is_excluded(current, exclude_list):
      continue

    # A project directory is one that already has .vscode/settings.json
    if current.name == '.vscode' and 'settings.json' in filenames:
      project_dir = current.parent
      if not is_excluded(project_dir, exclude_list):
        projects.append(project_dir)

  return sorted(projects)

if __name__ == '__main__':
  for project in find_projects(current_path, EXCLUDE_LIST):
    process(project)
