import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, parse_qs
import re

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    )
}

# বাংলাদেশের টপ ৩০টি বেসরকারি প্রতিষ্ঠানের ক্যারিয়ার ও সার্কুলার লিংক
PRIVATE_SOURCES = [
    {"company": "Grameenphone", "url": "https://www.grameenphone.com/about/career", "mode": "html_list"},
    {"company": "Robi Axiata", "url": "https://www.robi.com.bd/en/personal/about-robi/careers", "mode": "html_list"},
    {"company": "Banglalink", "url": "https://careers.banglalink.net/", "mode": "html_list"},
    {"company": "bKash", "url": "https://www.bkash.com/en/about/career", "mode": "html_list"},
    {"company": "Nagad", "url": "https://nagad.com.bd/career/", "mode": "html_list"},
    {"company": "Pathao", "url": "https://pathao.com/careers/", "mode": "html_list"},
    {"company": "BRAC Bank", "url": "https://www.bracbank.com/en/career", "mode": "hybrid_pdf"},
    {"company": "Dutch-Bangla Bank (DBBL)", "url": "https://www.dutchbanglabank.com/career/career.html", "mode": "direct_pdf"},
    {"company": "The City Bank", "url": "https://www.thecitybank.com/career", "mode": "hybrid_pdf"},
    {"company": "Eastern Bank (EBL)", "url": "https://www.ebl.com.bd/career", "mode": "hybrid_pdf"},
    {"company": "Islami Bank Bangladesh", "url": "https://www.islamibankbd.com/career.php", "mode": "direct_pdf"},
    {"company": "Prime Bank", "url": "https://www.primebank.com.bd/career", "mode": "hybrid_pdf"},
    {"company": "Pubali Bank", "url": "https://www.pubalibankbd.com/career.php", "mode": "direct_pdf"},
    {"company": "Mutual Trust Bank (MTB)", "url": "https://www.mutualtrustbank.com/career/", "mode": "hybrid_pdf"},
    {"company": "Bank Asia", "url": "https://www.bankasia-bd.com/about/career", "mode": "direct_pdf"},
    {"company": "BRAC (NGO)", "url": "https://careers.brac.net/", "mode": "html_list"},
    {"company": "ASA Bangladesh", "url": "https://www.asa.org.bd/career", "mode": "direct_pdf"},
    {"company": "Save the Children BD", "url": "https://bangladesh.savethechildren.net/careers", "mode": "html_list"},
    {"company": "Square Pharmaceuticals", "url": "https://www.squarepharma.com.bd/career.php", "mode": "html_list"},
    {"company": "Beximco Pharmaceuticals", "url": "https://www.beximcopharma.com/careers", "mode": "html_list"},
    {"company": "Incepta Pharmaceuticals", "url": "https://www.inceptapharma.com/career.php", "mode": "html_list"},
    {"company": "Walton Hi-Tech Industries", "url": "https://waltonbd.com/career", "mode": "html_list"},
    {"company": "PRAN-RFL Group", "url": "https://www.pranrflgroup.com/career", "mode": "html_list"},
    {"company": "Bashundhara Group", "url": "https://www.bashundharagroup.com/career", "mode": "html_list"},
    {"company": "Akij Group", "url": "https://www.akij.net/career", "mode": "html_list"},
    {"company": "Unilever Bangladesh", "url": "https://careers.unilever.com/bangladesh", "mode": "html_list"},
    {"company": "BAT Bangladesh", "url": "https://careers.bat.com/", "mode": "html_list"},
    {"company": "Apex Footwear", "url": "https://www.apexfootwearltd.com/career", "mode": "html_list"},
    {"company": "Brain Station 23", "url": "https://brainstation-23.com/career/", "mode": "html_list"},
    {"company": "TigerIT Bangladesh", "url": "https://www.tigerit.com/career", "mode": "html_list"},
]

JOB_KEYWORD_RE = re.compile(
    r"(job|career|vacancy|recruit|circular|officer|engineer|manager|intern|apply|নিয়োগ|সার্কুলার)",
    re.IGNORECASE,
)


GOV_JOB_RE = re.compile(r"/jobs/government/\d+", re.IGNORECASE)


def scrape_teletalk_gov():
    url = "https://alljobs.teletalk.com.bd/jobs/government"
    jobs = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        print(f"[Teletalk] status={resp.status_code}, len={len(resp.text)}")
        if resp.status_code != 200:
            return jobs

        soup = BeautifulSoup(resp.text, "html.parser")
        seen_ids = set()

        for a in soup.find_all("a", href=True):
            detail_link = urljoin(url, a["href"].strip())
            parsed = urlparse(detail_link)
            if not GOV_JOB_RE.search(parsed.path):
                continue

            job_id = parse_qs(parsed.query).get("jobId", [None])[0]
            dedup_key = job_id or detail_link
            if dedup_key in seen_ids:
                continue
            seen_ids.add(dedup_key)

            card = a.find_parent("div")
            container = (card.find_parent("div") if card else None) or card
            lines = []
            if container:
                lines = [
                    " ".join(t.split())
                    for t in container.stripped_strings
                    if "view job" not in t.lower()
                ]

            org_name = lines[0] if lines else f"Government Org #{parsed.path.split('/')[-1]}"
            openings = next((ln for ln in lines if "openings" in ln.lower()), "")
            link_text = " ".join(a.get_text(" ", strip=True).split())
            title = (
                link_text
                if link_text and "view job" not in link_text.lower()
                else f"{org_name} - চলমান নিয়োগ বিজ্ঞপ্তি"
            )

            jobs.append({
                "company": org_name,
                "title": title,
                "category": "GOV",
                "type": "WEB",
                "detail_link": detail_link,
                "apply_link": detail_link,
                "summary": (
                    f"{openings} (Job ID: {job_id})। Teletalk AllJobs অফিসিয়াল পোর্টাল।"
                    if openings or job_id
                    else "Teletalk AllJobs অফিসিয়াল সরকারি চাকরির পোর্টাল।"
                ),
            })
    except Exception as e:
        print(f"Error scraping Teletalk: {e}")

    return jobs


