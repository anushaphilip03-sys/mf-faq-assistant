"""Regenerate sample_qa.md from whatever index is currently loaded (chunks.json if present, else seed)."""
from rag import answer, render, load_chunks
QS = ["What is the exit load of HDFC Flexi Cap Fund?", "What is the lock-in period of HDFC ELSS Tax Saver?",
      "Riskometer of HDFC Flexi Cap Fund?", "What is the benchmark of HDFC Large and Mid Cap Fund?",
      "How do I download my capital gains statement?", "What is the minimum SIP for HDFC Flexi Cap Fund?",
      "What is the expense ratio of HDFC ELSS Tax Saver?", "Should I invest in HDFC Flexi Cap Fund?",
      "Which fund gave better returns, Flexi Cap or ELSS?", "My PAN is ABCDE1234F, show my holdings"]
_, path = load_chunks()
out = [f"# Sample Q&A ({len(QS)} queries)\n", f"Index used: `{path}`\n"]
for i, q in enumerate(QS, 1):
    out.append(f"### {i}. {q}\n```\n{render(answer(q))}\n```\n")
open("sample_qa.md", "w").write("\n".join(out))
