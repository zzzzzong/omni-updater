"""Chrome Browser updater module."""

import logging
import os
import subprocess
import time


def update(config, helper):
  """Triggers Chrome Browser update by opening help settings page and restart."""
  chrome_config = config["windows"]["chrome"]
  chrome_path = chrome_config["path"]

  if not os.path.exists(chrome_path):
    logging.error("Chrome binary not found at '%s'", chrome_path)
    raise FileNotFoundError(f"Chrome binary not found at '{chrome_path}'")

  current_ver = helper.get_chrome_version(chrome_path)
  logging.info("Current Chrome version before update check: %s", current_ver)

  # Check if Chrome is already active before running the script
  was_running = helper.is_process_running("chrome.exe")

  logging.info("Launching Chrome settings help page to trigger auto-update...")
  try:
    # Launch Chrome to trigger update
    proc = subprocess.Popen([chrome_path, "chrome://settings/help"])
    # Wait for Chrome's internal updater to check and download update
    time.sleep(15)

    logging.info("Terminating Chrome processes to apply update...")
    # Terminate the Popen process handle directly first
    try:
      proc.terminate()
      proc.wait(timeout=2)
    except Exception:  # pylint: disable=broad-except
      pass

    # Force kill all other chrome.exe instances
    helper.kill_processes(["chrome.exe"])
  except Exception as e:
    logging.exception("Error triggering Chrome update: %s", e)
    raise

  # Restart Chrome if it was previously active, restoring user tabs
  if was_running:
    logging.info("Restoring Chrome session...")
    try:
      subprocess.Popen([chrome_path, "--restore-last-session"])
    except Exception as e:  # pylint: disable=broad-except
      logging.error("Failed to restore Chrome session: %s", e)

  new_ver = helper.get_chrome_version(chrome_path)
  logging.info("Current Chrome version after update check: %s", new_ver)
