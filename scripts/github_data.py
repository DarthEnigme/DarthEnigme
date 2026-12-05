"""Fetch the GitHub data the profile cards are drawn from."""
import datetime as dt
import json
import os
import urllib.request

LOGIN = os.environ.get("GH_LOGIN", "DarthEnigme")
TOKEN = os.environ["GITHUB_TOKEN"]


def gql(query, **variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "User-Agent": "profile-cards"},
    )
    with urllib.request.urlopen(req) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    return body["data"]["user"]


MAIN = """query($login:String!){user(login:$login){
  createdAt followers{totalCount} pullRequests{totalCount} issues{totalCount}
  repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100){
    totalCount nodes{stargazerCount
      languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}
  contributionsCollection{totalCommitContributions restrictedContributionsCount
    contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""

YEAR = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
  contributionsCollection(from:$from,to:$to){
    contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""


def days_of(calendar):
    return [d for w in calendar["weeks"] for d in w["contributionDays"]]


def fetch():
    user = gql(MAIN, login=LOGIN)
    now = dt.datetime.now(dt.timezone.utc)
    counts = {}
    for year in range(int(user["createdAt"][:4]), now.year + 1):
        end = min(dt.datetime(year, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc), now)
        cal = gql(YEAR, login=LOGIN, **{"from": f"{year}-01-01T00:00:00Z", "to": end.isoformat()})
        for d in days_of(cal["contributionsCollection"]["contributionCalendar"]):
            counts[d["date"]] = d["contributionCount"]
    return user, counts, now.date()


def streaks(counts, today):
    longest = run = 0
    for _, c in sorted(counts.items()):
        run = run + 1 if c else 0
        longest = max(longest, run)
    day = today if counts.get(today.isoformat(), 0) else today - dt.timedelta(days=1)
    current = 0
    while counts.get(day.isoformat(), 0):
        current += 1
        day -= dt.timedelta(days=1)
    return current, longest


def top_languages(user, n=6):
    """[(name, share)] for the n biggest languages across own public repos."""
    sizes = {}
    for repo in user["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    total = sum(sizes.values()) or 1
    return [(k, v / total) for k, v in sorted(sizes.items(), key=lambda kv: -kv[1])[:n]]
