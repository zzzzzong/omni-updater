"""Selenium Grid Server updater module."""

import glob
import logging
import os
import shutil
import requests


def update(config, helper, temp_dir):
  """Downloads the latest Selenium Grid Server jar and cleans up older versions."""
  selenium_config = config["windows"]["selenium_server"]
  install_dir = selenium_config["install_dir"]
  process_names = selenium_config["process_names"]

  # 1. Fetch latest release info from GitHub API
  api_url = "https://api.github.com/repos/SeleniumHQ/selenium/releases/latest"
  headers = {"User-Agent": "Omni-Updater"}
  try:
    response = requests.get(api_url, headers=headers, timeout=10)
    if response.status_code != 200:
      logging.error(
          "Failed to fetch Selenium release info. Code: %s",
          response.status_code,
      )
      raise RuntimeError(f"GitHub API returned status {response.status_code}")
    release_data = response.json()
  except Exception as e:
    logging.exception("Error querying GitHub releases: %s", e)
    raise

  # 2. Extract jar file download URL
  jar_url = None
  jar_name = None
  for asset in release_data.get("assets", []):
    name = asset.get("name", "")
    if name.startswith("selenium-server-") and name.endswith(".jar"):
      jar_url = asset.get("browser_download_url")
      jar_name = name
      break

  if not jar_url or not jar_name:
    logging.error("Selenium Server jar asset not found in latest release.")
    raise FileNotFoundError("Selenium Server jar not found in assets.")

  dest_path = os.path.join(install_dir, jar_name)
  logging.info("Latest Selenium Server jar is: %s", jar_name)

  # 3. Check if we already have this exact version
  if os.path.exists(dest_path):
    logging.info("Selenium Server is already up to date (%s).", jar_name)
    # Ensure redundant/older jars are deleted
    _cleanup_old_jars(install_dir, keep_versions=[jar_name])
    return

  # 4. Terminate process before writing to prevent file locking
  logging.info("Force terminating running Java/Selenium processes...")
  helper.kill_processes(process_names)

  # 5. Download the new jar to temp
  temp_jar_path = os.path.join(temp_dir, jar_name)
  logging.info("Downloading Selenium Server from: %s", jar_url)
  try:
    with requests.get(jar_url, stream=True, timeout=60) as r:
      r.raise_for_status()
      with open(temp_jar_path, "wb") as f:
        shutil.copyfileobj(r.raw, f)
  except Exception as e:
    logging.exception("Failed to download Selenium Server jar: %s", e)
    raise

  # 6. Copy new jar to destination directory
  os.makedirs(install_dir, exist_ok=True)
  try:
    shutil.copy2(temp_jar_path, dest_path)
    logging.info("Moved %s to %s", jar_name, install_dir)
  except Exception as e:
    logging.exception("Failed to install Selenium Server: %s", e)
    raise

  # 7. Clean up older version jar files (keep only the latest we just downloaded)
  _cleanup_old_jars(install_dir, keep_versions=[jar_name])


def _cleanup_old_jars(install_dir, keep_versions):
  """Removes all selenium-server-*.jar files exception those specified in keep_versions."""
  search_pattern = os.path.join(install_dir, "selenium-server-*.jar")
  for file_path in glob.glob(search_pattern):
    basename = os.path.basename(file_path)
    if basename not in keep_versions:
      try:
        os.remove(file_path)
        logging.info("Removed outdated Selenium Server file: %s", basename)
      except Exception as e:  # pylint: disable=broad-except
        logging.error("Failed to delete old file %s: %s", basename, e)
