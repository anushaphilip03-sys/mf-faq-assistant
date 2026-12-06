"""Fetch every URL in sources.csv, extract text, chunk it, and write data/chunks.json.
Usage: python ingest.py
If a page is JavaScript-rendered (little text comes back), paste its visible text into
data/manual/<id>.txt and re-run; the file is used instead.
"""
import csv, io, json, os, re, time, datetime
import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

HEADERS = {"User-Agent": "Mozilla/5.0 (MF-FAQ-student-project; facts-only research)"}
TODAY = datetime.date.today().isoformat()
CHUNK_WORDS, OVERLAP = 220, 40

def fetch_text(url):
    r = requests.get(url, headers=HEADERS, timeout=40)
    r.raise_for_status()
    if url.lower().split("?")[0].endswith(".pdf") or "pdf" in r.headers.get("content-type", ""):
        reader = PdfReader(io.BytesIO(r.content))
        return "\n".join((p.extract_text() or "") for p in reader.pages)
    soup = BeautifulSoup(r.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "svg"]):
        tag.decompose()
    return soup.get_text(" ")

def chunk(text):
    words = re.sub(r"\s+", " ", text).split()
    step = CHUNK_WORDS - OVERLAP
    return [" ".join(words[i:i + CHUNK_WORDS]) for i in range(0, max(1, len(words)), step) if words[i:i + CHUNK_WORDS]]

def main():
    out = []
    with open("sources.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            manual = f"data/manual/{row['id']}.txt"
            try:
                text = fetch_text(row["url"])
            except Exception as e:
                print(f"[{row['id']}] fetch failed: {e}")
                text = ""
            if len(text.strip()) < 200 and os.path.exists(manual):
                text = open(manual, encoding="utf-8").read()
                print(f"[{row['id']}] using manual text")
            if len(text.strip()) < 200:
                print(f"[{row['id']}] SKIPPED (no usable text): {row['url']}")
                continue
            for n, c in enumerate(chunk(text)):
                out.append({"id": f"{row['id']}-{n}", "url": row["url"], "scheme": row["scheme"],
                            "doc_type": row["source_type"], "title": row["title"],
                            "fetched_at": TODAY, "text": c})
            print(f"[{row['id']}] ok  {row['title'][:60]}")
            time.sleep(1)
    os.makedirs("data", exist_ok=True)
    json.dump(out, open("data/chunks.json", "w", encoding="utf-8"), ensure_ascii=False)
    print(f"Wrote {len(out)} chunks to data/chunks.json")

if __name__ == "__main__":
    main()
