"""Verification script to check environmental components and versions."""

import glob
import os
import subprocess
import sys
import yaml

# Add current directory to path to support platforms module resolution
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import platforms


def main():
  # 1. Load configuration
  config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
  with open(config_path, "r", encoding="utf-8") as f:
    config = yaml.safe_load(f)

  # 2. Extract system state
  sys_info = platforms.get_system_info()
  os_name = sys_info["os"]

  chrome_ver = "Not Installed"
  driver_ver = "Not Installed"
  selenium_jar = "Not Installed"

  if os_name == "windows":
    helper = platforms.get_helper()

    # Query Chrome Browser version
    chrome_path = config["windows"]["chrome"]["path"]
    chrome_ver = helper.get_chrome_version(chrome_path) or "Not Installed"

    # Query ChromeDriver version
    driver_dir = config["windows"]["chrome_driver"]["install_dir"]
    driver_exe = os.path.join(driver_dir, "chromedriver.exe")
    if os.path.exists(driver_exe):
      try:
        res = subprocess.run(
            [driver_exe, "--version"], capture_output=True, text=True, check=True
        )
        driver_ver = res.stdout.split()[1]
      except Exception:  # pylint: disable=broad-except
        driver_ver = "Read Failed"

    # Query Selenium Server Jar file name
    selenium_dir = config["windows"]["selenium_server"]["install_dir"]
    jars = glob.glob(os.path.join(selenium_dir, "selenium-server-*.jar"))
    if jars:
      # Expecting only one jar file after updater runs
      selenium_jar = os.path.basename(jars[0])

  # 3. Print parsed status
  print("=" * 45)
  print("[Omni Updater - Environment Status]")
  print("=" * 45)
  print(f" 🟢 OS Platform:      {os_name.upper()} ({sys_info['arch']})")
  print(f" 🟢 Chrome Browser:   {chrome_ver}")
  print(f" 🟢 ChromeDriver:     {driver_ver}")
  print(f" 🟢 Selenium Server:  {selenium_jar}")
  print("=" * 45)


if __name__ == "__main__":
  main()
