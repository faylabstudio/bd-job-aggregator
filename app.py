from flask import Flask, render_template, jsonify
from apscheduler.schedulers.background import BackgroundScheduler
from scraper import scrape_all_jobs
from datetime import datetime
import time
import atexit

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="templates",
    static_url_path="/templates-assets"
)


# ডাটা ক্যাশ স্টোরেজ
CACHE = {
    "jobs": [],
    "last_updated_ts": 0,
    "last_updated_str": "এখনও আপডেট হয়নি"
}

TEN_HOURS_IN_SECONDS = 10 * 60 * 60  # 36,000 সেকেন্ড (১০ ঘণ্টা)

def update_jobs_cache():
    print(f"[{datetime.now()}] ১০ ঘণ্টার শিডিউল অনুযায়ী ডাটা আপডেট শুরু হয়েছে...")
    new_jobs = scrape_all_jobs()
    CACHE["jobs"] = new_jobs
    CACHE["last_updated_ts"] = time.time()
    CACHE["last_updated_str"] = datetime.now().strftime("%d %b %Y, %I:%M %p")
    print(f"[{datetime.now()}] আপডেট সম্পন্ন! মোট জব: {len(new_jobs)}")

# সার্ভার চালু হওয়ার সাথে সাথে প্রথমবার ডাটা লোড করবে
update_jobs_cache()

# ব্যাকগ্রাউন্ড শিডিউলার: প্রতি ১০ ঘণ্টা পর পর অটো আপডেট
scheduler = BackgroundScheduler()
scheduler.add_job(func=update_jobs_cache, trigger="interval", hours=10)
scheduler.start()
atexit.register(lambda: scheduler.shutdown())

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/jobs")
def api_jobs():
    # যদি কোনো কারণে ক্যাশ ১০ ঘণ্টার বেশি পুরনো হয়ে থাকে তবে আপডেট করবে
    if not CACHE["jobs"] or (time.time() - CACHE["last_updated_ts"] > TEN_HOURS_IN_SECONDS):
        update_jobs_cache()
        
    return jsonify({
        "status": "success",
        "total": len(CACHE["jobs"]),
        "last_updated": CACHE["last_updated_str"],
        "jobs": CACHE["jobs"]
    })

@app.route("/api/refresh")
def api_refresh():
    """প্রয়োজনে ম্যানুয়ালি সাথে সাথে রিফ্রেশ করার জন্য"""
    update_jobs_cache()
    return jsonify({
        "status": "success",
        "total": len(CACHE["jobs"]),
        "last_updated": CACHE["last_updated_str"],
        "jobs": CACHE["jobs"]
    })

if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=5000)
