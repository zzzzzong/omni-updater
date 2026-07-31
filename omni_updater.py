"""Omni Updater main entry point."""

import logging
import os
import shutil
import sys
import threading
import selenium.webdriver
import yaml

import platforms
from updaters import chrome_browser
from updaters import chrome_driver
from updaters import selenium_server


def load_config():
  """Loads and parses the YAML configuration file."""
  config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
  if not os.path.exists(config_path):
    print(f"[-] Configuration file not found at: {config_path}")
    sys.exit(1)

  with open(config_path, "r", encoding="utf-8") as f:
    try:
      return yaml.safe_load(f)
    except yaml.YAMLError as e:
      print(f"[-] Error reading configuration: {e}")
      sys.exit(1)


def run_verification(config):
  """Runs a functional automation test using the updated components."""
  logging.info("Starting functional verification of Selenium and ChromeDriver...")
  try:
    driver_dir = config["windows"]["chrome_driver"]["install_dir"]
    driver_exe = os.path.join(driver_dir, "chromedriver.exe")

    if not os.path.exists(driver_exe):
      logging.error("driver not found at %s. Verification skipped.", driver_exe)
      return False

    opts = selenium.webdriver.ChromeOptions()
    # Headless mode is highly recommended for backend/scheduler environments
    opts.add_argument("--headless")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")

    svc = selenium.webdriver.chrome.service.Service(
        executable_path=driver_exe
    )
    driver = selenium.webdriver.Chrome(service=svc, options=opts)

    driver.get("https://www.google.com")
    title = driver.title
    driver.quit()

    if title:
      logging.info("Load succeeded. Page Title: %s", title)
      logging.info("Verification Complete: SUCCESS!")
      return True
    else:
      logging.error("Verification failed: Page loaded but title was empty.")
      return False

  except Exception as e:  # pylint: disable=broad-except
    logging.exception("Verification failed with error: %s", e)
    return False


def main():
  """Main executor workflow."""
  print("=== Omni Updater Auto-Maintenance ===")
  print("[*] Launching update components in parallel...")

  # 1. Load config
  config = load_config()

  # 2. Config logging
  log_file = config["global"]["log_file"]
  if not os.path.isabs(log_file):
    log_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), log_file)
  log_abs_path = os.path.abspath(log_file)
  
  logging.basicConfig(
      filename=log_abs_path,
      encoding="utf-8",
      level=logging.INFO,
      format="%(asctime)s [%(levelname)s] [%(threadName)s] %(message)s",
      filemode="w",  # Overwrite log each run
  )
  logging.info("Starting Omni Updater process.")

  # 3. Assert and setup platform helper
  try:
    helper = platforms.get_helper()
  except NotImplementedError as e:
    logging.error("Platform helper error: %s", e)
    print(f"[-] {e}")
    sys.exit(1)

  # Check administrator status
  if not helper.is_admin():
    logging.warning("Script is not running as Administrator.")

  # 4. Create temp download folder
  temp_dir = config["global"]["temp_dir"]
  if not os.path.isabs(temp_dir):
    temp_dir = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), temp_dir
    )
  temp_dir = os.path.abspath(temp_dir)

  if os.path.exists(temp_dir):
    shutil.rmtree(temp_dir)
  os.makedirs(temp_dir, exist_ok=True)
  logging.info("Staging environment initialised: %s", temp_dir)

  # Thread outcomes tracker
  status = {
      "chrome_browser": "PENDING",
      "chrome_driver": "PENDING",
      "selenium_server": "PENDING",
      "verification": "PENDING",
  }

  def update_chrome_stack():
    # Chrome Browser Update
    try:
      chrome_browser.update(config, helper)
      status["chrome_browser"] = "SUCCESS"
    except Exception as e:  # pylint: disable=broad-except
      logging.exception("Chrome Browser update failed: %s", e)
      status["chrome_browser"] = "FAILED"
      status["chrome_driver"] = "SKIPPED"
      return

    # ChromeDriver Update
    try:
      chrome_driver.update(config, helper, temp_dir)
      status["chrome_driver"] = "SUCCESS"
    except Exception as e:  # pylint: disable=broad-except
      logging.exception("ChromeDriver update failed: %s", e)
      status["chrome_driver"] = "FAILED"

  def update_selenium_stack():
    # Selenium Server Update
    try:
      selenium_server.update(config, helper, temp_dir)
      status["selenium_server"] = "SUCCESS"
    except Exception as e:  # pylint: disable=broad-except
      logging.exception("Selenium server updater failed: %s", e)
      status["selenium_server"] = "FAILED"

  try:
    threads = [
        threading.Thread(
            target=update_chrome_stack, name="ChromeStackThread"
        ),
        threading.Thread(
            target=update_selenium_stack, name="SeleniumStackThread"
        ),
    ]

    for t in threads:
      t.start()
    for t in threads:
      t.join()

    # 5. Run E2E Verification
    ver_ok = run_verification(config)
    status["verification"] = "SUCCESS" if ver_ok else "FAILED"

  finally:
    # 6. Clean up temp folder in teardown stage
    if os.path.exists(temp_dir):
      shutil.rmtree(temp_dir)
      logging.info("Cleaned up staging environment: %s", temp_dir)

  # 7. Print summary report to console
  print("\n" + "=" * 45)
  print("           OMNI UPDATER SUMMARY")
  print("=" * 45)
  print(f" Chrome Browser:      {status['chrome_browser']}")
  print(f" ChromeDriver:        {status['chrome_driver']}")
  print(f" Selenium Server:     {status['selenium_server']}")
  print(f" E2E Verification:    {status['verification']}")
  print("=" * 45)
  print(f"Logs: {log_abs_path}\n")


if __name__ == "__main__":
  main()
