"""ChromeDriver updater module."""

import logging
import os
import shutil
import subprocess
import zipfile
import requests


def update(config, helper, temp_dir):
  """Checks local Chrome version, downloads matching ChromeDriver, and overwrites existing."""
  chrome_config = config["windows"]["chrome"]
  driver_config = config["windows"]["chrome_driver"]

  chrome_path = chrome_config["path"]
  install_dir = driver_config["install_dir"]
  process_names = driver_config["process_names"]

  # 1. Get Chrome version
  chrome_ver = helper.get_chrome_version(chrome_path)
  if not chrome_ver:
    logging.error("Failed to find Chrome version. Cannot update ChromeDriver.")
    raise RuntimeError("Chrome version not found.")

  major_version = chrome_ver.split(".")[0]
  logging.info(
      "Chrome major version is %s. Finding matching ChromeDriver...",
      major_version,
  )

  # 2. Get latest ChromeDriver version matching the major version
  api_url = f"https://googlechromelabs.github.io/chrome-for-testing/LATEST_RELEASE_{major_version}"
  try:
    response = requests.get(api_url, timeout=10)
    if response.status_code != 200:
      logging.error(
          "Failed to query API for milestone %s. Status: %s",
          major_version,
          response.status_code,
      )
      raise RuntimeError(f"CfT API returned status {response.status_code}")
    cft_version = response.text.strip()
    logging.info("Found matching ChromeDriver version: %s", cft_version)
  except Exception as e:
    logging.exception("Error calling Chrome for Testing API: %s", e)
    raise

  # 3. Construct download URL (win64)
  download_url = f"https://storage.googleapis.com/chrome-for-testing-public/{cft_version}/win64/chromedriver-win64.zip"
  zip_path = os.path.join(temp_dir, "chromedriver.zip")

  logging.info("Downloading ChromeDriver from: %s", download_url)
  try:
    with requests.get(download_url, stream=True, timeout=30) as r:
      r.raise_for_status()
      with open(zip_path, "wb") as f:
        shutil.copyfileobj(r.raw, f)
  except Exception as e:
    logging.exception("Failed to download ChromeDriver zip: %s", e)
    raise

  # 4. Extract Zip
  extract_tmp = os.path.join(temp_dir, "chromedriver_extracted")
  logging.info("Extracting zip...")
  try:
    with zipfile.ZipFile(zip_path, "r") as zip_ref:
      zip_ref.extractall(extract_tmp)
  except Exception as e:
    logging.exception("Failed to extract zip: %s", e)
    raise

  # Find the chromedriver.exe in the extracted content
  driver_exe_source = None
  for root, _, files in os.walk(extract_tmp):
    if "chromedriver.exe" in files:
      driver_exe_source = os.path.join(root, "chromedriver.exe")
      break

  if not driver_exe_source:
    logging.error("chromedriver.exe not found in downloaded zip archive.")
    raise FileNotFoundError("chromedriver.exe not in zip.")

  # 5. Terminate active chromedriver processes
  logging.info("Force terminating running ChromeDriver processes...")
  helper.kill_processes(process_names)

  # 6. Install to target directory
  os.makedirs(install_dir, exist_ok=True)
  target_exe = os.path.join(install_dir, "chromedriver.exe")

  logging.info("Overwriting ChromeDriver at: %s", target_exe)
  try:
    shutil.copy2(driver_exe_source, target_exe)
    logging.info("ChromeDriver successfully updated.")
  except Exception as e:
    logging.exception("Failed to copy ChromeDriver to destination: %s", e)
    raise

  # 7. Verification execution
  try:
    res = subprocess.run(
        [target_exe, "--version"], capture_output=True, text=True, check=True
    )
    logging.info("Verified ChromeDriver version: %s", res.stdout.strip())
  except Exception as e:
    logging.exception("Verification run failed: %s", e)
    raise
