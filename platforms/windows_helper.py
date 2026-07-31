"""Windows-specific platform helper functions."""

import ctypes
import os
import subprocess
import time
import winreg


def is_admin():
  """Checks if the script is running with administrator privileges."""
  try:
    return ctypes.windll.shell32.IsUserAnAdmin() != 0
  except AttributeError:
    return False


def get_chrome_version(chrome_path):
  """Gets Google Chrome version via Registry or EXE file meta-data."""
  # Method 1: Query Registry
  reg_paths = [
      (
          winreg.HKEY_LOCAL_MACHINE,
          r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Google Chrome",
      ),
      (
          winreg.HKEY_LOCAL_MACHINE,
          r"SOFTWARE\Wow6432Node\Microsoft\Windows\CurrentVersion\Uninstall\Google Chrome",
      ),
      (
          winreg.HKEY_LOCAL_MACHINE,
          r"SOFTWARE\Google\Update\Clients\{8A69E345-D564-463c-AFF1-A69D9E530F96}",
      ),
      (
          winreg.HKEY_CURRENT_USER,
          r"SOFTWARE\Google\Update\Clients\{8A69E345-D564-463c-AFF1-A69D9E530F96}",
      ),
  ]

  for hive, path in reg_paths:
    try:
      with winreg.OpenKey(hive, path, 0, winreg.KEY_READ) as key:
        # Check standard Uninstall display version
        try:
          version, _ = winreg.QueryValueEx(key, "DisplayVersion")
          return version.strip()
        except FileNotFoundError:
          pass
        # Check Google Update client version value 'pv'
        try:
          version, _ = winreg.QueryValueEx(key, "pv")
          return version.strip()
        except FileNotFoundError:
          pass
    except FileNotFoundError:
      continue

  # Method 2: Fallback to PowerShell file version info
  if os.path.exists(chrome_path):
    try:
      cmd = f'(Get-Item "{chrome_path}").VersionInfo.ProductVersion'
      res = subprocess.run(
          ["powershell", "-NoProfile", "-Command", cmd],
          capture_output=True,
          text=True,
          check=True,
      )
      version = res.stdout.strip()
      if version:
        return version
    except Exception:  # pylint: disable=broad-except
      pass

  return None


def kill_processes(process_names):
  """Terminates processes, attempting graceful close for browsers first."""
  for name in process_names:
    try:
      if name.lower() == "chrome.exe":
        # Send close window signal gracefully to avoid "dirty shutdown" alert
        subprocess.run(
            ["taskkill", "/im", name],
            capture_output=True,
            text=True,
            check=False,
        )
        time.sleep(2.5)

        # Force kill if still hung/running
        if is_process_running(name):
          subprocess.run(
              ["taskkill", "/f", "/im", name],
              capture_output=True,
              text=True,
              check=False,
          )
      else:
        # Force terminate headless background drivers/servers directly
        subprocess.run(
            ["taskkill", "/f", "/im", name],
            capture_output=True,
            text=True,
            check=False,
        )
    except Exception:  # pylint: disable=broad-except
      pass


def is_process_running(process_name):
  """Checks if a process is running by its name on Windows."""
  try:
    res = subprocess.run(
        ["tasklist", "/fi", f"imagename eq {process_name}"],
        capture_output=True,
        text=True,
        check=False,
    )
    return process_name.lower() in res.stdout.lower()
  except Exception:  # pylint: disable=broad-except
    return False
