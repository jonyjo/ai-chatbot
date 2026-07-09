import asyncio
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
import chromadb
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")
client = chromadb.PersistentClient(path="./chroma_db")
collection = client.get_or_create_collection("docs")

CHUNK_SIZE = 800

def chunk_text(text, size=CHUNK_SIZE):
    paragraphs = text.split("\n")
    chunks = []
    chunk = ""
    for para in paragraphs:
        if len(chunk) + len(para) < size:
            chunk += " " + para
        else:
            chunks.append(chunk.strip())
            chunk = para
    if chunk:
        chunks.append(chunk.strip())
    return chunks

async def crawl(url):
    print("Crawling:", url)
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(url, wait_until="networkidle")
        html = await page.content()
        await browser.close()

    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = "\n".join([line.strip() for line in soup.get_text(separator="\n").split("\n") if len(line.strip()) > 30])
    print("TEXT LENGTH:", len(text))
    return chunk_text(text)

async def ingest(url):
    chunks = await crawl(url)
    embeddings = model.encode(chunks)
    for i, chunk in enumerate(chunks):
        collection.add(
            documents=[chunk],
            embeddings=[embeddings[i].tolist()],
            ids=[f"url-{i}"]
        )
    print("Ingested", len(chunks), "chunks")

if __name__ == "__main__":
    import sys
    url = sys.argv[1] if len(sys.argv) > 1 else "https://gearloop.com"
    asyncio.run(ingest(url))