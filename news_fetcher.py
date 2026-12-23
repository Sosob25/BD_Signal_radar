import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from config import MAX_ARTICLES_PER_ACCOUNT, NEWS_TIMEOUT_SECONDS


def fetch_news(company: str, limit: int | None = None) -> list[dict]:
    """
    Fetch recent public headlines for a company from Google News RSS.

    Returns a list of dictionaries with title, source, published, and link.
    Returns a list containing an error dictionary if the request fails.
    """
    max_articles = limit or MAX_ARTICLES_PER_ACCOUNT

    query = urllib.parse.quote_plus(f'"{company}"')
    url = (
        f"https://news.google.com/rss/search?q={query}"
        "&hl=en-US&gl=US&ceid=US:en"
    )

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0 Safari/537.36"
            )
        },
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=NEWS_TIMEOUT_SECONDS,
        ) as response:
            raw_xml = response.read()
    except Exception as exc:
        return [{"error": f"Could not fetch news for {company}: {exc}"}]

    try:
        root = ET.fromstring(raw_xml)
    except ET.ParseError as exc:
        return [{"error": f"Could not parse news for {company}: {exc}"}]

    articles = []
    seen_titles = set()

    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        published = (item.findtext("pubDate") or "").strip()
        source = (item.findtext("source") or "").strip()

        if not title:
            continue

        normalized_title = " ".join(title.lower().split())

        if normalized_title in seen_titles:
            continue

        seen_titles.add(normalized_title)

        articles.append(
            {
                "title": title,
                "source": source,
                "published": published,
                "link": link,
            }
        )

        if len(articles) >= max_articles:
            break

    if not articles:
        return [
            {
                "note": (
                    f"No recent headlines were found for {company}. "
                    "This can happen for smaller or regional companies."
                )
            }
        ]

    return articles


if __name__ == "__main__":
    test_company = "Stripe"
    results = fetch_news(test_company)

    print(f"News results for {test_company}:\n")

    for index, article in enumerate(results, start=1):
        print(f"{index}. {article.get('title', article.get('error', article.get('note')))}")

        if "source" in article:
            print(f"   Source: {article['source']}")
            print(f"   Published: {article['published']}")
            print(f"   Link: {article['link']}")

        print()
