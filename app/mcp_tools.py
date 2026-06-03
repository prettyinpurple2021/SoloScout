import requests
import urllib.parse
from bs4 import BeautifulSoup

def trends_search(query: str) -> str:
    """Searches public digital channels and communities to identify real-time trends or discussions.
    
    Args:
        query: The search term or topic to query (e.g., 'freelancer billing frustrations').
        
    Returns:
        A formatted list of search results representing trends, titles, snippets, and source links.
    """
    url = "https://lite.duckduckgo.com/lite/"
    headers = {
        "User-Agent": "SoloScout/1.0.0 (by /u/SoloSuccess) Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    }
    try:
        r = requests.post(url, data={"q": query}, headers=headers, timeout=10)
        if r.status_code != 200:
            return f"Error: Failed to fetch search results. HTTP {r.status_code}"
            
        soup = BeautifulSoup(r.text, "html.parser")
        results = []
        links = soup.find_all("a", class_="result-link")
        
        for link in links:
            title = link.text.strip()
            href = link.get("href", "")
            
            # Extract actual destination URL from DDG redirect
            if href.startswith("//"):
                href = "https:" + href
            elif "/l/?" in href:
                parsed = urllib.parse.urlparse(href)
                qs = urllib.parse.parse_qs(parsed.query)
                if "uddg" in qs:
                    href = qs["uddg"][0]
                    
            parent_tr = link.find_parent("tr")
            snippet = ""
            if parent_tr:
                snippet_tr = parent_tr.find_next_sibling("tr")
                if snippet_tr and snippet_tr.find("td", class_="result-snippet"):
                    snippet = snippet_tr.find("td", class_="result-snippet").text.strip()
                    
            results.append(f"Title: {title}\nURL: {href}\nSnippet: {snippet}\n---")
            
        if not results:
            return "No trends or discussions found for the query."
            
        return "\n".join(results[:10])
    except Exception as e:
        return f"Error: Exception occurred while fetching trends: {str(e)}"


def web_scraper(url: str) -> str:
    """Scrapes a public web page or forum thread and extracts its core text, removing boilerplate headers, footers, and scripts.
    
    Args:
        url: The absolute HTTP/HTTPS URL of the web page to scrape.
        
    Returns:
        The cleaned, markdown-friendly text content of the web page.
    """
    headers = {
        "User-Agent": "SoloScout/1.0.0 (by /u/SoloSuccess) Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    }
    try:
        r = requests.get(url, headers=headers, timeout=10)
        if r.status_code != 200:
            return f"Error: Failed to scrape URL. HTTP Status Code: {r.status_code}"
            
        soup = BeautifulSoup(r.text, "html.parser")
        
        # Strip scripts, styles, forms, headers, footers, sidebars, and navigation
        for s in soup(["script", "style", "nav", "footer", "header", "aside", "form"]):
            s.decompose()
            
        lines = []
        for elem in soup.recursive_child_generator():
            if elem.name in ["h1", "h2", "h3", "h4", "h5", "h6"]:
                txt = elem.text.strip()
                if txt:
                    lines.append(f"\n### {txt}\n")
            elif elem.name == "p":
                txt = elem.text.strip()
                if txt:
                    lines.append(f"\n{txt}\n")
            elif elem.name == "li":
                txt = elem.text.strip()
                if txt:
                    lines.append(f"- {txt}")
                    
        # Fallback to pure text extraction if structure-based lines failed
        if not lines:
            text = soup.get_text()
            clean_lines = [line.strip() for line in text.splitlines() if line.strip()]
            return "\n".join(clean_lines)
            
        return "\n".join(lines)
    except Exception as e:
        return f"Error: Exception occurred while scraping: {str(e)}"


def google_grounding(pain_point: str) -> str:
    """Grounds a validated user pain point by searching Google for existing software, SaaS products, or services addressing this issue.
    
    Args:
        pain_point: A description of the user frustration or problem statement.
        
    Returns:
        A list of current products or workarounds found on the web, useful for competitor analysis.
    """
    # Append commercial intent keywords to find solutions or lack thereof
    query = f"{pain_point} software SaaS product workaround"
    url = "https://lite.duckduckgo.com/lite/"
    headers = {
        "User-Agent": "SoloScout/1.0.0 (by /u/SoloSuccess) Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    }
    try:
        r = requests.post(url, data={"q": query}, headers=headers, timeout=10)
        if r.status_code != 200:
            return f"Error: Grounding search failed. HTTP {r.status_code}"
            
        soup = BeautifulSoup(r.text, "html.parser")
        results = []
        links = soup.find_all("a", class_="result-link")
        
        for link in links:
            title = link.text.strip()
            href = link.get("href", "")
            
            if href.startswith("//"):
                href = "https:" + href
            elif "/l/?" in href:
                parsed = urllib.parse.urlparse(href)
                qs = urllib.parse.parse_qs(parsed.query)
                if "uddg" in qs:
                    href = qs["uddg"][0]
                    
            parent_tr = link.find_parent("tr")
            snippet = ""
            if parent_tr:
                snippet_tr = parent_tr.find_next_sibling("tr")
                if snippet_tr and snippet_tr.find("td", class_="result-snippet"):
                    snippet = snippet_tr.find("td", class_="result-snippet").text.strip()
                    
            results.append(f"Product/Competitor: {title}\nURL: {href}\nDescription: {snippet}\n---")
            
        if not results:
            return "No existing SaaS products or competitive tools were explicitly found in search grounding."
            
        return "\n".join(results[:8])
    except Exception as e:
        return f"Error: Exception occurred during grounding: {str(e)}"
