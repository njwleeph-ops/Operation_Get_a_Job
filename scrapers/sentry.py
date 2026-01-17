"""
Handles scraping from user set 'dream jobs' websits in 'dreams.txt'.
"""

import asyncio
import os

import pandas as pd
from playwright.async_api import async_playwright

GOOD_KEYWORDS = ["/jobs/", "/role/", "/careers/", "/positions/"]
BAD_KEYWORDS = ["/blog/", "/about", "/team", "/contact", "/privacy"]


def save_to_csv(data_list: list) -> None:
    os.makedirs("data", exist_ok=True)
    df = pd.DataFrame(data_list)
    file_path = "data/raw_jobs.csv"
    df.to_csv(file_path, mode='a', index=False, header=not os.path.exists(file_path))
    print(f"Stored {len(data_list)} roles in {file_path}")


async def run_sentry():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        if not os.path.exists("scrapers/dreams.txt"):
            print("Error: dreams.txt not found.")
            return

        with open("scrapers/dreams.txt", "r") as f:
            sites = [line.strip() for line in f if line.strip()]
        
        results = []
        for site in sites:
            print(f"Sentry visiting: {site}")
            
            try:
                await page.goto(site, wait_until="networkidle")
                hrefs = await page.eval_on_selector_all("a", "elements => elements.map(e => e.href)")

                job_links = [l for l in set(hrefs) if any(k in l for k in GOOD_KEYWORDS) and not any(k in l for k in BAD_KEYWORDS)]

                for job_url in job_links[:10]:
                    await page.goto(job_url, wait_until="networkidle")
                    content = await page.inner_text("body")
                    results.append({"source": "sentry", "url": job_url, "description": content})
            except Exception as e:
                print(f"Failed {site}: {e}")

        if results:
            save_to_csv(results)
        await browser.close()

if __name__ == "__main__":
    asyncio.run(run_sentry())
    
