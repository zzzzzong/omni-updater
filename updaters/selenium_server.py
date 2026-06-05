"""Downloads and deploys the latest stable Selenium Server release."""

import glob
import json
import logging
import os
import urllib.request

from updaters.base import BaseUpdater


class SeleniumServerUpdater(BaseUpdater):
  """Updater for Selenium Server on Windows."""

  def _show_progress(
      self, block_num: int, block_size: int, total_size: int
  ) -> None:
    """Prints real-time download progress in terminal."""
    if total_size > 0:
      percent = min(100, int(block_num * block_size * 100 / total_size))
      print(
          f"\rDownloading Selenium Server... {percent}% complete",
          end="",
          flush=True,
      )

  def update(self) -> str:
    """Downloads and deploys the latest stable Selenium Server jar."""
    target_dir = self.parse_config_value(
        "selenium_dir", r"C:\omni_test\test_target"
    )
    target_dir = os.path.normpath(os.path.expanduser(target_dir))

    req = urllib.request.Request(
        "https://api.github.com/repos/SeleniumHQ/selenium/releases/latest",
        headers={"User-Agent": "Mozilla/5.0"},
    )

    version = "Unknown"
    dst = "None"
    try:
      with urllib.request.urlopen(req) as res:
        release_data = json.loads(res.read().decode())
        asset = next(
            a
            for a in release_data["assets"]
            if a["name"].startswith("selenium-server-")
            and a["name"].endswith(".jar")
        )

      os.makedirs(target_dir, exist_ok=True)
      for old in glob.glob(os.path.join(target_dir, "selenium-server-*.jar")):
        if os.path.basename(old) != asset["name"]:
          os.remove(old)

      dst = os.path.join(target_dir, asset["name"])
      if not os.path.exists(dst):
        urllib.request.urlretrieve(
            asset["browser_download_url"],
            dst,
            reporthook=self._show_progress,
        )
        print()

      version = (
          asset["name"].replace("selenium-server-", "").replace(".jar", "")
      )
    except Exception as e:  # pylint: disable=broad-except
      logging.error("Failed to update Selenium Server: %s", e)
      return (
          f"===== [ current selenium version: {version}, path: {dst} "
          "(Update failed) ] ====="
      )

    return f"===== [ current selenium version: {version}, path: {dst} ] ====="
