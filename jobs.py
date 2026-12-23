import json
import os
import re
import urllib.request

URL = "https://remotive.com/api/remote-jobs"
ROLES = re.compile(r"devops|cloud|site reliability|\bsre\b|platform engineer|infrastructure", re.I)
PLACES = re.compile(r"india|worldwide|anywhere|\basia\b|apac", re.I)
SKIP_TITLE = re.compile(r"senior|\bsr\b|staff|lead|principal|manager|architect|head|director|intern\b", re.I)
YEARS = re.compile(r"(\d+)\s*(?:\+|-|–|to)?\s*\d*\s*\+?\s*(?:years|yrs)", re.I)
SEEN_FILE = "seen_jobs.json"
MAX_JOBS = 10


def suitable(job):
    if not ROLES.search(job["title"]) or SKIP_TITLE.search(job["title"]):
        return False
    if not PLACES.search(job.get("candidate_required_location", "")):
        return False
    years = YEARS.search(job.get("description", ""))
    return not years or int(years.group(1)) <= 3


def clean(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", "-")


def main():
    try:
        with open(SEEN_FILE) as f:
            seen = json.load(f)
    except FileNotFoundError:
        seen = []

    request = urllib.request.Request(URL, headers={"User-Agent": "personal-job-alert"})
    with urllib.request.urlopen(request, timeout=60) as r:
        jobs = json.load(r)["jobs"]

    picked = [j for j in jobs if f"remotive-{j['id']}" not in seen and suitable(j)][:MAX_JOBS]

    if picked:
        lines = [f"*{len(picked)} new remote DevOps / Cloud jobs*"]
        for job in picked:
            lines.append(
                f"• <{job['url']}|{clean(job['title'])}>\n"
                f"   {clean(job['company_name'])}, {clean(job['candidate_required_location'])}"
            )
        lines.append("_Source: Remotive_")
        text = "\n".join(lines)
    else:
        text = "No new remote DevOps / Cloud jobs found today."

    req = urllib.request.Request(
        os.environ["SLACK_WEBHOOK_URL"].strip(),
        data=json.dumps({"text": text, "unfurl_links": False}).encode(),
        headers={"Content-Type": "application/json"},
    )
    urllib.request.urlopen(req, timeout=30)

    with open(SEEN_FILE, "w") as f:
        json.dump((seen + [f"remotive-{j['id']}" for j in picked])[-1000:], f)


if __name__ == "__main__":
    main()
