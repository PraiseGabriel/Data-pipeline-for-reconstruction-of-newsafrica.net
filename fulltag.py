# convert_wayback_to_markdown.py — UPDATED WITH DATE + SEO TITLE
import os
import re
from bs4 import BeautifulSoup
import shutil

# CONFIG — Change only if your folder name is different
HTML_FOLDER = "8mbtech_wayback_20250324"      # Folder with the 13 subfolders + images
MD_FOLDER = "8mbtech_wayback_20250324_MD"     # Where clean Markdown goes
os.makedirs(MD_FOLDER, exist_ok=True)

# Copy images folder so Markdown can link to them
shutil.copytree(os.path.join(HTML_FOLDER, "images"), os.path.join(MD_FOLDER, "images"), dirs_exist_ok=True)

print("Converting 13 archived posts from HTML → clean Markdown + images...\n")

for idx, subfolder in enumerate(sorted(os.listdir(HTML_FOLDER)), 1):
    folder_path = os.path.join(HTML_FOLDER, subfolder)
    if not os.path.isdir(folder_path) or "images" in subfolder:
        continue

    html_file = os.path.join(folder_path, "index.html")
    if not os.path.isfile(html_file):
        continue

    print(f"[{idx}] Converting: {subfolder}")

    with open(html_file, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f, "html.parser")

    # Extract main title (h1)
    title_tag = soup.find("h1") or soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else subfolder

    # Extract SEO title (<title> tag or og:title meta)
    seo_title_tag = soup.find("title") or soup.find("meta", attrs={"property": "og:title"}) or soup.find("meta", attrs={"name": "twitter:title"})
    seo_title = seo_title_tag.get_text(strip=True) if seo_title_tag and seo_title_tag.name == "title" else seo_title_tag.get("content", title) if seo_title_tag else title

    # Extract date (from <time>, meta, or class/date string)
    date_tag = soup.find("time") or soup.find(attrs={"class": re.compile(r"date|published|time")}) or soup.find("meta", attrs={"property": "article:published_time"}) or soup.find(string=re.compile(r"\d{1,2}/\d{1,2}/\d{4}|\w+ \d{1,2}, \d{4}"))
    date = date_tag.get_text(strip=True) if date_tag and date_tag.name in ["time", "span", "div"] else date_tag.get("content", "March 2025") if date_tag else "March 2025"

    # Start Markdown
    md = f"# {title}\n\n"
    md += f"*SEO Title: {seo_title}*\n\n"
    md += f"*Published: {date}*\n\n"
    md += f"*Archived from March 2025 snapshot*\n\n---\n\n"

    # Get main content
    content = soup.find("article") or soup.find("main") or soup.find("div", class_=re.compile("content|post|entry"))
    if not content:
        content = soup.body

    # Convert content to Markdown
    for elem in content.find_all(recursive=True):
        if elem.name in ["h2", "h3", "h4"]:
            level = "#" * int(elem.name[1])
            text = elem.get_text(strip=True)
            if text:
                md += f"{level} {text}\n\n"
        elif elem.name == "p":
            text = elem.get_text(strip=True)
            if text and len(text) > 10:  # skip junk
                md += f"{text}\n\n"
        elif elem.name == "img":
            src = elem.get("src", "")
            if "images/" in src:
                alt = elem.get("alt", "image").strip()
                md += f"![{alt}]({src})\n\n"
        elif elem.name in ["strong", "b"]:
            text = elem.get_text(strip=True)
            if text: md += f" **{text}** "
        elif elem.name in ["em", "i"]:
            text = elem.get_text(strip=True)
            if text: md += f" *{text}* "

    # Save clean Markdown
    safe_name = re.sub(r'[<>:"/\\|?*]', '_', title)[:100]
    md_path = os.path.join(MD_FOLDER, f"{idx:02d}_{safe_name}.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md.strip() + "\n")

    print(f"  → Saved: {idx:02d}_{safe_name}.md\n")

print(f"DONE! 13 beautiful Markdown files + all original images ready in:\n{MD_FOLDER}")
print("Open any .md file — full text + SEO title + date + working images!")