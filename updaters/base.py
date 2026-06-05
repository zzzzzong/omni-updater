"""Defines the base abstract class for all updaters."""

import abc
import os
import ssl


class BaseUpdater(abc.ABC):
  """Abstract base class for all update components."""

  def __init__(self, config_path: str):
    """Initializes the base updater with a config path.

    Args:
      config_path: Path to the yaml configurations.
    """
    self.config_path = config_path
    self.script_dir = os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))
    )
    # Bypass SSL signature verification for downloading.
    ssl._create_default_https_context = ssl._create_unverified_context

  def parse_config_value(self, key: str, default: str) -> str:
    """Helper to parse a specific key value from the configuration yaml.

    Args:
      key: The config option name (e.g., 'chromedriver_dir').
      default: Fallback directory if key is missing or parsing fails.

    Returns:
      Resolved target directory path.
    """
    try:
      with open(self.config_path, "r", encoding="utf-8") as f:
        for line in f:
          if line.strip().startswith(f"{key}:"):
            val = line.split(":", 1)[1].strip()
            return os.path.expanduser(val.strip("'").strip('"'))
    except Exception:  # pylint: disable=broad-except
      pass
    return default

  @abc.abstractmethod
  def update(self) -> str:
    """Performs the update process.

    Returns:
      A formatted string containing the status update of the script execution.
    """
    pass
