from keyless_browser import session

# Replace with your own site or an authorized testing endpoint.
with session() as browser:
    page = browser.new_page()
    page.set_content("<h1>Hello from Keyless Browser</h1>")
    print(page.locator("h1").inner_text())
