"""Platform initialization and discovery helper."""

import platform
import sys


def get_system_info():
  """Detects and returns current OS and Architecture."""
  os_name = platform.system().lower()
  arch = platform.machine().lower()

  if "amd64" in arch or "x86_64" in arch:
    arch_name = "x64"
  elif "arm" in arch or "aarch64" in arch:
    arch_name = "arm64"
  else:
    arch_name = "x86"

  return {
      "os": os_name,  # "windows", "darwin" (macos), "linux"
      "arch": arch_name,  # "x64", "arm64"
  }


def get_helper():
  """Loads and returns platform-specific helper module."""
  sys_info = get_system_info()
  os_name = sys_info["os"]

  if os_name == "windows":
    from . import windows_helper

    return windows_helper
  else:
    raise NotImplementedError(
        f"Platform '{os_name}' is not supported yet."
    )
