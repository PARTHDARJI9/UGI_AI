from logs.logger import logger
import time

class BrowserAssistant:
    def __init__(self):
        self.driver = None

    def _init_driver(self):
        if not self.driver:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
            chrome_options = Options()
            # chrome_options.add_argument("--headless") # Let it be visible so user sees what is happening
            chrome_options.add_argument("--disable-gpu")
            try:
                self.driver = webdriver.Chrome(options=chrome_options)
            except Exception as e:
                logger.error(f"Failed to init Selenium driver: {e}")

    def open_url(self, url: str) -> str:
        self._init_driver()
        if not self.driver:
            return "Failed to open browser."
        try:
            if not url.startswith("http"):
                url = "https://" + url
            self.driver.get(url)
            return f"Opened {url}"
        except Exception as e:
            logger.error(f"Error opening URL: {e}")
            return f"Error: {e}"

    def read_page(self) -> str:
        if not self.driver:
            return "Browser is not open."
        try:
            from selenium.webdriver.common.by import By
            body = self.driver.find_element(By.TAG_NAME, "body")
            text = body.text
            # Truncate to first 2000 chars to avoid prompt overflow
            return text[:2000]
        except Exception as e:
            logger.error(f"Error reading page: {e}")
            return f"Error: {e}"

    def close(self):
        if self.driver:
            self.driver.quit()
            self.driver = None
            
browser_assistant = BrowserAssistant()
