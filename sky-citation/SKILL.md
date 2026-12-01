---
name: sky-citation
description: >-
  Verify real bibliographic metadata (CrossRef and NCBI PubMed APIs) and format
  or audit academic references strictly against the Peking University School of
  Life Sciences (PKU SLS / 生科院) Nature citation specification. Use whenever
  writing, checking, formatting, or auditing citations and reference lists for
  PKU SLS rotation reports, proposals, theses, or Chinese/English scientific
  manuscripts ("核实参考文献", "查文献真伪", "生科院参考文献格式", "Nature引用格式",
  "检查引用顺序", "sky-citation").
---

# PKU SLS Citation Verification & Audit (`sky-citation`)

Eliminate hallucinated citations and enforce the Peking University School of Life Sciences (生科院) *Nature*-style reference rules via `scripts/sky_cite.py`.

Resolve `CITE="$SKILL_DIR/scripts/sky_cite.py"`.

- `verify` and `format` need Python standard library only (`python3 "$CITE" ...`).
- `audit-docx` uses `python-docx`: run via `uv run "$CITE" audit-docx ...` (or `"$SKILL_DIR/.venv/bin/python" "$CITE" audit-docx ...` / `.venv\Scripts\python.exe` if `uv` is absent).

## 1. Zero-Hallucination Workflow

1. **Never fabricate** authors, titles, journal abbreviations, volumes, pages, or years from memory.
2. **Verify online first** with `verify` (CrossRef + PubMed APIs) for every English/DOI/PMID paper; for Chinese CNKI papers absent from CrossRef, verify via web search before citing.
3. **Check formatting & in-text alignment** with `format` (plain text/Markdown) or `audit-docx` (Word `.docx`).

## 2. CLI Commands (`scripts/sky_cite.py`)

- **Verify by DOI, PMID, or query string (outputs verified metadata + PKU SLS *Nature* string)**:
  ```bash
  python3 "$CITE" verify "10.1073/pnas.1503283112" "PMID:26080412" "Clarke 1993 Non-parametric multivariate analyses"
  python3 "$CITE" verify --file queries.txt
  ```
- **Audit a plain-text / Markdown reference list against PKU SLS *Nature* rules**:
  ```bash
  python3 "$CITE" format refs.txt
  ```
- **Audit a Word `.docx` (superscript order `1..N`, placement before punctuation, cross-check body vs reference list, list formatting, 16 pt line spacing & justified alignment, optional online spot-check)**:
  ```bash
  uv run "$CITE" audit-docx manuscript.docx [--verify-online]
  ```

## 3. PKU SLS *Nature* Citation Rules (生科院自查清单 2026-05-07 基准)

Authoritative baseline: `references/研究生毕业论文写作规范自查清单-2026年5月7日版.pdf` and `references/pku-sls-citation-rules.md`.

Canonical example:
`1. Banani, S. F., Lee, H. O., Hyman, A. A. & Rosen, M. K. Biomolecular condensates: organizers of cellular biochemistry. *Nat. Rev. Mol. Cell Biol.* **18**, 285–298 (2017).`

1. **In-text citation**: Arabic superscript placed **before** punctuation (e.g., `……格局^1,2^。`), strictly ordered `1, 2, …, N` by first appearance; zero uncited or missing entries.
2. **Numbering**: `1.` followed by tab/space (not `[1]`).
3. **Authors**: `Surname, F. M.` (space between two initials, e.g. `S. F.` not `S.F.`); use `&` before last author (never `and`); >5 authors may use `First, A. B. et al.`.
4. **Title**: Sentence case (only first word capitalized, plus proper nouns/genus names; Latin species names italicized).
5. **Journal**: Standard abbreviated title with periods, every word capitalized (except `eLife`, `iScience`, etc.), *italicized* (Chinese journals stay upright).
6. **Volume & pages**: **Bold upright volume** (omit issue number), comma + space, page range joined by en dash `–` (never hyphen `-`), no punctuation after pages, then `(YYYY).` with ASCII parentheses.
7. **No DOI** for formally published articles (keep DOI only for online-ahead-of-print items lacking volume/pages).
8. **Paragraph style in `.docx`**: Fixed **16 pt** line spacing, justified alignment, Times New Roman for English/numbers, no duplicate entries.
