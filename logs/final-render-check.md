# Final deliverable render / extraction check log

Generated: 2026-12-15 (Asia/Shanghai), final rebuild after commander review round.

## Deliverable facts

| File | Format | Pages/slides | Bytes | Timestamp |
|---|---|---:|---:|---|
| `03-theorems.pdf` | PDF | 7 | 388,837 | 2026-12-15 10:33:54 |
| `10-final-report.docx` | DOCX | 20 (PDF page count) | 303,340 | 2026-12-15 10:36:44 |
| `10-final-report.pdf` | PDF | 20 | 823,472 | 2026-12-15 10:36:49 |
| `11-final-defense.pptx` | PPTX | 13 slides | 223,571 | 2026-12-15 10:34:19 |
| `11-final-defense.pdf` | PDF | 13 | 917,144 | 2026-12-15 10:34:57 |

`office_convert` reported report PDF 823,472 bytes / 20 pages, deck PDF 917,144 bytes / 13 pages. Tectonic compiled `03-theorems.tex` to a 7-page PDF, EXIT=0.

## Extraction / residue scan (saved in `logs/check_final_text.log`)

Command:

```powershell
$env:PYTHONIOENCODING='utf-8'
python tools\check_final_text.py
```

Result: `DOCX parts=1 chars=16544 paragraphs=396 tables=9`; `PPTX parts=25 chars=5771 slides=13 notes=12`; scan covers all `w:t` in `word/document.xml` (including 9 tables) and all `a:t` in 13 slide XML parts + 12 notes XML parts; generic LaTeX control-word pattern `\\[A-Za-z]+` plus math delimiters; no `[RESIDUE]`, `[BAD]`, `[DOLLAR]`, `[STAR]` lines; `EXIT=0`. No old title, no fabricated "20 篇全文精读", no stale "精确占优阈值/精确阈值" or "本人独立完成" text.

## Formula fallback

`tools/build_final_report.py` reports `paragraphs 133 tables 9 images 8 eq_rendered 4 figs 4 dollar_left 0`, `backslash_paragraphs 0 []`, no `eq fallback` line. The wide penalty equation image is width-capped to 15.2 cm and fits inside the page (report PDF page 8 visual check).

## Render evidence (saved PNG copies extracted from `office_render` results)

Folder: `logs/final-render/`

- Report: `report-p02-abstract.png`, `report-p04-intro.png`, `report-p05-why-spgg.png`, `report-p07-theory.png`, `report-p08-formula.png`, `report-p10-pilot.png`, `report-p17-discussion.png`, `report-p19-references.png`, `report-p20-appendix.png`
- Theory: `theory-p06-penalty.png`, `theory-p07-conclusions.png`
- Deck: `slide-01.png`, `slide-03.png`, `slide-05.png`, `slide-08.png`, `slide-09.png`, `slide-10.png`, `slide-12.png`

All report pages 1–20 were visually checked across render batches; final changed pages 3, 4, 16, 17 and report pages 7, 8, 10 were re-rendered/checked after changes. Theory pages 5–7 were checked after the final compaction; deck slides 1–13 were checked across batches (final changed slide 9 re-rendered). No overflow/cropping observed in checked pages.

## Theory numeric validation

Command: `python experiments\check_thresholds.py > logs\check_thresholds.log 2>&1` with `PYTHONIOENCODING=utf-8`, followed by appended `EXIT=0`.
Result: 13 `ASSERT PASS`, no failures, log UTF-8 readable (`logs/check_thresholds.log`).

Key negative counterexample (B=0.85, cmin=0.1, cmax=1, κ=0.1, ρg=0, P=3): old threshold 0.07727; γ=0.5 old endpoint diff 0.4924 vs actual 3.4924 (+P=3); γ=0.05 old "iff" says not strict but actual R(1)=−0.0412 > R(0.1)=−3.0094, so old iff fails with penalty. The commander's specific assertion "γ=0.5 satisfies old condition ⇒ c_max optimal is False" is not mathematically true (in this example both sides choose c_max at γ=0.5); the script records the 3a omission difference and uses γ=0.05 for the negative-iff counterexample instead of asserting a false statement. Check 5 no longer uses γ† and prints that γ† and P̂ cannot be mutually inferred.

## Commander-requested theory tightening (final)

- `03-theorems.tex`: theorem 5 (`thm:tight`, lines ~261–281) restricted to P=0, fixed history, fixed others' actions and fixed continuation; theorem 5 formula valid only there.
- `03-theorems.tex` remark 5 (`rem:penalty-gap`, ~283–306) keeps explicit Δ and penalty `+P·1(C(cmin)<B)`; corrected endpoint threshold includes `-BP·1(C(cmin)<B)/Δ`.
- Remark `rem:penalty-local` (~352–359), comparison table (~370), and conclusion item 4 (~397) now explicitly say theorem 5 and P̂ are independent and cannot be inferred from each other; no `γ>γ† ⇒ P̂≤0` claim remains.
- 5.5× ratio is retained only as the `g=0, κ=L̄, cmin=0.1, cmax=1` numerical special case; PO/FO labels do not determine g_i order (see report line 237 and 04 reading notes).

## Remaining caveats

- Tectonic compile exits 0 with overfull hbox warnings (about 2.7pt and 35.6pt in the comparison table, line 376); no page-level clipping observed in checked pages 5–7, but warnings remain.
- Report cover student ID/name/college/teacher fields remain blank and are noted in appendix A for the user to fill.
- AI assistance disclosure is present in report appendix A; the cover/author fields are intentionally left for the author.
