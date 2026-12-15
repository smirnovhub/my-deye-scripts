#!/usr/bin/python3

import os

from typing import List
from pathlib import Path

settings_text = """{
  "python.pythonPath": ".venv/bin/python",
  "python.analysis.extraPaths": [
    "..",
    "../modules",
    "../modules/uModbus",
    "../modules/pysolarmanv5",
    "../modules/pyTelegramBotAPI",
    "../modules/suntime",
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

def process(path: str):
  try:
    settings_path = os.path.join(path, '.vscode/settings.json')
    with open(settings_path, 'w', newline = '') as f:
      f.write(settings_text)
      f.flush()
  except Exception as e:
    print(f"Failed to write settings to: {os.path.abspath(settings_path)}")
    print(str(e))

  try:
    style_path = os.path.join(path, '.style.yapf')
    with open(style_path, 'w', newline = '') as f:
      f.write(style_yapf_text)
      f.flush()
  except Exception as e:
    print(f"Failed to write settings to: {os.path.abspath(style_path)}")
    print(str(e))

paths = [
  'common',
  'data_collector',
  'demoserver',
  'deye',
  'deye_graph_generator',
  'deye_graph_server',
  'deyeproxy',
  'deyestorage',
  'deyeweb',
  'telebot',
  'test',
]

for path in paths:
  process(path)
