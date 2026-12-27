import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import re

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}

def scrape_teletalk_gov():
    """alljobs.teletalk.com.bd/jobs/government থেকে সব সরকারি চাকরির কার্ড সংগ্রহ করে"""
    url = "https://alljobs.teletalk.com.bd/jobs/government"
    jobs = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        if resp.status_code != 200:
            print(f"Teletalk status code: {resp.status_code}")
            return jobs

        soup = BeautifulSoup(resp.text, "html.parser")
        
        # প্রতিটি প্রতিষ্ঠানের কার্ড থেকে লিংক ও নাম খোঁজা (View job বাটনের লিংক ধরে)
        view_links = soup.find_all("a", string=re.compile(r"View\s*job", re.IGNORECASE))
        
        for link in view_links:
            href = link.get("href")
            if not href:
                continue
            detail_link = urljoin(url, href)
            
            # কার্ডের ভেতর থেকে প্রতিষ্ঠানের নাম ও Openings বের করা
            card = link.find_parent("div")
            org_name = "Government Organization"
            openings = ""
            
            if card:
                # উপরের প্যারেন্ট ডিভে পুরো কার্ডটি থাকে
                full_card = card.find_parent("div") or card
                text_lines = [t.strip() for t in full_card.stripped_strings if t.strip() and "View job" not in t]
                if text_lines:
                    org_name = text_lines[0]
                for line in text_lines:
                    if "Openings" in line:
                        openings = line
                        break

            jobs.append({
                "company": org_name,
                "title": f"{org_name} - চলমান নিয়োগ বিজ্ঞপ্তি",
                "category": "GOV",           # সরকারি ক্যাটাগরি
                "type": "WEB",
                "detail_link": detail_link,
                "apply_link": detail_link,
                "summary": f"{openings if openings else 'বিস্তারিত পদসংখ্যা দেখতে ভিজিট করুন'}। Teletalk AllJobs অফিসিয়াল পোর্টাল।"
            })
    except Exception as e:
        print(f"Error scraping Teletalk: {e}")

    return jobs

# অন্যান্য বেসরকারি কোম্পানি বা PDF সোর্স এখানে যুক্ত করবেন
PRIVATE_SOURCES = [
    {
        "company": "Example Corp BD",
        "category": "PRIVATE",
        "type": "html_list",
        "url": "https://example.com/careers",
        "item_selector": ".job-item",
        "title_selector": "h2 a",
        "link_selector": "h2 a",
        "apply_selector": ".apply-btn"
    },
    {
        "company": "Example Bank BD",
        "category": "PRIVATE",
        "type": "direct_pdf",
        "url": "https://examplebank.com/career-notices",
        "item_selector": "table tr",
        "title_selector": "a",
        "link_selector": "a"
    }
]

def scrape_private_jobs():
    jobs = []
    for source in PRIVATE_SOURCES:
        try:
            resp = requests.get(source["url"], headers=HEADERS, timeout=12)
            if resp.status_code != 200:
                continue
            soup = BeautifulSoup(resp.text, "html.parser")
            items = soup.select(source["item_selector"])
            
            for item in items[:15]:
                title_el = item.select_one(source["title_selector"])
                link_el = item.select_one(source["link_selector"])
                if not title_el or not link_el or not link_el.has_attr("href"):
                    continue
                
                title = title_el.get_text(strip=True)
                raw_link = link_el["href"]
                full_link = urljoin(source["url"], raw_link)
                is_pdf = source["type"] == "direct_pdf" or ".pdf" in raw_link.lower()
                
                jobs.append({
                    "company": source["company"],
                    "title": title,
                    "category": source["category"],
                    "type": "PDF" if is_pdf else "WEB",
                    "detail_link": full_link,
                    "apply_link": full_link,
                    "summary": "সরাসরি অফিসিয়াল পিডিএফ সার্কুলার।" if is_pdf else "বিস্তারিত জানতে মূল লিংকে যান।"
                })
        except Exception as e:
            print(f"Error scraping {source['company']}: {e}")
    return jobs

def scrape_all_jobs():
    all_jobs = []
    
    # ১. সরকারি চাকরি (Teletalk)
    gov_jobs = scrape_teletalk_gov()
    all_jobs.extend(gov_jobs)
    
    # ২. বেসরকারি চাকরি
    private_jobs = scrape_private_jobs()
    all_jobs.extend(private_jobs)
    
    # যদি কোনো কারণে লাইভ সাইট ব্লক করে বা ডেমো দেখতে চান
    if not gov_jobs:
        all_jobs.append({
            "company": "Anti-Corruption Commission (ACC)",
            "title": "ACC - চলমান নিয়োগ বিজ্ঞপ্তি (Demo)",
            "category": "GOV",
            "type": "WEB",
            "detail_link": "https://alljobs.teletalk.com.bd/jobs/government",
            "apply_link": "https://alljobs.teletalk.com.bd/jobs/government",
            "summary": "Openings: 8। Teletalk AllJobs অফিসিয়াল পোর্টাল।"
        })
    if not private_jobs:
        all_jobs.append({
            "company": "Grameenphone (Demo)",
            "title": "Software Engineer - Backend",
            "category": "PRIVATE",
            "type": "WEB",
            "detail_link": "https://www.grameenphone.com/about/career",
            "apply_link": "https://www.grameenphone.com/about/career",
            "summary": "বেসরকারি প্রতিষ্ঠানের ক্যারিয়ার পেজ থেকে সংগৃহীত।"
        })
        
    return all_jobs
