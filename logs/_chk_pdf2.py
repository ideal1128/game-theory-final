import pypdf
for f in ("12-project-explained.pdf","10-final-report.pdf"):
    r=pypdf.PdfReader(f); t="".join(p.extract_text() or "" for p in r.pages)
    print(f, len(r.pages), "pages",
          "| g_i不可识别" , t.count("不可识别"),
          "| 0.63", t.count("0.63"))
