import time
import json
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException

class GoogleFormsConnector:
    def __init__(self):
        self.driver = None

    def _get_driver(self):
        """Get or create a Chrome browser instance."""
        if self.driver is not None:
            try:
                # Check if browser is still alive
                self.driver.title
                return self.driver
            except Exception:
                self.driver = None

        chrome_options = Options()
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        # Keep browser open after script ends so user can see it or submit manually
        chrome_options.add_experimental_option("detach", True)

        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        return self.driver

    def read_form(self, url: str):
        """Read a Google Form and extract its questions."""
        try:
            driver = self._get_driver()
            driver.get(url)
            time.sleep(4) # Wait for form to fully render

            questions = []
            
            # Google form items (questions) are usually grouped in div[role="listitem"]
            items = driver.find_elements(By.CSS_SELECTOR, 'div[role="listitem"]')
            
            for i, item in enumerate(items):
                try:
                    # Find the question title
                    headings = item.find_elements(By.CSS_SELECTOR, '[role="heading"]')
                    title = headings[0].text if headings else f"Question {i+1}"
                    
                    q_type = "unknown"
                    options = []
                    
                    # Detect input type based on visible elements
                    if item.find_elements(By.CSS_SELECTOR, 'input[type="text"], input[type="email"], input[type="number"], input[type="url"]'):
                        q_type = "short_text"
                    elif item.find_elements(By.CSS_SELECTOR, 'textarea'):
                        q_type = "long_text"
                    elif item.find_elements(By.CSS_SELECTOR, 'div[role="radio"]'):
                        q_type = "radio"
                        for rad in item.find_elements(By.CSS_SELECTOR, 'div[role="radio"]'):
                            val = rad.get_attribute("data-value") or rad.text
                            if val: options.append(val)
                    elif item.find_elements(By.CSS_SELECTOR, 'div[role="checkbox"]'):
                        q_type = "checkbox"
                        for chk in item.find_elements(By.CSS_SELECTOR, 'div[role="checkbox"]'):
                            val = chk.get_attribute("data-value") or chk.text
                            if val: options.append(val)
                    elif item.find_elements(By.CSS_SELECTOR, 'div[role="listbox"]'):
                        q_type = "dropdown"
                        options = ["(Dropdown options hidden until clicked)"]
                        
                    questions.append({
                        "title": title,
                        "type": q_type,
                        "options": options
                    })
                except Exception:
                    continue
                    
            if not questions:
                return {"error": "Could not parse questions. Make sure this is a valid, public Google Form link."}
                
            form_title = ""
            try:
                form_title = driver.find_element(By.CSS_SELECTOR, 'div[role="heading"][aria-level="1"]').text
            except Exception:
                form_title = driver.title

            return {
                "form_title": form_title,
                "questions": questions,
                "message": "Form parsed successfully. You can now use fill_google_form with a JSON object mapping these titles to your answers."
            }
        except Exception as e:
            return {"error": f"Failed to read form: {str(e)}"}

    def fill_form(self, url: str, answers_json: str, submit: bool = False):
        """Fill out a Google Form based on a JSON dictionary of answers."""
        try:
            answers = json.loads(answers_json)
        except Exception:
            return {"error": "answers_json must be a valid JSON string. Example: '{\"Name\": \"John\", \"Age\": \"25\"}'"}

        try:
            driver = self._get_driver()
            
            # Only navigate if we aren't already on the page
            if url not in driver.current_url:
                driver.get(url)
                time.sleep(4)
                
            items = driver.find_elements(By.CSS_SELECTOR, 'div[role="listitem"]')
            filled_count = 0
            
            for item in items:
                try:
                    headings = item.find_elements(By.CSS_SELECTOR, '[role="heading"]')
                    title = headings[0].text if headings else ""
                    
                    # Find matching answer (case-insensitive, partial match on the question title)
                    ans = None
                    for k, v in answers.items():
                        if k.lower() in title.lower():
                            ans = v
                            break
                            
                    if ans is None:
                        continue
                        
                    # 1. Fill short text inputs
                    text_inputs = item.find_elements(By.CSS_SELECTOR, 'input[type="text"], input[type="email"], input[type="number"], input[type="url"]')
                    if text_inputs:
                        # Sometimes clear() doesn't work well on Google Forms, so we send keys directly
                        text_inputs[0].clear()
                        text_inputs[0].send_keys(str(ans))
                        filled_count += 1
                        continue
                        
                    # 2. Fill long textareas
                    textareas = item.find_elements(By.CSS_SELECTOR, 'textarea')
                    if textareas:
                        textareas[0].clear()
                        textareas[0].send_keys(str(ans))
                        filled_count += 1
                        continue
                        
                    # 3. Fill radio buttons
                    radios = item.find_elements(By.CSS_SELECTOR, 'div[role="radio"]')
                    if radios:
                        for rad in radios:
                            val = rad.get_attribute("data-value") or rad.text
                            if val and str(ans).lower() in val.lower():
                                # Use JavaScript click to bypass overlay interception issues
                                driver.execute_script("arguments[0].click();", rad)
                                filled_count += 1
                                break # only one radio can be selected
                        continue
                        
                    # 4. Fill checkboxes
                    checkboxes = item.find_elements(By.CSS_SELECTOR, 'div[role="checkbox"]')
                    if checkboxes:
                        # Allow ans to be a list for multiple selections, or a single string
                        ans_list = ans if isinstance(ans, list) else [str(ans)]
                        for chk in checkboxes:
                            val = chk.get_attribute("data-value") or chk.text
                            if val and any(str(a).lower() in val.lower() for a in ans_list):
                                driver.execute_script("arguments[0].click();", chk)
                                filled_count += 1
                        continue
                        
                    # 5. Fill dropdowns
                    listbox = item.find_elements(By.CSS_SELECTOR, 'div[role="listbox"]')
                    if listbox:
                        # Click the dropdown to open it
                        driver.execute_script("arguments[0].click();", listbox[0])
                        time.sleep(1.5) # Wait for animation
                        
                        # Options are usually appended to the end of the body in a new container
                        options = driver.find_elements(By.CSS_SELECTOR, 'div[role="option"]')
                        for opt in options:
                            val = opt.get_attribute("data-value") or opt.text
                            if val and str(ans).lower() in val.lower() and val != "Choose":
                                driver.execute_script("arguments[0].click();", opt)
                                filled_count += 1
                                break
                        continue

                except Exception as e:
                    print(f"Error filling specific item: {e}")
                    continue
                    
            msg = f"Successfully filled {filled_count} fields."
            
            # Submit the form if requested
            if submit:
                try:
                    time.sleep(1)
                    # Look for a button containing the text 'Submit'
                    submit_btn = driver.find_element(By.XPATH, "//span[contains(text(), 'Submit')]/ancestor::div[@role='button']")
                    driver.execute_script("arguments[0].click();", submit_btn)
                    msg += " Form submitted."
                except Exception:
                    msg += " Could not find Submit button. You may need to submit manually."
                    
            return {"status": "success", "message": msg}
            
        except Exception as e:
            return {"error": f"Failed to fill form: {str(e)}"}
            
    def close_browser(self):
        """Close the Google Forms browser."""
        try:
            if self.driver:
                self.driver.quit()
                self.driver = None
            return {"message": "Google Forms browser closed."}
        except Exception as e:
            return {"error": f"Failed to close browser: {str(e)}"}
