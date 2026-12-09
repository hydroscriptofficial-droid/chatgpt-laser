class BrowserAgent:
    def search(self, query):
        raise NotImplementedError("Web search is not implemented.")

    def open_page(self, url):
        raise NotImplementedError("Browser navigation is not implemented.")

    def extract_text(self, page):
        raise NotImplementedError("Page reader is not implemented.")
