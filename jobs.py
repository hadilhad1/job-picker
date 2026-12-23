import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

ROLES = ["devops", "cloud engineer", "site reliability engineer"]
PLACES = ["Kerala", "Bangalore", ""]  # "" means anywhere in India
SKIP_TITLE = re.compile(r"senior|\bsr\b|lead|principal|manager|architect|head|intern", re.I)
YEARS = re.compile(r"(\d+)\s*(?:\+|-|–|to)?\s*\d*\s*\+?\s*(?:years|yrs)", re.I)
SEEN_FILE = "seen_jobs.json"
MAX_JOBS = 10


def search(role, place):
    params = {
        "app_id": os.environ["ADZUNA_APP_ID"].strip(),
        "app_key": os.environ["ADZUNA_APP_KEY"].strip(),
        "title_only": role,
        "max_days_old": 3,
        "sort_by": "date",
        "results_per_page": 50,
    }
    if place:
        params["where"] = place
    url = "https://api.adzuna.com/v1/api/jobs/in/search/1?" + urllib.parse.urlencode(params)
    for attempt in range(1, 5):
        try:
            time.sleep(3)  # go slowly between searches
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r)["results"]
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == 4:
                raise SystemExit(f"Adzuna error {e.code}: {e.read().decode()[:500]}")
            time.sleep(20 * attempt)


def suitable(job):
    if SKIP_TITLE.search(job["title"]):
        return False
    years = YEARS.search(job.get("description", ""))
    return not years or int(years.group(1)) <= 3


def clean(text):
    text = re.sub(r"<[^>]+>", "", text)
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", "-")


def main():
    try:
        with open(SEEN_FILE) as f:
            seen = json.load(f)
    except FileNotFoundError:
        seen = []

    picked = {}
    for place in PLACES:
        for role in ROLES:
            for job in search(role, place):
                key = str(job["id"])
                if key not in seen and suitable(job) and len(picked) < MAX_JOBS:
                    picked[key] = job

    if picked:
        lines = [f"*{len(picked)} new DevOps / Cloud jobs*"]
        for job in picked.values():
            company = job.get("company", {}).get("display_name", "Company not listed")
            location = job.get("location", {}).get("display_name", "India")
            lines.append(
                f"• <{job['redirect_url']}|{clean(job['title'])}>\n"
                f"   {clean(company)}, {clean(location)}"
            )
        lines.append("_Jobs by Adzuna_")
        text = "\n".join(lines)
    else:
        text = "No new DevOps / Cloud jobs found today."

    req = urllib.request.Request(
        os.environ["SLACK_WEBHOOK_URL"].strip(),
        data=json.dumps({"text": text, "unfurl_links": False}).encode(),
        headers={"Content-Type": "application/json"},
    )
    urllib.request.urlopen(req, timeout=30)

    with open(SEEN_FILE, "w") as f:
        json.dump((seen + list(picked))[-1000:], f)


if __name__ == "__main__":
    main()
