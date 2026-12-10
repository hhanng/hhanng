"""Fetch GitHub profile stats via the GraphQL API and render the glow cards.

Usage: GITHUB_TOKEN=... python3 scripts/fetch_stats.py <username> <out_dir>
"""
import json, os, sys, urllib.request
from collections import OrderedDict
from datetime import date

sys.path.insert(0, os.path.dirname(__file__))
from render_cards import render

API = "https://api.github.com/graphql"
EXCLUDED_LANGUAGES = {"HTML", "CSS", "SCSS", "Less"}  # markup/styling, not programming languages
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

def gql(query, variables):
    req = urllib.request.Request(API, data=json.dumps({"query": query, "variables": variables}).encode(),
                                 headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}",
                                          "Content-Type": "application/json", "User-Agent": "profile-cards"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(f"GraphQL error: {body['errors']}")
    return body["data"]

SUMMARY = """query($login:String!){ user(login:$login){
  publicRepos: repositories(privacy:PUBLIC){ totalCount }
  repositoriesContributedTo(first:1, includeUserRepositories:true, contributionTypes:[COMMIT,PULL_REQUEST,ISSUE,REPOSITORY]){ totalCount }
  contributionsCollection{
    totalCommitContributions totalPullRequestContributions totalIssueContributions
    contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount contributionLevel weekday } } }
  } } }"""

REPOS = """query($login:String!, $after:String){ user(login:$login){
  repositories(first:100, after:$after, ownerAffiliations:OWNER, isFork:false, privacy:PUBLIC){
    pageInfo{ hasNextPage endCursor }
    nodes{ stargazerCount languages(first:10, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{ name } } } }
  } } }"""

def main(login, out):
    u = gql(SUMMARY, {"login": login})["user"]
    cc = u["contributionsCollection"]

    stars, langs, after = 0, {}, None
    while True:
        page = gql(REPOS, {"login": login, "after": after})["user"]["repositories"]
        for repo in page["nodes"]:
            stars += repo["stargazerCount"]
            for e in repo["languages"]["edges"]:
                if e["node"]["name"] in EXCLUDED_LANGUAGES:
                    continue
                langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        after = page["pageInfo"]["endCursor"]

    monthly = OrderedDict()
    for week in cc["contributionCalendar"]["weeks"]:
        for day in week["contributionDays"]:
            y, m, _ = day["date"].split("-")
            monthly[(y, m)] = monthly.get((y, m), 0) + day["contributionCount"]
    months = [(MONTHS[int(m) - 1], v) for (y, m), v in list(monthly.items())[-13:]]

    weeks = [[[day["date"], day["contributionCount"], day["contributionLevel"], day["weekday"]]
              for day in week["contributionDays"]] for week in cc["contributionCalendar"]["weeks"]]

    top = sorted(langs.items(), key=lambda kv: -kv[1])[:5] or [("None", 1)]
    data = {
        "stars": stars,
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "contributed": u["repositoriesContributedTo"]["totalCount"],
        "repos": u["publicRepos"]["totalCount"],
        "contributions": cc["contributionCalendar"]["totalContributions"],
        "languages": [[n, s] for n, s in top],
        "monthly": months,
    }
    print(json.dumps(data, indent=1))
    data["weeks"] = weeks
    render(data, "glow", out)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
