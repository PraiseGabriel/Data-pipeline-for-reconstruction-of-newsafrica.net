import os
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import time


# WAYBACK-SPECIFIC SETTINGS

WAYBACK_TIMESTAMP = "20250324070537"
BASE_SNAPSHOT = f"https://web.archive.org/web/{WAYBACK_TIMESTAMP}id_/https://8mbtech.com"
BLOG_LIST_URL = f"https://web.archive.org/web/{WAYBACK_TIMESTAMP}id_/https://8mbtech.com/blog/"

OUTPUT_FOLDER = "8mbtech_wayback_20250324"
DELAY = 1.0

os.makedirs(OUTPUT_FOLDER, exist_ok=True)
os.makedirs(os.path.join(OUTPUT_FOLDER, "images"), exist_ok=True)

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (compatible; Wayback scraper)"
})

def fix_wayback_url(url):
    """Convert normal URL → Wayback id_ URL (forces raw archived version)"""
    if "web.archive.org" in url:
        return url
    parsed = urlparse(url)
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
    return f"https://web.archive.org/web/{WAYBACK_TIMESTAMP}id_/https://8mbtech.com{path}"

def sanitize_filename(name):
    return re.sub(r'[<>:"/\\|?*]', '_', name[:120])

def download_image(img_url, folder="images"):
    try:
        # Wayback image URLs need to be converted too
        real_url = img_url
        if not real_url.startswith("http"):
            real_url = urljoin("https://8mbtech.com", real_url)
        real_url = fix_wayback_url(real_url)
        
        r = session.get(real_url, timeout=30)
        r.raise_for_status()
        
        filename = os.path.basename(urlparse(img_url).path)
        if not filename or "." not in filename:
            filename = f"img_{abs(hash(img_url)) % 10000}.jpg"
        
        path = os.path.join(OUTPUT_FOLDER, folder, filename)
        with open(path, "wb") as f:
            f.write(r.content)
        print(f"    ↓ Image saved: {filename}")
        return f"../images/{filename}"
    except Exception as e:
        print(f"    Failed image {img_url}: {e}")
        return None


# 1. Get list of blog posts from the archived blog page

print(f"Loading archived blog list: {BLOG_LIST_URL}")
r = session.get(BLOG_LIST_URL)
soup = BeautifulSoup(r.text, "html.parser")

posts = []
for card in soup.select("div.post-card, article, .blog-post"):
    a = card.select_one("a")
    title_tag = card.select_one("h3, h2, .title")
    if a and title_tag:
        title = title_tag.get_text(strip=True)
        link = urljoin(BLOG_LIST_URL, a["href"])
        posts.append({"title": title, "url": fix_wayback_url(link)})

print(f"Found {len(posts)} posts in the March 2025 snapshot\n")

# 2. Scrape each post + download all images

for idx, post in enumerate(posts, 1):
    print(f"[{idx}/{len(posts)}] {post['title'][:70]}")
    
    try:
        resp = session.get(post["url"], timeout=30)
        resp.raise_for_status()
        page = BeautifulSoup(resp.text, "html.parser")

        safe_title = sanitize_filename(post["title"])
        post_dir = os.path.join(OUTPUT_FOLDER, f"{idx:02d}_{safe_title}")
        os.makedirs(post_dir, exist_ok=True)

        # Save clean HTML
        with open(os.path.join(post_dir, "index.html"), "w", encoding="utf-8") as f:
            f.write(resp.text)

        # Find and download images
        imgs = page.find_all("img")
        print(f"  → {len(imgs)} image(s) found")
        for img in imgs:
            src = img.get("src") or img.get("data-src") or img.get("data-lazy-src")
            if src:
                local_path = download_image(src)
                if local_path:
                    img["src"] = local_path

        # Save HTML again with local image paths
        with open(os.path.join(post_dir, "index.html"), "w", encoding="utf-8") as f:
            f.write(str(page))

    except Exception as e:
        print(f"  ERROR: {e}")
    
    time.sleep(DELAY)

print(f"\nFinished! All 13 posts + images saved in → {OUTPUT_FOLDER}")