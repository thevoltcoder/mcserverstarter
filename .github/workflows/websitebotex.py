import os
import sys
import time
import psutil
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


def close_existing_chrome():
    for process in psutil.process_iter(attrs=["pid", "name"]):
        if process.info["name"] and "chrome" in process.info["name"].lower():
            try:
                p = psutil.Process(process.info["pid"])
                p.terminate()
            except psutil.NoSuchProcess:
                pass


close_existing_chrome()

# Chrome Options
options = uc.ChromeOptions()
USER_DATA_DIR = "/tmp/seedloaf-session"
options.add_argument(f"--user-data-dir={USER_DATA_DIR}")
options.add_argument("--profile-directory=Default")
options.add_argument("--window-size=1920,1080")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")

# Initialize WebDriver (uses xvfb virtual display instead of headless mode)
driver = uc.Chrome(
    options=options,
    browser_executable_path="/opt/chrome/chrome",
    driver_executable_path="/usr/local/bin/chromedriver",
    headless=False,
)

driver.get("https://accounts.seedloaf.com/sign-in")

# Wait for page to fully load
WebDriverWait(driver, 15).until(
    lambda d: d.execute_script("return document.readyState") == "complete"
)

ran_loginflow = 0
old_url = driver.current_url


def run_loginflow(usernamesec, passwordsec):
    global ran_loginflow, old_url
    try:
        username = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.ID, "identifier-field"))
        )
        print("After waiting for username:\n" + driver.current_url)

        driver.execute_script("arguments[0].scrollIntoView(true);", username)
        driver.execute_script("arguments[0].click();", username)
        username.send_keys(usernamesec)
        username.send_keys(Keys.RETURN)

        time.sleep(5)
        print("entered username")
        ran_loginflow = 1
    except Exception as e:
        print(f"Error occurred(username): {e}")
        print("After waiting for username:\n" + driver.current_url)
        print("Page title:", driver.title)
        inputs = driver.find_elements(By.TAG_NAME, "input")
        print(
            "Found inputs:",
            [(i.get_attribute("id"), i.get_attribute("name"), i.get_attribute("type")) for i in inputs],
        )

    try:
        try:
            wait = WebDriverWait(driver, 5)
            error_elem = wait.until(EC.visibility_of_element_located((By.ID, "error-identifier")))
            if error_elem:
                print("Username is incorrect")
                driver.quit()
                sys.exit()
        except Exception:
            pass

        password = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.ID, "password-field"))
        )
        print("After waiting for password:\n" + driver.current_url)

        old_url = driver.current_url
        driver.execute_script("arguments[0].scrollIntoView(true);", password)
        driver.execute_script("arguments[0].click();", password)
        password.send_keys(passwordsec)
        password.send_keys(Keys.RETURN)

        time.sleep(8)
        print("entered password")
    except Exception as e:
        print(f"Error occurred(password): {e}")
        print("After waiting for password:\n" + driver.current_url)
    ran_loginflow = 2


# Cleanup old marker
MARKER_FILE = "/tmp/seedloaf-session/.valid_session"
try:
    os.remove(MARKER_FILE)
except FileNotFoundError:
    pass

# Check dashboard
try:
    WebDriverWait(driver, 10).until(lambda d: "dashboard" in d.current_url)
    print("Already logged in, at dashboard")
except Exception:
    print("Not logged in — need to re-run login flow:\n" + driver.current_url)
    try:
        ran_loginflow = 0
        usernamesec = os.getenv("USERNAME")
        passwordsec = os.getenv("PASSWORD")
        run_loginflow(usernamesec, passwordsec)
    except Exception:
        print("something wrong with secrets")

    with open(MARKER_FILE, "w") as f:
        f.write("session valid")


# Click Start button
try:
    try:
        wait = WebDriverWait(driver, 20)
        startworld = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button.btn-primary")))
        print("After waiting for start:\n" + driver.current_url)
    except Exception:
        try:
            if ran_loginflow and driver.current_url == old_url:
                error_elem = WebDriverWait(driver, 5).until(
                    EC.visibility_of_element_located((By.ID, "error-password"))
                )
                if error_elem:
                    print("Password is incorrect")
                    driver.quit()
                    sys.exit()
            else:
                try:
                    stopworld = WebDriverWait(driver, 5).until(
                        EC.visibility_of_element_located((By.XPATH, "//button[contains(@class, 'btn-error')]"))
                    )
                    print("Stop button found — world already running.")
                    driver.quit()
                    sys.exit()
                except Exception as e:
                    print(f"Neither Start nor Stop button found. Something might be wrong: {e}")
                    driver.quit()
                    sys.exit()
        except Exception as inner_exc:
            print(f"Unexpected error during start/stop button checks: {inner_exc}")
            print("After waiting for start/stop:\n" + driver.current_url)
            driver.quit()
            sys.exit()

    driver.execute_script("arguments[0].scrollIntoView(true);", startworld)
    driver.execute_script("arguments[0].click();", startworld)
    print("Clicked start")
    time.sleep(2)

except Exception as e:
    print(f"Error occurred(start): {e}")

driver.quit()
