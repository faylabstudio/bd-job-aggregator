from flask import Flask, jsonify, make_response
from apscheduler.schedulers.background import BackgroundScheduler
from scraper import scrape_all_jobs
from datetime import datetime
import os
import time
import atexit

app = Flask(__name__)

# চূড়ান্ত Cloudflare ডোমেইন পাওয়ার পর নিচের ভ্যালুতে শুধু সেই ডোমেইনটি দিন (যেমন: https://bd-jobs.pages.dev)
ALLOWED_ORIGIN = os.getenv("ALLOWED_ORIGIN", "*")

CACHE = {
    "jobs": [],
    "last_updated_ts": 0,
    "last_updated_str": "এখনও আপডেট হয়নি",
}

TEN_HOURS_IN_SECONDS = 10 * 60 * 60  # 36,000 সেকেন্ড (১০ ঘণ্টা)


def update_jobs_cache():
    print(f"[{datetime.now()}] ১০ ঘণ্টার শিডিউল অনুযায়ী ডাটা আপডেট শুরু হয়েছে...")
    new_jobs = scrape_all_jobs()
    CACHE["jobs"] = new_jobs
    CACHE["last_updated_ts"] = time.time()
    CACHE["last_updated_str"] = datetime.now().strftime("%d %b %Y, %I:%M %p")
    print(f"[{datetime.now()}] আপডেট সম্পন্ন! মোট জব: {len(new_jobs)}")


# সার্ভার চালু হলেই প্রথমবার ক্যাশ লোড করবে
update_jobs_cache()

# ব্যাকগ্রাউন্ড শিডিউলার: প্রতি ১০ ঘণ্টা পর পর অটো আপডেট
scheduler = BackgroundScheduler()
scheduler.add_job(func=update_jobs_cache, trigger="interval", hours=10)
scheduler.start()
atexit.register(lambda: scheduler.shutdown())


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = ALLOWED_ORIGIN
    response.headers["Access-Control-Allow-Methods"] = "GET, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response


@app.route("/api/jobs", methods=["GET", "OPTIONS"])
def api_jobs():
    if not CACHE["jobs"] or (time.time() - CACHE["last_updated_ts"] > TEN_HOURS_IN_SECONDS):
        update_jobs_cache()

    return jsonify({
        "status": "success",
        "total": len(CACHE["jobs"]),
        "last_updated": CACHE["last_updated_str"],
        "jobs": CACHE["jobs"],
    })


@app.route("/api/refresh", methods=["GET", "OPTIONS"])
def api_refresh():
    update_jobs_cache()
    return jsonify({
        "status": "success",
        "total": len(CACHE["jobs"]),
        "last_updated": CACHE["last_updated_str"],
        "jobs": CACHE["jobs"],
    })


@app.route("/health", methods=["GET"])
def health():
    return make_response(jsonify({"status": "ok"}), 200)


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port)
