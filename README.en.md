<p align="center">
  <a href="README.md">简体中文</a> | <strong>English</strong>
</p>

# sky-citation

**Zero-hallucination bibliographic verification (CrossRef / PubMed) and PKU SLS *Nature*-style citation & `.docx` auditing skill for AI coding agents.**

Cross-platform (**Linux / WSL / macOS / Windows**). Built for writing rotation reports, research proposals, theses, and scientific manuscripts: verify real metadata online before formatting, then audit plain-text lists or Word `.docx` documents end-to-end.

---

## One-Line Install (Let Your Agent Do It)

Copy and paste this sentence to your AI agent (Antigravity, Claude Code, Codex, Cursor, etc.):

> Read https://raw.githubusercontent.com/26kyo/sky-citation/main/AGENT_INSTALL.md and install the `sky-citation` skill for me, then run its self-check and report the result.

---

## Why This Skill Exists

Agents routinely fail on academic citations in three predictable ways:
1. **Hallucinated citations** — inventing authors, journal abbreviations, volumes, pages, years, or fake DOIs from memory.
2. **Formatting drift** — `[1]` brackets, `and` instead of `&`, hyphens `-` instead of en dashes `–`, inconsistent casing, or leftover DOIs on published papers.
3. **Broken `.docx` cross-references** — out-of-order superscripts, superscripts placed after punctuation, uncited or missing references, and non-16 pt line spacing.

### What `sky-citation` Provides (`sky-citation/scripts/sky_cite.py`)

| Subcommand | Purpose | Dependencies |
| :--- | :--- | :--- |
| `verify` | Query **CrossRef** and **NCBI PubMed** by DOI, PMID, or citation text and output verified metadata plus a formatted PKU SLS *Nature* entry. | Python 3.9+ standard library only |
| `format` | Audit a plain-text / Markdown reference list for numbering, author style (`Surname, F. M.` spacing & `&`), en dash `–` page ranges, no punctuation after pages, unnecessary DOIs, trailing `(YYYY).`, and duplicates. | Python 3.9+ standard library only |
| `audit-docx` | Audit a Word `.docx` for superscript placement before punctuation, strict `1..N` first-appearance order (ignoring unit/math exponents like `R²`/`m²`), body-vs-list alignment, fixed 16 pt line spacing, justified alignment, and optional `--verify-online` checks. | `python-docx` (auto-resolved via `uv run`) |

### PKU SLS *Nature* Citation Baseline (2026-05-07 Edition)

Included official checklist & structured rules:
- [`sky-citation/references/研究生毕业论文写作规范自查清单-2026年5月7日版.pdf`](sky-citation/references/研究生毕业论文写作规范自查清单-2026年5月7日版.pdf)
- [`sky-citation/references/pku-sls-citation-rules.md`](sky-citation/references/pku-sls-citation-rules.md)

Canonical example:
`1. Banani, S. F., Lee, H. O., Hyman, A. A. & Rosen, M. K. Biomolecular condensates: organizers of cellular biochemistry. *Nat. Rev. Mol. Cell Biol.* **18**, 285–298 (2017).`

1. In-text superscripts placed **before** punctuation (e.g., `...pattern^1,2^.`), strictly ordered `1..N` by first appearance.
2. Numbered with `1.` followed by tab/space (never `[1]`).
3. Authors formatted as `Surname, F. M.` (space between initials) with `&` before the last author (never `and`); `>5` authors may use `First, A. B. et al.`.
4. Sentence-case titles; italicized standard journal abbreviations with periods (`eLife`/`iScience` exceptions); **bold volume** (no issue), en dash `–` page ranges, no punctuation after pages, trailing `(YYYY).`; no DOI for formally published items; fixed 16 pt line spacing and justified alignment in `.docx`.

---

## Manual Install (Optional)

1. Copy `sky-citation/` into your agent's skills folder (e.g. `~/.gemini/config/skills/sky-citation`, `~/.claude/skills/sky-citation`, `~/.codex/skills/sky-citation`, or `~/.cursor/skills/sky-citation`).
2. **`verify` and `format` work out of the box** (Python standard library only):
   ```bash
   python3 sky-citation/scripts/sky_cite.py --help
   ```
3. **To enable `audit-docx`**:
   - **With [`uv`](https://docs.astral.sh/uv/) (recommended)**: PEP 723 metadata is embedded in `sky_cite.py` — run directly via `uv run sky-citation/scripts/sky_cite.py audit-docx manuscript.docx`.
   - **Without `uv`**:
     ```bash
     python3 -m venv sky-citation/.venv
     sky-citation/.venv/bin/pip install -r sky-citation/requirements.txt
     ```

---

## Running Tests

Standard-library tests only (mocked `verify`, `format`, and parser unit tests):

```bash
python3 -m unittest discover -s tests -v
```

Full suite (including `.docx` audit tests generated dynamically in a temporary directory — zero binary fixtures in git):

```bash
uv run --with python-docx python3 -m unittest discover -s tests -v
```

---

## Credits & License

- Licensed under the [MIT License](LICENSE).
- Online metadata verification uses the [CrossRef REST API](https://api.crossref.org) and [NCBI E-utilities (PubMed)](https://www.ncbi.nlm.nih.gov/books/NBK25501/).
- Word document auditing uses [`python-docx`](https://python-docx.readthedocs.io/) (MIT).
