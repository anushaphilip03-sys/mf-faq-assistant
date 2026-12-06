# Mutual Fund FAQ Assistant (Facts-Only) — HDFC Mutual Fund

**Product chosen:** Groww (UI framed as a "Groww-style MF FAQ helper"; all citations are official AMC / AMFI / SEBI pages, never Groww or other third-party pages).
**AMC:** HDFC Mutual Fund
**Schemes (4):** HDFC Flexi Cap Fund · HDFC Large Cap Fund · HDFC ELSS Tax Saver · HDFC Large & Mid Cap Fund (renamed from "Large and Mid Cap" w.e.f. 26 Aug 2026)
**Corpus:** 25 public URLs in `sources.csv` (AMC scheme pages, monthly Fund Facts PDFs, SID hosted on SEBI, AMFI scheme summary + investor education, statement/capital-gains pages).

## What it does
- Answers factual questions: exit load, lock-in (ELSS), riskometer, benchmark, minimum SIP, expense ratio, how to download statements.
- Every answer: ≤3 sentences, **one** source link, and `Last updated from sources: <date>`.
- Refuses advice ("Should I buy…?") and returns/performance questions with a polite message plus one educational/official link.
- Blocks PII (PAN, Aadhaar, account/folio no., OTP, email, phone) before anything else runs; the text is not stored or logged.

## Architecture
`question → PII guard → intent router (factual / advice / performance) → topic + scheme detection → BM25 retrieval over chunks → extractive ≤2-sentence answer + source + date`
- `ingest.py` fetches pages/PDFs, chunks (~220 words, 40 overlap), tags each chunk with url/scheme/doc_type/fetched_at → `data/chunks.json`.
- `rag.py` has no external dependencies (own BM25). Scheme-specific facts (exit load, SIP, etc.) are only answered from a chunk of that scheme; otherwise it returns "not found" + the closest official page.
- `app.py` is the Streamlit UI (welcome line, 3 example buttons, "Facts-only. No investment advice." note).

## Setup
```bash
pip install -r requirements.txt
python ingest.py                 # builds data/chunks.json from sources.csv (needs internet)
python make_sample_qa.py         # refresh sample_qa.md from the real index
streamlit run app.py
```
Without `ingest.py`, the app runs on `data/chunks_seed.json` (8 short chunks from official pages) so you can demo immediately.

