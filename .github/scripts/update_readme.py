#!/usr/bin/env python3
# Refresh dynamic sections in the profile README:
#   <!-- recent-projects:start ... end -->  : repo terakhir yang di-push
#   <!-- recent-activity:start ... end -->  : aktivitas publik terakhir
# Dijalankan oleh .github/workflows/update-readme.yml dengan GH_TOKEN bawaan.

import json
import os
import re
import sys
import urllib.request

API = "https://api.github.com"
USER = os.environ.get("GH_USER", "manggalabp17")
TOKEN = os.environ.get("GH_TOKEN", "")
EXCLUDE = {USER}  # repo profil (nama = username) bukan "proyek"


def api(url):
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + TOKEN,
        "Accept": "application/vnd.github+json",
        "User-Agent": "readme-refresh",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def fmt_repo(r):
    line = "- [" + r["full_name"] + "](" + r["html_url"] + ")"
    desc = (r.get("description") or "").strip()
    if desc:
        line += " - " + desc
    return line


def fmt_event(e):
    t = e["type"]
    repo = e["repo"]["name"]
    url = "https://github.com/" + repo
    p = e.get("payload", {})
    if t == "PushEvent":
        n = len(p.get("commits", []))
        return "- Pushed " + str(n) + " commit(s) to [" + repo + "](" + url + ")"
    if t == "PullRequestEvent":
        pr = p.get("pull_request", {})
        act = p.get("action", "")
        if act == "closed" and pr.get("merged"):
            act = "merged"
        num = str(pr.get("number", "?"))
        link = url + "/pull/" + num
        title = (pr.get("title") or "").strip()
        label = "#" + num + (": " + title if title else "")
        return ("- Pull request " + act + ": [" + label + "](" + link +
                ") on [" + repo + "](" + url + ")")
    if t == "IssuesEvent":
        i = p.get("issue", {})
        act = p.get("action", "")
        num = str(i.get("number", "?"))
        link = i.get("html_url") or (url + "/issues/" + num)
        title = (i.get("title") or "").strip()
        label = "#" + num + (": " + title if title else "")
        return ("- Issue " + act + ": [" + label + "](" + link +
                ") on [" + repo + "](" + url + ")")
    if t == "CreateEvent":
        return "- Created " + p.get("ref_type", "repository") + " in [" + repo + "](" + url + ")"
    if t == "WatchEvent":
        return "- Starred [" + repo + "](" + url + ")"
    return None


def replace_section(text, marker, new_body):
    pattern = re.compile(
        r"(<!-- " + marker + r":start -->\n)(.*?)(<!-- " + marker + r":end -->)",
        re.S,
    )
    if not pattern.search(text):
        print("marker '" + marker + "' tidak ditemukan - dilewati")
        return text
    return pattern.sub(lambda m: m.group(1) + new_body + "\n" + m.group(3), text)


def main():
    try:
        text = open("README.md", encoding="utf-8").read()
    except FileNotFoundError:
        sys.exit("README.md tidak ditemukan")

    repos = [r for r in
             api(API + "/users/" + USER + "/repos?sort=pushed&per_page=10")
             if r["name"] not in EXCLUDE][:5]
    projects_md = "\n".join(fmt_repo(r) for r in repos) or \
        "- _No public projects yet._"

    try:
        events = api(API + "/users/" + USER + "/events/public?per_page=30")
    except Exception as e:
        events = []
        print("events API gagal:", e)
    lines = [fmt_event(e) for e in events]
    lines = [x for x in lines if x][:5]
    activity_md = "\n".join(lines) or "- _No recent public activity._"

    new_text = replace_section(text, "recent-projects", projects_md)
    new_text = replace_section(new_text, "recent-activity", activity_md)

    if new_text != text:
        open("README.md", "w", encoding="utf-8").write(new_text)
        print("README.md diperbarui")
    else:
        print("tidak ada perubahan")


main()
