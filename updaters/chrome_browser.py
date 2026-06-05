"""Updates the Google Chrome browser using Windows Task Scheduler."""

import logging
import os
import subprocess
import time

from updaters.base import BaseUpdater


class ChromeBrowserUpdater(BaseUpdater):
  """Updater for Chrome Browser on Windows."""

  def get_chrome_path(self) -> str:
    """Retrieves the executable path of Google Chrome.

    Returns:
      Path to Chrome executable or falling back to 'chrome.exe'.
    """
    path = os.path.join(
        os.environ.get("ProgramFiles", "C:\\Program Files"),
        "Google\\Chrome\\Application\\chrome.exe",
    )
    return path if os.path.exists(path) else "chrome.exe"

  def get_chrome_version(self) -> str:
    """Resolves local Google Chrome browser version from the registry.

    Returns:
      Version string or 'Unknown' if version cannot be retrieved.
    """
    try:
      import winreg  # pylint: disable=g-import-not-at-top
      for hkey in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
          with winreg.OpenKey(hkey, r"Software\Google\Chrome\BLBeacon") as key:
            version, _ = winreg.QueryValueEx(key, "version")
            if version:
              return version
        except WindowsError:  # pylint: disable=undefined-variable
          continue
    except ImportError:
      pass
    return "Unknown"

  def update(self) -> str:
    """Triggers Windows Chrome Update and restarts Chrome with session restore."""
    logging.info("Closing active Google Chrome processes...")
    subprocess.run(
        ["taskkill", "/F", "/IM", "chrome.exe"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    logging.info("Triggering AutoChromeUpdate scheduled task...")
    try:
      subprocess.run(
          ["schtasks", "/run", "/tn", "AutoChromeUpdate"], check=True
      )
      logging.info("Chrome update task triggered. Waiting for completion...")

      for _ in range(60):
        try:
          out = subprocess.check_output(
              ["schtasks", "/query", "/tn", "AutoChromeUpdate", "/fo", "list"],
              text=True,
          )
          if "Running" not in out:
            break
        except Exception:  # pylint: disable=broad-except
          pass
        time.sleep(2)

      logging.info("Chrome update task completed. Restarting Chrome...")
      chrome_path = self.get_chrome_path()
      subprocess.Popen(
          [
              chrome_path,
              "--restore-last-session",
              "--disable-session-crashed-bubble",
              "--hide-crash-restore-bubble",
              "--start-minimized",
          ],
          creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0),
      )
      logging.info("Chrome successfully restarted with session restored.")
    except subprocess.CalledProcessError as e:
      logging.error("Failed to trigger Chrome update task: %s", e)

    return (
        f"===== [ current chrome version: {self.get_chrome_version()}, "
        f"path: {self.get_chrome_path()} ] ====="
    )
