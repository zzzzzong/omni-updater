"""Main runner script for updating browser driver and server dependencies."""

import logging
import os
import sys

from updaters import chrome_browser
from updaters import chrome_driver
from updaters import selenium_server


def main() -> None:
  """Coordinates and executes all updaters sequentially."""
  script_dir = os.path.dirname(os.path.abspath(__file__))
  config_path = os.path.join(script_dir, "omni_config.yaml")

  updaters = [
      chrome_browser.ChromeBrowserUpdater(config_path),
      chrome_driver.ChromeDriverUpdater(config_path),
      selenium_server.SeleniumServerUpdater(config_path),
  ]

  results = []
  for updater in updaters:
    try:
      res_str = updater.update()
      results.append(res_str)
    except Exception as e:  # pylint: disable=broad-except
      logging.error("Updater %s failed: %s", updater.__class__.__name__, e)

  # Output results in the terminal
  print("\n" + "\n".join(results))


if __name__ == "__main__":
  logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
  main()
