"""Downloads and deploys ChromeDriver matching local Chrome version."""

import logging
import os
import shutil
import tempfile
import urllib.request
import zipfile

from updaters.base import BaseUpdater


class ChromeDriverUpdater(BaseUpdater):
  """Updater for ChromeDriver on Windows."""

  def get_local_chrome_major_version(self) -> str:
    """Resolves local Google Chrome browser major version from registry."""
    try:
      import winreg  # pylint: disable=g-import-not-at-top
      for hkey in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
          with winreg.OpenKey(hkey, r"Software\Google\Chrome\BLBeacon") as key:
            version, _ = winreg.QueryValueEx(key, "version")
            if version:
              return version.split(".")[0]
        except WindowsError:  # pylint: disable=undefined-variable
          continue
    except ImportError:
      pass
    return "129"  # Default fallback

  def _show_progress(
      self, block_num: int, block_size: int, total_size: int
  ) -> None:
    """Prints real-time download progress in terminal."""
    if total_size > 0:
      percent = min(100, int(block_num * block_size * 100 / total_size))
      print(
          f"\rDownloading ChromeDriver... {percent}% complete",
          end="",
          flush=True,
      )

  def update(self) -> str:
    """Downloads and deploys the matching ChromeDriver version."""
    logging.info("Detecting local Chrome version...")
    major_version = self.get_local_chrome_major_version()
    logging.info("Local Chrome major version matched: %s", major_version)

    url = (
        f"https://googlechromelabs.github.io/chrome-for-testing/"
        f"LATEST_RELEASE_{major_version}"
    )
    version = "Unknown"
    try:
      with urllib.request.urlopen(url, timeout=10) as res:
        version = res.read().decode("utf-8").strip()
      logging.info("Resolved matching ChromeDriver version: %s", version)
    except Exception as e:  # pylint: disable=broad-except
      logging.error("Failed to resolve ChromeDriver version: %s", e)
      return (
          f"===== [ current chromedriver version: {version}, path: None "
          "(Failed to resolve version) ] ====="
      )

    target_dir = self.parse_config_value(
        "chromedriver_dir", os.path.expanduser("~/AppData/Local/chromedriver")
    )

    zip_url = (
        f"https://storage.googleapis.com/"
        f"chrome-for-testing-public/{version}/win64/chromedriver-win64.zip"
    )
    logging.info("Downloading ChromeDriver zip from: %s", zip_url)

    dst = os.path.join(target_dir, "chromedriver.exe")
    with tempfile.TemporaryDirectory() as tmp:
      zip_path = os.path.join(tmp, "driver.zip")
      try:
        urllib.request.urlretrieve(
            zip_url, zip_path, reporthook=self._show_progress
        )
        print()
      except Exception as e:  # pylint: disable=broad-except
        logging.error("Failed to download ChromeDriver: %s", e)
        return (
            f"===== [ current chromedriver version: {version}, path: {dst} "
            "(Download failed) ] ====="
        )

      with zipfile.ZipFile(zip_path, "r") as zip_ref:
        zip_ref.extractall(tmp)

      src = os.path.join(tmp, "chromedriver-win64", "chromedriver.exe")
      os.makedirs(target_dir, exist_ok=True)

      if os.path.exists(dst):
        try:
          os.remove(dst)
        except PermissionError:
          os.rename(dst, dst + ".old")

      shutil.copy2(src, dst)
      logging.info("Successfully deployed ChromeDriver to %s", dst)

    return (
        f"===== [ current chromedriver version: {version}, path: {dst} ] ====="
    )