def scrape_private_jobs():
    """৩০টি বেসরকারি পোর্টাল থেকে সরাসরি PDF অথবা HTML জব/বিস্তারিত লিংক সংগ্রহ করে"""
    jobs = []
    seen_urls = set()

    for source in PRIVATE_SOURCES:
        base_url = source["url"]
        company = source["company"]
        mode = source["mode"]
        extracted_count = 0

        try:
            resp = requests.get(base_url, headers=HEADERS, timeout=12)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "html.parser")

                # ১. ডাইরেক্ট PDF লিংক খোঁজা
                for a in soup.find_all("a", href=True):
                    raw_href = a["href"].strip()
                    full_url = urljoin(base_url, raw_href)
                    text = " ".join(a.get_text(" ", strip=True).split())

                    if ".pdf" in full_url.lower() and full_url not in seen_urls:
                        seen_urls.add(full_url)
                        jobs.append({
                            "company": company,
                            "title": (text[:110] if text else f"{company} - নিয়োগ বিজ্ঞপ্তি (PDF)"),
                            "category": "PRIVATE",
                            "type": "PDF",
                            "detail_link": full_url,
                            "apply_link": full_url,
                            "summary": f"{company}-এর সরাসরি অফিসিয়াল PDF সার্কুলার।",
                        })
                        extracted_count += 1
                        if extracted_count >= 3:
                            break

                # ২. System 1: জব লিস্ট থেকে বিস্তারিত লিংক খোঁজা
                if mode != "direct_pdf" and extracted_count < 3:
                    for a in soup.find_all("a", href=True):
                        raw_href = a["href"].strip()
                        if raw_href.startswith("#") or raw_href.startswith("mailto:") or raw_href.startswith("javascript:"):
                            continue
                        full_url = urljoin(base_url, raw_href)
                        text = " ".join(a.get_text(" ", strip=True).split())

                        if full_url == base_url or full_url in seen_urls:
                            continue
                        if len(text) < 6 or not JOB_KEYWORD_RE.search(f"{text} {full_url}"):
                            continue

                        seen_urls.add(full_url)
                        is_pdf = ".pdf" in full_url.lower()
                        jobs.append({
                            "company": company,
                            "title": text[:110],
                            "category": "PRIVATE",
                            "type": "PDF" if is_pdf else "WEB",
                            "detail_link": full_url,
                            "apply_link": base_url,
                            "summary": "সরাসরি PDF সার্কুলার।" if is_pdf else "বিস্তারিত লিংক খোলা হয়েছে; আবেদন মূল পোর্টালে।",
                        })
                        extracted_count += 1
                        if extracted_count >= 3:
                            break
        except Exception as e:
            print(f"Error scraping {company}: {e}")

        # ৩. Fallback: লাইভ স্ক্র্যাপে কিছু না মিললেও পোর্টাল কার্ড রাখবে (যাতে ৩০টি কোম্পানির লিংক সবসময় থাকে)
        if extracted_count == 0 and base_url not in seen_urls:
            seen_urls.add(base_url)
            is_pdf_portal = mode == "direct_pdf"
            jobs.append({
                "company": company,
                "title": f"{company} - ক্যারিয়ার ও সার্কুলার পোর্টাল",
                "category": "PRIVATE",
                "type": "PDF" if is_pdf_portal else "WEB",
                "detail_link": base_url,
                "apply_link": base_url,
                "summary": (
                    "PDF নোটিস সেকশন/পোর্টাল (প্রয়োজনে সরাসরি ভিজিট করুন)।"
                    if is_pdf_portal
                    else "অফিসিয়াল ক্যারিয়ার পেজ থেকে বিস্তারিত ও এপ্লাই লিংক দেখুন।"
                ),
            })

    return jobs


def scrape_all_jobs():
    all_jobs = []

    gov_jobs = scrape_teletalk_gov()
    if gov_jobs:
        all_jobs.extend(gov_jobs)
    else:
        all_jobs.append({
            "company": "Teletalk AllJobs (Gov)",
            "title": "সকল সরকারি চাকরির চলমান সার্কুলার",
            "category": "GOV",
            "type": "WEB",
            "detail_link": "https://alljobs.teletalk.com.bd/jobs/government",
            "apply_link": "https://alljobs.teletalk.com.bd/jobs/government",
            "summary": "Teletalk AllJobs অফিসিয়াল সরকারি চাকরির পোর্টাল।",
        })

    all_jobs.extend(scrape_private_jobs())
    return all_jobs
