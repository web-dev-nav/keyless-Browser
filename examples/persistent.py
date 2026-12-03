from keyless_browser import session

with session(profile="demo", headless=False) as browser:
    page = browser.pages[0] if browser.pages else browser.new_page()
    page.goto("https://example.com")
    input("Press Enter to close the browser: ")
