"""Debug script to find the correct WhatsApp Web selectors."""
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from pathlib import Path

profile_dir = str(Path(__file__).resolve().parent / "whatsapp_profile")

chrome_options = Options()
chrome_options.add_argument(f"--user-data-dir={profile_dir}")
chrome_options.add_argument("--profile-directory=Default")
chrome_options.add_experimental_option("detach", True)

service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=chrome_options)

driver.get("https://web.whatsapp.com")
print("Waiting 15 seconds for WhatsApp to load...")
time.sleep(15)

print("\n=== PAGE TITLE ===")
print(driver.title)

print("\n=== ALL contenteditable ELEMENTS ===")
editables = driver.find_elements(By.CSS_SELECTOR, '[contenteditable="true"]')
for i, elem in enumerate(editables):
    attrs = driver.execute_script("""
        var el = arguments[0];
        var attrs = {};
        for (var i = 0; i < el.attributes.length; i++) {
            attrs[el.attributes[i].name] = el.attributes[i].value;
        }
        return attrs;
    """, elem)
    print(f"\n  [{i}] Tag: {elem.tag_name}")
    print(f"      Attrs: {attrs}")
    print(f"      Text: '{elem.text[:50]}'" if elem.text else "      Text: (empty)")

print("\n=== ELEMENT WITH id='side' ===")
try:
    side = driver.find_element(By.ID, "side")
    print(f"  Found! Tag: {side.tag_name}, displayed: {side.is_displayed()}")
except:
    print("  NOT FOUND")

print("\n=== ELEMENT WITH id='pane-side' ===")
try:
    pane = driver.find_element(By.ID, "pane-side")
    print(f"  Found! Tag: {pane.tag_name}, displayed: {pane.is_displayed()}")
except:
    print("  NOT FOUND")

print("\n=== FOOTER ELEMENTS ===")
footers = driver.find_elements(By.TAG_NAME, "footer")
for i, f in enumerate(footers):
    print(f"  [{i}] Footer displayed: {f.is_displayed()}")
    inner_editables = f.find_elements(By.CSS_SELECTOR, '[contenteditable="true"]')
    print(f"      Inner editables: {len(inner_editables)}")

print("\n=== ALL [role='textbox'] ELEMENTS ===")
textboxes = driver.find_elements(By.CSS_SELECTOR, '[role="textbox"]')
for i, tb in enumerate(textboxes):
    attrs = driver.execute_script("""
        var el = arguments[0];
        var attrs = {};
        for (var i = 0; i < el.attributes.length; i++) {
            attrs[el.attributes[i].name] = el.attributes[i].value;
        }
        return attrs;
    """, tb)
    print(f"  [{i}] Tag: {tb.tag_name}, Attrs: {attrs}")

print("\n=== ALL [data-testid] containing 'search' ===")
search_elems = driver.find_elements(By.CSS_SELECTOR, '[data-testid*="search"]')
for i, s in enumerate(search_elems):
    print(f"  [{i}] Tag: {s.tag_name}, data-testid: {s.get_attribute('data-testid')}")

print("\n=== ALL [data-testid] containing 'compose' ===")
compose_elems = driver.find_elements(By.CSS_SELECTOR, '[data-testid*="compose"]')
for i, c in enumerate(compose_elems):
    print(f"  [{i}] Tag: {c.tag_name}, data-testid: {c.get_attribute('data-testid')}")

print("\n\nDone! Copy the output above and share it.")
