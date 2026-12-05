import re
import httpx


async def verify_or_find_github_repo(
    candidate_url: str | None,
    search_query: str,
) -> dict:
    """Verify a candidate GitHub URL via GitHub REST API or find a real top-starred reference repo."""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "CareerX-AI-Platform",
    }

    async with httpx.AsyncClient(timeout=6.0) as client:
        # 1. Verify candidate URL if LLM supplied one
        if candidate_url:
            match = re.match(
                r"^https?://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git|/.*)?$",
                candidate_url.strip(),
            )
            if match:
                owner, repo = match.group(1), match.group(2)
                try:
                    resp = await client.get(
                        f"https://api.github.com/repos/{owner}/{repo}",
                        headers=headers,
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        return {
                            "verified": True,
                            "repo_name": data.get("full_name", f"{owner}/{repo}"),
                            "url": data.get("html_url", f"https://github.com/{owner}/{repo}"),
                            "stars": int(data.get("stargazers_count", 0)),
                        }
                except httpx.HTTPError:
                    pass

        # 2. Search GitHub for a real verified reference repository matching the project topic
        if search_query.strip():
            try:
                resp = await client.get(
                    "https://api.github.com/search/repositories",
                    params={
                        "q": search_query.strip(),
                        "sort": "stars",
                        "order": "desc",
                        "per_page": 1,
                    },
                    headers=headers,
                )
                if resp.status_code == 200:
                    items = resp.json().get("items") or []
                    if items:
                        top = items[0]
                        return {
                            "verified": True,
                            "repo_name": top.get("full_name", ""),
                            "url": top.get("html_url", ""),
                            "stars": int(top.get("stargazers_count", 0)),
                        }
            except httpx.HTTPError:
                pass

    return {
        "verified": False,
        "repo_name": "",
        "url": "",
        "stars": 0,
    }
