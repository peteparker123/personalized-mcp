import time
import os
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
from webdriver_manager.chrome import ChromeDriverManager


class WhatsAppConnector:
    def __init__(self):
        self.driver = None
        self.profile_dir = str(Path(__file__).resolve().parent / "whatsapp_profile")

    def _get_driver(self):
        """Get or create a Chrome browser instance with persistent profile."""
        if self.driver is not None:
            try:
                self.driver.title
                return self.driver
            except Exception:
                self.driver = None

        chrome_options = Options()
        chrome_options.add_argument(f"--user-data-dir={self.profile_dir}")
        chrome_options.add_argument("--profile-directory=Default")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_experimental_option("detach", True)

        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        return self.driver

    def _ensure_whatsapp_loaded(self, driver):
        """Make sure WhatsApp Web is open and loaded."""
        if "web.whatsapp.com" not in driver.current_url:
            driver.get("https://web.whatsapp.com")
        
        WebDriverWait(driver, 60).until(
            EC.presence_of_element_located((By.ID, "side"))
        )
        time.sleep(2)

    def _find_search_box(self, driver):
        """Find the search box (now an <input> element in newer WhatsApp Web)."""
        selectors = [
            (By.CSS_SELECTOR, 'input[data-tab="3"]'),
            (By.CSS_SELECTOR, 'input[role="textbox"][placeholder*="Search"]'),
            (By.CSS_SELECTOR, '#side input[type="text"]'),
            (By.CSS_SELECTOR, 'div[data-testid="chat-list-search-container"] input'),
            (By.CSS_SELECTOR, 'input[placeholder="Search or start a new chat"]'),
            # Fallback to old-style contenteditable div
            (By.CSS_SELECTOR, 'div[contenteditable="true"][data-tab="3"]'),
            (By.CSS_SELECTOR, '#side div[contenteditable="true"]'),
        ]
        
        for by, selector in selectors:
            try:
                elem = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((by, selector))
                )
                return elem
            except (TimeoutException, StaleElementReferenceException):
                continue
        
        raise Exception("Could not find the WhatsApp search box.")

    def _find_message_box(self, driver):
        """Find the message input box in the chat area."""
        selectors = [
            # New style: input element
            (By.CSS_SELECTOR, 'input[data-tab="10"]'),
            (By.CSS_SELECTOR, 'footer input[type="text"]'),
            # Old style: contenteditable div
            (By.CSS_SELECTOR, 'div[contenteditable="true"][data-tab="10"]'),
            (By.CSS_SELECTOR, 'footer div[contenteditable="true"]'),
            (By.CSS_SELECTOR, 'div[title="Type a message"]'),
            (By.XPATH, '//footer//div[@contenteditable="true"]'),
            (By.XPATH, '//div[@data-testid="conversation-compose-box-input"]'),
            # Generic fallback: any textbox/input in the main panel (not the side panel)
            (By.CSS_SELECTOR, 'div#main footer [role="textbox"]'),
            (By.CSS_SELECTOR, '#main footer input'),
            (By.CSS_SELECTOR, '#main div[contenteditable="true"]'),
        ]
        
        for by, selector in selectors:
            try:
                elem = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((by, selector))
                )
                return elem
            except (TimeoutException, StaleElementReferenceException):
                continue
        
        raise Exception("Could not find the WhatsApp message input box. Make sure a chat is open.")

    def _click_contact(self, driver, contact_name):
        """Find and click on a contact from search results."""
        selectors = [
            (By.XPATH, f'//span[@title="{contact_name}"]'),
            (By.XPATH, f'//span[contains(@title, "{contact_name}")]'),
            (By.XPATH, f'//span[contains(text(), "{contact_name}")]'),
        ]
        
        for by, selector in selectors:
            try:
                contact = WebDriverWait(driver, 8).until(
                    EC.element_to_be_clickable((by, selector))
                )
                contact.click()
                return True
            except (TimeoutException, StaleElementReferenceException):
                continue
        
        return False

    def _type_in_element(self, elem, text):
        """Type text into an element, handling both input and contenteditable."""
        tag = elem.tag_name.lower()
        if tag == "input":
            elem.clear()
            elem.send_keys(text)
        else:
            # contenteditable div
            elem.click()
            elem.send_keys(Keys.CONTROL + "a")
            elem.send_keys(Keys.DELETE)
            time.sleep(0.3)
            elem.send_keys(text)

    def open_whatsapp(self):
        """Open WhatsApp Web. First time will require QR code scan."""
        try:
            driver = self._get_driver()
            driver.get("https://web.whatsapp.com")
            time.sleep(10)
            
            try:
                driver.find_element(By.ID, "side")
                return {
                    "status": "ready",
                    "message": "WhatsApp Web is open and logged in! You can now send and read messages."
                }
            except Exception:
                return {
                    "status": "qr_required",
                    "message": "WhatsApp Web opened! Please scan the QR code with your phone to log in."
                }
        except Exception as e:
            return {"error": f"Failed to open WhatsApp Web: {str(e)}"}

    def send_message(self, contact_name: str, message: str):
        """Send a WhatsApp message to a specific contact or group."""
        try:
            driver = self._get_driver()
            self._ensure_whatsapp_loaded(driver)

            # Find and use the search box
            search_box = self._find_search_box(driver)
            search_box.click()
            time.sleep(1)
            self._type_in_element(search_box, contact_name)
            time.sleep(3)

            # Click on the matching contact
            if not self._click_contact(driver, contact_name):
                return {"error": f"Contact '{contact_name}' not found. Make sure the name matches exactly as it appears in WhatsApp."}
            
            time.sleep(2)

            # Find the message input box
            message_box = self._find_message_box(driver)
            message_box.click()
            time.sleep(0.5)

            # Type the message
            tag = message_box.tag_name.lower()
            lines = message.split('\n')
            for i, line in enumerate(lines):
                message_box.send_keys(line)
                if i < len(lines) - 1:
                    message_box.send_keys(Keys.SHIFT + Keys.ENTER)

            time.sleep(0.5)
            message_box.send_keys(Keys.ENTER)
            time.sleep(2)

            return {
                "status": "success",
                "message": f"Message sent to '{contact_name}' successfully!",
                "content": message
            }

        except Exception as e:
            return {"error": f"Failed to send message: {str(e)}"}

    def read_recent_messages(self, contact_name: str, count: int = 10):
        """Read recent messages from a specific contact or group."""
        try:
            driver = self._get_driver()
            self._ensure_whatsapp_loaded(driver)

            # Search for the contact
            search_box = self._find_search_box(driver)
            search_box.click()
            time.sleep(1)
            self._type_in_element(search_box, contact_name)
            time.sleep(3)

            # Click on the contact
            if not self._click_contact(driver, contact_name):
                return {"error": f"Contact '{contact_name}' not found."}

            time.sleep(3)

            # Scrape the visible messages
            messages = []
            message_selectors = [
                'div.message-in, div.message-out',
                'div[data-testid="msg-container"]',
                'div[class*="message-in"], div[class*="message-out"]',
            ]
            
            for selector in message_selectors:
                messages = driver.find_elements(By.CSS_SELECTOR, selector)
                if messages:
                    break

            chat_messages = []
            for msg in messages[-count:]:
                try:
                    text = ""
                    text_selectors = [
                        'span.selectable-text',
                        'span[data-testid="msg-text"]',
                        'div.copyable-text span',
                    ]
                    for ts in text_selectors:
                        text_elems = msg.find_elements(By.CSS_SELECTOR, ts)
                        if text_elems:
                            text = text_elems[0].text
                            break
                    
                    if not text:
                        continue

                    msg_class = msg.get_attribute("class") or ""
                    direction = "received" if "message-in" in msg_class else "sent"

                    timestamp = ""
                    time_selectors = [
                        'span[data-testid="msg-meta"] span',
                        'div[data-testid="msg-meta"] span',
                    ]
                    for ts in time_selectors:
                        time_elems = msg.find_elements(By.CSS_SELECTOR, ts)
                        if time_elems:
                            timestamp = time_elems[0].text
                            break

                    chat_messages.append({
                        "direction": direction,
                        "text": text,
                        "time": timestamp
                    })
                except (StaleElementReferenceException, Exception):
                    continue

            if not chat_messages:
                return {"message": f"No text messages found in the recent chat with '{contact_name}'."}

            return {
                "contact": contact_name,
                "message_count": len(chat_messages),
                "messages": chat_messages
            }

        except Exception as e:
            return {"error": f"Failed to read messages: {str(e)}"}

    def check_unread_chats(self):
        """Check for unread messages across all chats."""
        try:
            driver = self._get_driver()
            self._ensure_whatsapp_loaded(driver)
            time.sleep(3)

            unread_chats = []
            
            chat_selectors = [
                'div[data-testid="cell-frame-container"]',
                '#pane-side > div > div > div > div',
            ]
            
            chat_items = []
            for selector in chat_selectors:
                chat_items = driver.find_elements(By.CSS_SELECTOR, selector)
                if chat_items:
                    break
            
            for chat in chat_items:
                try:
                    badge_selectors = [
                        'span[data-testid="icon-unread-count"]',
                        'span[aria-label*="unread"]',
                    ]
                    
                    badge = None
                    for bs in badge_selectors:
                        badges = chat.find_elements(By.CSS_SELECTOR, bs)
                        if badges:
                            badge = badges[0]
                            break
                    
                    if not badge:
                        continue
                    
                    unread_count = badge.text or "1"
                    
                    name_elem = chat.find_elements(By.CSS_SELECTOR, 'span[title]')
                    contact = name_elem[0].get_attribute("title") if name_elem else "Unknown"
                    
                    unread_chats.append({
                        "contact": contact,
                        "unread_count": unread_count,
                    })
                except (StaleElementReferenceException, Exception):
                    continue

            if not unread_chats:
                return {"message": "No unread messages! You're all caught up."}

            return {
                "total_unread_chats": len(unread_chats),
                "chats": unread_chats
            }

        except Exception as e:
            return {"error": f"Failed to check unread messages: {str(e)}"}

    def close_browser(self):
        """Close the WhatsApp Web browser."""
        try:
            if self.driver:
                self.driver.quit()
                self.driver = None
            return {"message": "WhatsApp Web browser closed."}
        except Exception as e:
            return {"error": f"Failed to close browser: {str(e)}"}
