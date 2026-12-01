import json
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime, timedelta, timezone

# 取得対象タグ
TAGS = ["同人"]

JST = timezone(timedelta(hours=9))
NOW = datetime.now(JST).isoformat(timespec="seconds")
DB = Path("news.json")

# 過去の取得結果を読み込む
records = {}
if DB.exists():
    records = json.loads(DB.read_text(encoding="utf-8"))

# RSS取得
for tag in TAGS:
    query = urllib.parse.urlencode({
        "q": tag,
        "mode": "rss",
        "sort": "recent"
    })
    url = "https://b.hatena.ne.jp/search/tag?" + query

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "DoujinNewsRSSReader/1.0"}
    )

    with urllib.request.urlopen(req, timeout=30) as res:
        root = ET.fromstring(res.read())

    items = root.findall(".//{*}item")
    print(f"{tag}: {len(items)}件取得")

    for item in items:
        def get(name):
            return (item.findtext("{*}" + name) or "").strip()

        title = get("title")
        link = get("link")
        date = get("date") or get("pubDate")

        if not title or not link:
            continue

        if link not in records:
            records[link] = {
                "title": title,
                "url": link,
                "date": date,
                "first_seen": NOW,
                "tags": []
            }

        if tag not in records[link]["tags"]:
            records[link]["tags"].append(tag)

# JSON形式で全記事を保存
DB.write_text(
    json.dumps(records, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

# ChatGPT用テキストファイルを作成
articles = sorted(
    records.values(),
    key=lambda x: x["first_seen"],
    reverse=True
)

lines = [
    "はてなブックマーク 同人ニュース",
    f"最終取得日時: {NOW}",
    f"累計取得件数: {len(articles)}",
    ""
]

for article in articles[:300]:
    lines.extend([
        "--------------------",
        f"タイトル: {article['title']}",
        f"URL: {article['url']}",
        f"RSS日時: {article['date']}",
        f"初回取得: {article['first_seen']}",
        f"タグ: {', '.join(article['tags'])}",
        ""
    ])

Path("news.txt").write_text(
    "\n".join(lines),
    encoding="utf-8"
)

print(f"累計 {len(articles)} 件を保存しました")
