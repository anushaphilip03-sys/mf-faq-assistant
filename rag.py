"""Facts-only MF FAQ assistant: PII guard -> intent router -> retrieval -> short cited answer."""
import json, math, os, re
from collections import Counter

CHUNKS_PATH = os.environ.get("CHUNKS_PATH", "data/chunks.json")
SEED_PATH = "data/chunks_seed.json"
AMFI_EDU = "https://www.amfiindia.com/investor"
DISCLAIMER = "Facts-only. No investment advice."

SCHEME_PAGES = {  # official page used for "closest page" fallbacks and factsheet links
    "flexi_cap": "https://www.hdfcfund.com/explore/mutual-funds/hdfc-flexi-cap-fund/regular",
    "large_cap": "https://www.hdfcfund.com/product-solutions/overview/hdfc-large-cap-fund/direct",
    "elss": "https://www.hdfcfund.com/product-solutions/overview/hdfc-elss-tax-saver/regular",
    "large_mid": "https://www.hdfcfund.com/product-solutions/overview/hdfc-large-and-mid-cap-fund/regular",
}
SCHEME_ALIASES = [  # order matters: more specific first
    ("large_mid", r"large\s*(and|&)?\s*mid"),
    ("large_cap", r"large\s*cap|bluechip|blue chip"),
    ("flexi_cap", r"flexi\s*cap"),
    ("elss", r"elss|tax\s*saver|taxsaver|tax saving"),
]

# ---------- 1. PII guard (runs first; matched input is never stored or logged) ----------
PII = {
    "PAN": re.compile(r"\b[A-Za-z]{5}\d{4}[A-Za-z]\b"),
    "Aadhaar": re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"),
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "phone": re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)"),
    "OTP": re.compile(r"\botp\b\D{0,20}\d{4,8}\b|\b\d{4,8}\b\D{0,20}\botp\b", re.I),
    "account/folio number": re.compile(r"\b(?:account|a/c|folio)\s*(?:no\.?|number|#)?\s*:?\s*\d{6,18}\b", re.I),
}

def find_pii(q):
    return [name for name, rx in PII.items() if rx.search(q)]

# ---------- 2. Intent router ----------
ADVICE = re.compile(
    r"\bshould (i|we)\b|\b(recommend|suggest|advise|advice)\b|\bbest (fund|scheme|mutual fund)\b"
    r"|\bwhich (fund|scheme)\b.*\b(invest|buy|choose|pick|better|best)\b|\bbuy or sell\b|\bsell or hold\b"
    r"|\b(good|worth|safe)\s+(fund|investment|to invest|option)\b|\bworth (it|investing)\b"
    r"|\bmy (portfolio|holdings)\b|\brebalanc|\bwhere (to|should) invest\b|\bis it (a )?(good|bad) time\b", re.I)
PERF = re.compile(r"\b(returns?|cagr|xirr|performance|performed|outperform\w*|underperform\w*|beat|gave|"
                  r"profit|growth rate|how much will)\b", re.I)

def classify(q):
    stripped = re.sub(r"capital[\s-]*gains?", "", q, flags=re.I)  # "capital gains statement" is factual
    if PERF.search(stripped):
        return "performance"
    if ADVICE.search(q):
        return "advice"
    return "factual"

def detect_scheme(q):
    for key, rx in SCHEME_ALIASES:
        if re.search(rx, q, re.I):
            return key
    return None

# ---------- 3. Retrieval (self-contained BM25, no external services) ----------
STOP = set("a an the of for in on at to is are was what whats how do does i me my it its this that and or by with from as be "
           "can you tell about scheme fund mutual hdfc".split())
TOPICS = {  # topic -> words that must appear in a chunk for it to be a candidate
    "exit load": ["exit"], "lock-in": ["lock"], "riskometer": ["risk", "riskometer"], "benchmark": ["benchmark"],
    "expense ratio": ["expense", "ter"], "sip": ["sip", "minimum", "multiples"],
    "statement": ["statement"], "elss": ["elss", "80c"],
}
TOPIC_TRIGGERS = {
    "exit load": r"exit\s*load", "lock-in": r"lock[\s-]*in", "riskometer": r"risk|riskometer",
    "benchmark": r"benchmark|index", "expense ratio": r"expense|\bter\b", "sip": r"\bsip\b|minimum (investment|amount)",
    "statement": r"statement|\bcas\b", "elss": r"\b80c\b",
}

def stem(t):
    for suf in ("ing", "ed", "es", "s"):
        if t.endswith(suf) and len(t) - len(suf) >= 4:
            return t[: -len(suf)]
    return t

