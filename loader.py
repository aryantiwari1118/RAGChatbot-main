import time
import requests
from bs4 import BeautifulSoup
from dataclasses import dataclass
from typing import List, Dict
 
@dataclass
class SimpleDocument:
    page_content: str
    metadata: Dict[str, str]
 
class ConfluenceWebLoader:
    def __init__(self, urls: List[str], timeout: int = 20):
        self.urls = urls
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "Confluence-RAG-Chatbot/1.0"})
 
    def _extract_text(self, html: str):
        soup = BeautifulSoup(html, "html.parser")
        title = soup.find("title").get_text(strip=True) if soup.find("title") else "Untitled"
 
        candidates = [
            {"id": "main-content"},
            {"class_": "ak-renderer-document"},
            {"class_": "wiki-content"},
            {"class_": "content-wrapper"},
            {"class_": "ia-legacy-content"},
            {"id": "content"},
        ]
        content = ""
        for kw in candidates:
            container = soup.find("div", **kw)
            if container:
                content = container.get_text(separator="\n", strip=True)
                break
 
        if not content:
            for tag in soup(["script", "style", "nav", "header", "footer", "noscript"]):
                tag.decompose()
            content = soup.get_text(separator="\n", strip=True)
 
        return title, content
 
    def load(self) -> List[SimpleDocument]:
        docs = []
        total_start = time.perf_counter()
        print(f"[Loader] Starting to fetch {len(self.urls)} Confluence pages...")
 
        for url in self.urls:
            start = time.perf_counter()
            try:
                r = self.session.get(url, timeout=self.timeout)
                r.raise_for_status()
                title, content = self._extract_text(r.text)
                docs.append(SimpleDocument(page_content=content, metadata={"source": url, "title": title}))
                elapsed = time.perf_counter() - start
                print(f"[Loader]  Loaded '{title}' from {url} in {elapsed:.2f} seconds")
            except Exception as e:
                elapsed = time.perf_counter() - start
                error_msg = f"Error loading page: {e}"
                docs.append(SimpleDocument(page_content=error_msg, metadata={"source": url, "title": "Error"}))
                print(f"[Loader]  Failed to load {url} in {elapsed:.2f} seconds — {e}")
 
        total_elapsed = time.perf_counter() - total_start
        print(f"[Loader] Finished loading {len(docs)} documents in {total_elapsed:.2f} seconds total.")
 
        return docs
 
# Hard‑code your Confluence page(s) here
def load_confluence_docs():
    urls = [
     
       "https://www.zaproxy.org/getting-started/"

        # "https://confluence.example.com/display/SPACE/Page+Title",
    ]
    loader = ConfluenceWebLoader(urls)
    return loader.load()

 