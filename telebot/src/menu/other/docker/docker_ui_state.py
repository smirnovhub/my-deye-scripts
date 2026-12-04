from dataclasses import dataclass

@dataclass
class DockerUiState:
  items_per_page: int
  current_page_index: int
