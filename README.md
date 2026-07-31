# Omni Updater 自助環境更新工具

本小工具用於自動化維護 Windows (與 macOS) 的網頁測試環境，支援自動更新 Chrome 瀏覽器、ChromeDriver 與 Selenium Server JAR。

---

## 1. 快速安裝與使用手冊 (Windows PowerShell)

請使用 **系統管理員權限 (Run as Administrator)** 開啟 PowerShell，然後依序執行以下指令：

### 步驟 1：建立專案資料夾並進入
```powershell
# 建立專案資料夾
New-Item -Path "C:\OmniUpdater" -ItemType Directory -Force

# 進入此路徑 (請在此放入所有腳本檔案)
cd C:\OmniUpdater
```

### 步驟 2：建立並啟用虛擬環境 (venv)
```powershell
# 建立虛擬環境
python -m venv venv

# 解鎖 PowerShell 指令碼安全限制，並啟用 venv
Set-ExecutionPolicy RemoteSigned -Scope Process
.\venv\Scripts\Activate.ps1
```

### 步驟 3：安裝依賴套件
```powershell
pip install -r requirements.txt
```

### 步驟 4：執行自動更新
```powershell
python omni_updater.py
```

### 步驟 5：使用 verify.py 驗證環境
這會以高度直覺且清晰的英文介面輸出目前 Chrome, ChromeDriver 與 Selenium 的安裝版本：
```powershell
python verify.py
```

---

## 2. 關於「沒有啟用 venv 依然有效果」的說明
如果您只執行了 `python -m venv venv` 建立環境，但**沒有**執行啟用的指令 (`Activate.ps1`)，直接打 `pip` 或 `python` 命令時，Windows 實際上是在調用您電腦的 **全域 (Global) Python 系統**。

因為您的測試設備之前可能已經手動安裝過 `pyyaml`, `requests` 等套件，所以全域 Python 依然能夠順利執行此腳本。然而，為了避免多專案環境互斥，**強烈建議在排程與平時執行時，都指明虛擬環境路徑**。

---

## 3. 設定配置說明 `config.yaml`
你可以根據需求，自訂修改專案目錄下的 `config.yaml`。
* `global.temp_dir`: 運作期間下載 ZIP/JAR 檔案的暫存目錄（執行結束後 Teardown 會強制將其徹底移除）。
* `windows.chrome.path`: 指向 Chrome 本機 `chrome.exe` 的實際裝機路徑。
* `windows.chrome_driver.install_dir`: ChromeDriver 目標覆蓋與放置的路徑（會產生 `chromedriver.exe`）。
* `windows.selenium_server.install_dir`: Selenium Server JAR 放置路徑（會移入最新版 JAR，並自動清空同目錄下的舊版 JAR）。

---

## 4. 背景自動化排程設定 (免手動啟用 venv)

為了使工具背景運行，無需手動執行 `Activate.ps1`，直接指向虛擬環境內部的 Python 主程式：

### Windows (工作排程器 / Task Scheduler)
1. 開啟 **工作排程器**。
2. 建立基本工作，勾選「**以最高權限執行**」(Run with highest privileges)。
3. 在動作分頁選取「**啟動程式**」，設定如下：
   * **程式或指令碼** (指向 venv 內的實體 python)：
     `C:\OmniUpdater\venv\Scripts\python.exe`
   * **新增引數 (選用)**：
     `omni_updater.py`
   * **開始位置 (選用)** (放腳本的根目錄)：
     `C:\OmniUpdater`

---

### Unix / Linux / macOS (未來擴充 Crontab)
如果未來要在 Mac/Linux 電腦啟用：
1. 以 root/sudo 權限開啟排程編輯器：
   ```bash
   sudo crontab -e
   ```
2. 新增排程，同樣直接調用 venv 裡的 python 語法：
   ```text
   0 * * * * /C/OmniUpdater/venv/bin/python /C/OmniUpdater/omni_updater.py >> /var/log/omni_updater.log 2>&1
   ```