def tok(s):
    return [stem(t) for t in re.findall(r"[a-z0-9]+", s.lower()) if t not in STOP]

class BM25:
    def __init__(self, docs, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(d) for d in docs]
        self.len = [len(d) for d in docs]
        self.avg = sum(self.len) / max(1, len(docs))
        df = Counter()
        for d in docs:
            df.update(set(d))
        n = len(docs)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}
    def score(self, q, i):
        s = 0.0
        for t in q:
            f = self.tf[i].get(t, 0)
            if f:
                s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
        return s

def load_chunks():
    path = CHUNKS_PATH if os.path.exists(CHUNKS_PATH) else SEED_PATH
    with open(path, encoding="utf-8") as f:
        return json.load(f), path

def retrieve(q, chunks, scheme=None, topics=(), k=3):
    pool = list(range(len(chunks)))
    if topics:  # keep only chunks that actually mention the topic
        need = {w for t in topics for w in TOPICS[t]}
        pool = [i for i in pool if need & set(re.findall(r"[a-z0-9]+", chunks[i]["text"].lower()))]
    if scheme:  # prefer the named scheme + general pages
        sp = [i for i in pool if chunks[i]["scheme"] in (scheme, "general")]
        pool = sp or pool
    bm = BM25([tok(chunks[i]["text"]) for i in pool])
    qt = tok(q)
    ranked = sorted(((bm.score(qt, j), pool[j]) for j in range(len(pool))), reverse=True)
    # prefer scheme-specific chunks over general ones when scores are close
    pref = scheme or "general"  # no scheme named -> prefer generic definition pages
    ranked = sorted(ranked, key=lambda x: (x[0] + (1.0 if chunks[x[1]]["scheme"] == pref else 0)), reverse=True)
    return [(s, chunks[i]) for s, i in ranked[:k] if s > 0]

def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) > 20]

def compose(q, hits, topics):
    """Extractive answer: <=2 best sentences from the top chunk (keeps total answer <=3 sentences)."""
    top = hits[0][1]
    qt = set(tok(q))
    need = {w for t in topics for w in TOPICS[t]}
    sents = sentences(top["text"])
    def sc(s):
        words = set(re.findall(r"[a-z0-9]+", s.lower()))
        return len(words & qt) + 2 * len(words & need)
    best = sorted(sents, key=sc, reverse=True)[:2]
    best = [s for s in sents if s in best]  # restore original order
    return " ".join(best), top

# ---------- 4. Public entry point ----------
def answer(q):
    q = (q or "").strip()
    pii = find_pii(q)
    if pii:
        return {"type": "pii", "text": ("For your safety, please don't share personal details such as PAN, Aadhaar, account/folio "
                f"numbers, OTPs, emails or phone numbers (I noticed: {', '.join(pii)}). I haven't stored it. "
                f"Ask a general question about a scheme instead. {DISCLAIMER}"), "source": None}
    intent = classify(q)
    scheme = detect_scheme(q)
    if intent == "advice":
        return {"type": "refusal", "source": AMFI_EDU, "text":
                "I can only share factual information about schemes, so I can't advise on buying, selling or choosing funds. "
                f"For general learning, see AMFI's investor corner. {DISCLAIMER}"}
    if intent == "performance":
        link = SCHEME_PAGES.get(scheme, AMFI_EDU)
        return {"type": "refusal", "source": link, "text":
                "I don't calculate or compare returns. Official performance figures are in the scheme's factsheet and "
                f"scheme page linked below. {DISCLAIMER}"}
    topics = [t for t, rx in TOPIC_TRIGGERS.items() if re.search(rx, q, re.I)]
    chunks, path = load_chunks()
    hits = retrieve(q, chunks, scheme, topics)
    scheme_facts = any(t != "statement" for t in topics)
    if scheme and scheme_facts:  # don't answer a scheme-specific fact from a generic page
        hits = [h for h in hits if h[1]["scheme"] == scheme]
    if not hits:
        link = SCHEME_PAGES.get(scheme, AMFI_EDU)
        return {"type": "not_found", "source": link, "text":
                "I couldn't find that in my indexed official sources. The closest official page is linked below."}
    text, top = compose(q, hits, topics)
    return {"type": "answer", "text": text, "source": top["url"], "updated": top.get("fetched_at", "n/a")}

def render(res):
    out = res["text"]
    if res.get("source"):
        out += f"\n\nSource: {res['source']}"
    if res["type"] == "answer":
        out += f"\nLast updated from sources: {res['updated']}"
    return out

if __name__ == "__main__":
    import sys
    print(render(answer(" ".join(sys.argv[1:]) or "What is the exit load of HDFC Flexi Cap Fund?")))
