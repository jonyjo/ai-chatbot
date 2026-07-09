from bs4 import BeautifulSoup
import httpx

from app.utils.logging import get_logger

logger = get_logger("services.web_crawler")


class WebCrawler:
    """Robust web crawler with Playwright + HTTP fallback."""
    async def crawl(self, url: str) -> str:
        """Crawl a URL and return clean text content."""
        logger.info("Crawling URL: %s", url)
        html = ""

        try:
            from playwright.async_api import async_playwright

            async with async_playwright() as p:
                browser = await p.chromium.launch(
                    headless=True,
                    args=[
                        "--no-sandbox",
                        "--disable-blink-features=AutomationControlled",
                        "--disable-dev-shm-usage"
                    ]
                )

                page = await browser.new_page(
                    viewport={"width": 1920, "height": 1080},
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36"
                )

                # Anti-detection
                await page.add_init_script("""
                    Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                    Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3]});
                """)

                await page.goto(url, wait_until="networkidle", timeout=45000)
                
                # Scroll to load dynamic content
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await page.wait_for_timeout(2000)
                
                # Get all text content including meta tags
                html = await page.content()
                
                # Also extract meta description and other important tags
                meta_description = await page.evaluate("""() => {
                    const meta = document.querySelector('meta[name="description"]');
                    return meta ? meta.getAttribute('content') : '';
                }""")
                
                if meta_description:
                    logger.info(f"Meta description: {meta_description[:200]}")
                
                await browser.close()
                
                logger.info("Playwright succeeded — HTML length: %d", len(html))

        except Exception as e:
            logger.warning("Playwright failed: %s. Trying HTTPX fallback...", e)
            try:
                import httpx
                headers = {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                }
                async with httpx.AsyncClient(
                    timeout=30.0, 
                    follow_redirects=True, 
                    headers=headers
                ) as client:
                    response = await client.get(url)
                    response.raise_for_status()
                    html = response.text
                    logger.info("HTTPX fallback succeeded — HTML length: %d", len(html))
            except Exception as http_e:
                logger.error("Both scrapers failed: %s", http_e)
                raise

        if not html or len(html) < 500:
            raise ValueError(f"Failed to retrieve meaningful content from {url}")

        # ── Extract clean text with better structure ──
        soup = BeautifulSoup(html, "html.parser")

        # Remove unwanted tags
        for tag in soup(["script", "style", "noscript", "header", "footer", "nav", "iframe", "svg"]):
            tag.decompose()

        # Extract important sections
        important_sections = []
        
        # Get main content areas
        for selector in ['main', 'article', '.content', '#content', '.main-content']:
            section = soup.select_one(selector)
            if section:
                important_sections.append(section.get_text(separator="\n", strip=True))
        
        # If no main sections found, get all text
        if not important_sections:
            # Get text with better structure
            for element in soup.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'li']):
                text = element.get_text(strip=True)
                if len(text) > 30:
                    important_sections.append(text)
        else:
            # Also add headings and lists from the whole page
            for element in soup.find_all(['h1', 'h2', 'h3', 'h4', 'li', 'p']):
                text = element.get_text(strip=True)
                if len(text) > 30 and text not in '\n'.join(important_sections):
                    important_sections.append(text)

        text = '\n\n'.join(important_sections)

        # Fallback if too little text
        if len(text.strip()) < 200:
            logger.warning("Low text yield, using lenient extraction")
            text = soup.get_text(separator=" ", strip=True)
            text = " ".join(w for w in text.split() if len(w) > 2)

        logger.info("Final extracted text length: %d characters", len(text))
        return text