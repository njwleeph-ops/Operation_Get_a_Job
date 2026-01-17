"""
Scraper that crawls through google search engine using advanced search queries.
"""

import asyncio
import os
import urllib.parse

import pandas as pd
from playwright.async_api import async_playwright

GREEN_FLAGS = ["python", "sql", "excel", "analyst", "engineer", "entry level", "new graduate", "remote", "simulation", "C++", "Early Career"]
RED_FLAGS = ["senior", "lead", "principal", "5+ years", "10+ years", "manager", "director", "professional experience", "clearance required"]
MIN_SCORE_THRESHOLD = 1  # Must have at least 3 green flags to save


def save_to_csv(data_list):
    os.makedirs("data", exist_ok=True)
    df = pd.DataFrame(data_list)
    file_path = "data/jobs_raw.csv"
    df.to_csv(file_path, mode='a', index=False, header=not os.path.exists(file_path))


async def process_description(text):
    text_lower = text.lower()

    for flag in RED_FLAGS:
        if flag in text_lower:
            return None, 0

    score = 0
    matches = []
    for flag in GREEN_FLAGS:
        if flag in text_lower and flag not in matches:
            score += 1
            matches.append(flag)

    return (text, score) if score >= MIN_SCORE_THRESHOLD else (None, 0)


async def run_bloodhound():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        platforms = ["site:lever.co", "site:greenhouse.io", "site:myworkdayjobs.com"]
        keywords = ["engineer", "early_career", "new_grad"] # Use double quotes for exact phrases
        
        all_job_links = []

        for site in platforms:
            for word in keywords:
                # Create a simple query: site:lever.co "data analyst" "junior"
                query = f'{site} {keywords}'
                encoded_query = urllib.parse.quote(query)
                search_url = f"https://duckduckgo.com/?q={encoded_query}&ia=web"
            
                print(f"Searching: {query}")
                await page.goto(search_url)
                await page.wait_for_timeout(3000) # Give it a second to load links

                # Grab all links on the page
                hrefs = await page.eval_on_selector_all("a", "elements => elements.map(e => e.href)")
            
                # Filter for links that actually belong to the job board (not DDG ads/help)
                for link in hrefs:
                    if any(domain in link for domain in ["lever.co", "greenhouse.io", "myworkdayjobs.com"]):
                        all_job_links.append(link)

        # Remove duplicates
        all_job_links = list(set(all_job_links))
        print(f" Total links gathered: {len(all_job_links)}")

        for url in all_job_links:
            try:
                # Dynamic wait: Workday is slow, Lever/Greenhouse are fast
                wait_type = "networkidle" if "myworkdayjobs.com" in url else "domcontentloaded"
        
                await page.goto(url, wait_until=wait_type, timeout=60000)
        
                # Get the page text
                raw_body = await page.inner_text("body")
        
                # YOUR UNIQUE COUNTER LOGIC
                content, score = await process_description(raw_body)
        
                if content:
                    results.append({
                        "url": url, 
                        "score": score, 
                        "description": content[:2000]
                    })
                    print(f"    Match! Score: {score} | {url}")
                else:
                    print(f"    Skip: Low score or Red Flag at {url}")
            except Exception as e:
                print(f"   ⚠️ Error scanning {url}: {e}")
                continue

        # 3. SAVE EVERYTHING
        if results:
            save_to_csv(results)



if __name__ == "__main__":
    asyncio.run(run_bloodhound())