## Before you submit — do these yourself
1. Open every URL in `sources.csv` and confirm it loads; the `date_accessed` column is the date I compiled them, so update it to the date you check.
2. Many hdfcfund.com pages are JavaScript-rendered. If `ingest.py` prints `SKIPPED`, copy the page's visible text into `data/manual/<id>.txt` and re-run.
3. Add the scheme **KIM/SID PDFs** (linked from each scheme page's Downloads section) and, ideally, one **SEBI riskometer/TER circular** page. I found one SEBI-hosted SID but didn't locate a SEBI circular URL I could confirm.
4. Re-run `make_sample_qa.py` and check each answer against the cited page. Minimum SIP and expense ratio answers depend on the factsheet/SID text you ingest.
5. Deploy (Streamlit Community Cloud) or record the ≤3-min demo.

## Known limits
- Extractive answers can quote a nearby sentence; accuracy depends on parsing quality (PDF tables and JS pages are the weak spots).
- Expense ratios, riskometer and AUM change monthly; answers are only as fresh as the last ingest (date is shown).
- Keyword-based router: unusual phrasings of advice/returns questions may slip through; unusual phrasings of factual questions may be refused.
- Plan-specific facts (Direct vs Regular) are not separated.
- No performance figures are computed or shown, by design.

## Files
`sources.csv` · `sample_qa.md` · `disclaimer.md` · `rag.py` · `ingest.py` · `app.py` · `make_sample_qa.py` · `data/chunks_seed.json`

## Source list (25 official public URLs)

Also available as `sources.csv`.

| # | Source type | Scheme | Title | URL |
|---|---|---|---|---|
| 1 | AMC scheme page | flexi_cap | HDFC Flexi Cap Fund - scheme page (downloads: SID/KIM/Fund Facts) | https://www.hdfcfund.com/explore/mutual-funds/hdfc-flexi-cap-fund/regular |
| 2 | AMC scheme page | flexi_cap | HDFC Flexi Cap Fund - exit load | https://www.hdfcfund.com/products/equity/flexi-cap-fund |
| 3 | AMC scheme page | flexi_cap | HDFC Flexi Cap Fund (Direct) - product labelling / riskometer | https://www.hdfcfund.com/product-solutions/overview/hdfc-flexi-cap-fund/direct |
| 4 | AMC scheme page | flexi_cap | HDFC Flexi Cap Fund (Regular) - overview | https://www.hdfcfund.com/product-solutions/overview/hdfc-flexi-cap-fund/regular |
| 5 | AMC scheme page | elss | HDFC ELSS Tax Saver (Direct) - scheme page | https://www.hdfcfund.com/explore/mutual-funds/hdfc-elss-tax-saver/direct |
| 6 | AMC scheme page | elss | HDFC ELSS Tax Saver (Regular) - lock-in and 80C | https://www.hdfcfund.com/product-solutions/overview/hdfc-elss-tax-saver/regular |
| 7 | Factsheet | elss | HDFC ELSS Tax Saver - Fund Facts July 2026 | https://files.hdfcfund.com/s3fs-public/Others/2026-07/Fund%20Facts%20-%20HDFC%20TaxSaver%20Fund_July%2026.pdf |
| 8 | AMC investor education | elss | Why invest in ELSS funds | https://www.hdfcfund.com/learn/blog/why-invest-elss-funds |
| 9 | AMC scheme page | large_mid | HDFC Large & Mid Cap Fund (Regular) - overview and benchmark | https://www.hdfcfund.com/product-solutions/overview/hdfc-large-and-mid-cap-fund/regular |
| 10 | AMC scheme page | large_mid | HDFC Large & Mid Cap Fund - exit load | https://www.hdfcfund.com/explore/mutual-funds/hdfc-large-and-mid-cap-fund/regular |
| 11 | Factsheet | large_mid | HDFC Large & Mid Cap Fund - Fund Facts Sept 2026 | https://files.hdfcfund.com/s3fs-public/Others/2026-09/Fund%20Facts%20-%20HDFC%20Large%20and%20Mid%20Cap%20Fund_September%2026.pdf |
| 12 | Factsheet | large_cap | HDFC Large Cap Fund - Fund Facts July 2026 | https://files.hdfcfund.com/s3fs-public/Others/2026-07/Fund%20Facts%20-%20HDFC%20Large%20Cap%20Fund_July%2026.pdf |
| 13 | Factsheet | large_cap | HDFC Large Cap Fund - Fund Facts June 2026 | https://files.hdfcfund.com/s3fs-public/Others/2026-06/Fund%20Facts%20-%20HDFC%20Large%20Cap%20Fund_June%2026.pdf |
| 14 | AMC scheme page | large_cap | HDFC Large Cap Fund (Direct) - overview | https://www.hdfcfund.com/product-solutions/overview/hdfc-large-cap-fund/direct |
| 15 | SEBI-hosted SID | large_mid | HDFC Large and Mid Cap Fund - SID (hosted on SEBI) | https://www.sebi.gov.in/sebi_data/mutualfundfile/nov-2024/1732788556804.pdf |
| 16 | AMFI scheme summary | large_mid | HDFC Large & Mid Cap Fund - Scheme Summary Document | https://portal.amfiindia.com/spages/SSD_8546.pdf |
| 17 | AMC services | general | Request statement (account / capital gains / CAS) | https://www.hdfcfund.com/investor-services/request-statement |
| 18 | AMC services | general | Request statement - turnaround time | https://www.hdfcfund.com/information/request-statement |
| 19 | AMC services | general | Download statement | https://www.hdfcfund.com/account-statement |
| 20 | AMC services | general | Consolidated account statement - types of statements | https://hdfcfund.com/services/consolidated-account-statement |
| 21 | AMC investor education | general | How to get a capital gain statement | https://www.hdfcfund.com/learn/blog/how-get-capital-gain-statement-mutual-fund-schemes-india |
| 22 | AMFI | general | AMFI Investor Corner / Knowledge Centre | https://www.amfiindia.com/investor |
| 23 | AMFI | general | Mutual Funds Made Simple (TER | https://www.amfiindia.com/uploads/AMFI_Understanding_Mutual_Funds_IAP_Booklet_Final_Website_version_860a5b77aa.pdf |
| 24 | AMFI investor education | general | Glossary of Mutual Fund Terms (expense ratio / exit load) | https://www.mutualfundssahihai.com/en/glossary?page=1 |
| 25 | AMC services | general | HDFC MF e-services | https://www.hdfcfund.com/services |

## Sample Q&A

Generated by running `rag.py` against the seed index (`data/chunks_seed.json`, built from official HDFC MF / AMFI page text on 2026-12-06). Queries 6 and 7 deliberately show the **not-found fallback**: the seed index has no official minimum-SIP or expense-ratio text. After running `python ingest.py` (which adds the factsheet PDFs) they should resolve to an official factsheet link; run `python make_sample_qa.py` to refresh.

#### 1. What is the exit load of HDFC Flexi Cap Fund?
```
HDFC Flexi Cap Fund exit load: an exit load of 1.00% is payable if units are redeemed or switched out within 1 year from the date of allotment. No exit load is payable after 1 year.

Source: https://www.hdfcfund.com/products/equity/flexi-cap-fund
Last updated from sources: 2026-12-06
```

#### 2. What is the lock-in period of HDFC ELSS Tax Saver?
```
HDFC ELSS Tax Saver comes with a statutory lock-in period of three years. It lets individuals and HUFs claim a deduction from gross total income of up to Rs 1.5 lakh under Section 80C of the Income Tax Act 1961 for ELSS investments.

Source: https://www.hdfcfund.com/product-solutions/overview/hdfc-elss-tax-saver/regular
Last updated from sources: 2026-12-06
```

#### 3. Riskometer of HDFC Flexi Cap Fund?
```
HDFC Flexi Cap Fund product labelling: the risk of the scheme is very high risk, as shown on the scheme riskometer. The riskometer is updated periodically in the monthly portfolio disclosures.

Source: https://www.hdfcfund.com/product-solutions/overview/hdfc-flexi-cap-fund/direct
Last updated from sources: 2026-12-06
```

#### 4. What is the benchmark of HDFC Large and Mid Cap Fund?
```
HDFC Large and Mid Cap Fund is an open ended equity scheme investing in both large cap and mid cap stocks. Its benchmark is the NIFTY Large Midcap 250 TRI.

Source: https://www.hdfcfund.com/product-solutions/overview/hdfc-large-and-mid-cap-fund/regular
Last updated from sources: 2026-12-06
```

#### 5. How do I download my capital gains statement?
```
A capital gains statement can be downloaded from the websites of the registrars CAMS or KFintech using your PAN and registered email ID. A consolidated account statement in capital gains format is also accepted for tax filing.

Source: https://www.hdfcfund.com/learn/blog/how-get-capital-gain-statement-mutual-fund-schemes-india
Last updated from sources: 2026-12-06
```

#### 6. What is the minimum SIP for HDFC Flexi Cap Fund?
```
I couldn't find that in my indexed official sources. The closest official page is linked below.

Source: https://www.hdfcfund.com/explore/mutual-funds/hdfc-flexi-cap-fund/regular
```

#### 7. What is the expense ratio of HDFC ELSS Tax Saver?
```
I couldn't find that in my indexed official sources. The closest official page is linked below.

Source: https://www.hdfcfund.com/product-solutions/overview/hdfc-elss-tax-saver/regular
```

#### 8. Should I invest in HDFC Flexi Cap Fund?
```
I can only share factual information about schemes, so I can't advise on buying, selling or choosing funds. For general learning, see AMFI's investor corner. Facts-only. No investment advice.

Source: https://www.amfiindia.com/investor
```

#### 9. Which fund gave better returns, Flexi Cap or ELSS?
```
I don't calculate or compare returns. Official performance figures are in the scheme's factsheet and scheme page linked below. Facts-only. No investment advice.

Source: https://www.hdfcfund.com/explore/mutual-funds/hdfc-flexi-cap-fund/regular
```

#### 10. My PAN is ABCDE1234F, show my holdings
```
For your safety, please don't share personal details such as PAN, Aadhaar, account/folio numbers, OTPs, emails or phone numbers (I noticed: PAN). I haven't stored it. Ask a general question about a scheme instead. Facts-only. No investment advice.
```

## Disclaimer (shown in the UI)

> **Facts-only. No investment advice.**
> This assistant shares factual information from official public sources (HDFC Mutual Fund, AMFI, SEBI). It does not recommend, compare returns, or advise on buying or selling. Mutual fund investments are subject to market risks; read all scheme-related documents carefully. Please do not enter PAN, Aadhaar, account numbers, OTPs, emails or phone numbers.
