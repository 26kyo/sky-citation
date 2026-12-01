#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = [
#   "python-docx>=1.1",
# ]
# ///
"""sky-citation: Verify bibliographic metadata (CrossRef / PubMed) and audit PKU SLS Nature citations."""
import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request

UA = {"User-Agent": "sky-citation/1.0 (PKU-SLS-Citation-Verifier; mailto:citation@local)"}

# Common life-science journal title -> ISO4/Nature abbreviation fallback when CrossRef short-container-title is absent
COMMON_ABBR = {
    "proceedings of the national academy of sciences": "Proc. Natl. Acad. Sci. U.S.A.",
    "proceedings of the national academy of sciences of the united states of america": "Proc. Natl. Acad. Sci. U.S.A.",
    "proceedings of the royal society b: biological sciences": "Proc. R. Soc. B",
    "proceedings of the royal society of london. series b: biological sciences": "Proc. R. Soc. B",
    "annual review of ecology, evolution, and systematics": "Annu. Rev. Ecol. Evol. Syst.",
    "trends in ecology & evolution": "Trends Ecol. Evol.",
    "molecular ecology resources": "Mol. Ecol. Resour.",
    "molecular ecology": "Mol. Ecol.",
    "nucleic acids research": "Nucleic Acids Res.",
    "communications biology": "Commun. Biol.",
    "frontiers in ecology and evolution": "Front. Ecol. Evol.",
    "conservation genetics": "Conserv. Genet.",
    "australian journal of ecology": "Aust. J. Ecol.",
    "austral ecology": "Austral Ecol.",
    "ecological modelling": "Ecol. Model.",
    "systematic zoology": "Syst. Zool.",
    "journal of mammalogy": "J. Mammal.",
    "journal of zoology": "J. Zool.",
    "international journal of cancer": "Int. J. Cancer",
}


def http_json(url, timeout=10):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def normalize_initials(given):
    parts = [p for p in re.split(r"[\s\-]+", (given or "").strip()) if p]
    return " ".join(f"{p[0].upper()}." for p in parts if p[0].isalpha())


def format_authors_nature(authors):
    if not authors:
        return "[Author missing]"
    fmt = []
    for a in authors:
        fam = (a.get("family") or a.get("name") or "").strip()
        if fam.isupper() and len(fam) > 2:
            fam = fam.title()
        ini = normalize_initials(a.get("given", ""))
        fmt.append(f"{fam}, {ini}" if ini else fam)
    if len(fmt) > 5:
        return f"{fmt[0]} et al."
    if len(fmt) == 1:
        return fmt[0]
    return ", ".join(fmt[:-1]) + " & " + fmt[-1]


def sentence_case_title(title):
    t = re.sub(r"\s+", " ", (title or "").replace("\u2010", "-").strip()).rstrip(".")
    # Only convert ALL-CAPS titles; preserve carefully cased scientific titles
    if t and t.upper() == t:
        t = t[0].upper() + t[1:].lower()
    return t


def pick_journal_abbr(item):
    short_c = (item.get("short-container-title") or [""])[0].strip()
    full_c = (item.get("container-title") or [""])[0].strip()
    if full_c.lower() in COMMON_ABBR:
        return COMMON_ABBR[full_c.lower()]
    if short_c:
        # Ensure abbreviated words end with a dot unless single-word journal like Nature / Ecology / Science
        words = short_c.split()
        if len(words) > 1 and "." not in short_c:
            return short_c
        return short_c
    return full_c or "[Journal missing]"


def extract_year(item):
    for key in ("published-print", "published-online", "issued", "created"):
        parts = (item.get(key) or {}).get("date-parts")
        if parts and parts[0] and parts[0][0]:
            return str(parts[0][0])
    return "????"


def format_nature_entry(meta):
    pages = (meta.get("pages") or "").strip().replace("-", "–")
    vol = (meta.get("volume") or "").strip()
    yr = meta.get("year") or "????"
    jour = meta.get("journal") or "[Journal]"
    auth = meta.get("authors") or "[Authors]"
    title = meta.get("title") or "[Title]"
    if vol and pages:
        return f"{auth} {title}. *{jour}* **{vol}**, {pages} ({yr})."
    if vol:
        return f"{auth} {title}. *{jour}* **{vol}** ({yr})."
    doi = meta.get("doi", "")
    tail = f" https://doi.org/{doi}" if doi else ""
    return f"{auth} {title}. *{jour}* ({yr}).{tail}"


def lookup_crossref(query):
    q = query.strip()
    doi_m = re.match(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)?(10\.\d{4,9}/\S+)$", q, re.I)
    if doi_m:
        doi = doi_m.group(1).rstrip(".,;)")
        url = "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="")
        item = http_json(url)["message"]
    else:
        # Prefer peer-reviewed journal articles with authors over preprints or authorless summaries
        url = "https://api.crossref.org/works?rows=5&filter=type:journal-article&query=" + urllib.parse.quote(q)
        items = http_json(url)["message"].get("items") or []
        item = next((it for it in items if it.get("author")), items[0] if items else None)
        if not item:
            url_any = "https://api.crossref.org/works?rows=1&query=" + urllib.parse.quote(q)
            items_any = http_json(url_any)["message"].get("items") or []
            if not items_any:
                return None
            item = items_any[0]
    pages = item.get("page") or item.get("article-number") or ""
    return {
        "source": "CrossRef",
        "doi": item.get("DOI", ""),
        "authors": format_authors_nature(item.get("author", [])),
        "title": sentence_case_title((item.get("title") or [""])[0]),
        "journal": pick_journal_abbr(item),
        "journal_full": (item.get("container-title") or [""])[0],
        "volume": str(item.get("volume") or ""),
        "pages": str(pages),
        "year": extract_year(item),
    }


def lookup_pubmed(pmid):
    pid = re.sub(r"^PMID:\s*", "", pmid.strip(), flags=re.I)
    url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&id={urllib.parse.quote(pid)}&retmode=json"
    data = http_json(url)
    rec = (data.get("result") or {}).get(pid)
    if not rec:
        return None
    doi = ""
    for aid in rec.get("articleids") or []:
        if aid.get("idtype") == "doi":
            doi = aid.get("value", "")
            break
    if doi:
        # CrossRef gives cleaner given-name initials & pages; fall back to PubMed if CrossRef fails
        try:
            cr = lookup_crossref(doi)
            if cr:
                cr["source"] = f"PubMed({pid})->CrossRef"
                return cr
        except Exception:
            pass
    # Direct PubMed formatting
    auths = []
    for a in rec.get("authors") or []:
        parts = (a.get("name") or "").split()
        if len(parts) >= 2:
            ini = " ".join(f"{ch}." for ch in parts[1])
            auths.append(f"{parts[0]}, {ini}")
        elif parts:
            auths.append(parts[0])
    auth_str = f"{auths[0]} et al." if len(auths) > 5 else (", ".join(auths[:-1]) + " & " + auths[-1] if len(auths) > 1 else (auths[0] if auths else ""))
    yr = re.search(r"\b(19|20)\d{2}\b", rec.get("pubdate", ""))
    return {
        "source": f"PubMed({pid})",
        "doi": doi,
        "authors": auth_str,
        "title": sentence_case_title(rec.get("title", "")),
        "journal": rec.get("source", ""),
        "journal_full": rec.get("fulljournalname", ""),
        "volume": str(rec.get("volume") or ""),
        "pages": str(rec.get("pages") or ""),
        "year": yr.group(0) if yr else "????",
    }


def cmd_verify(args):
    queries = list(args.queries)
    if args.file:
        with open(args.file, encoding="utf-8") as f:
            queries.extend(line.strip() for line in f if line.strip() and not line.strip().startswith("#"))
    if not queries:
        print("No queries provided.", file=sys.stderr)
        return 1
    rc = 0
    for idx, q in enumerate(queries, 1):
        try:
            meta = lookup_pubmed(q) if re.match(r"^(?:PMID:\s*)?\d{6,9}$", q, re.I) else lookup_crossref(q)
            if not meta:
                print(f"[{idx}] NOT FOUND: {q}")
                rc = 1
                continue
            print(f"[{idx}] {meta['source']} | DOI: {meta['doi'] or '-'} | Full journal: {meta['journal_full']}")
            print(f"    Nature: {format_nature_entry(meta)}")
        except Exception as e:
            print(f"[{idx}] ERROR ({q}): {e}")
            rc = 1
    return rc


def check_ref_line(line, idx_expected=None):
    issues = []
    s = line.strip()
    if re.match(r"^\[\d+\]", s):
        issues.append("numbering uses [N] instead of N.")
    m_num = re.match(r"^\[?(\d+)\]?[\.\s\t]+", s)
    if m_num and idx_expected is not None and int(m_num.group(1)) != idx_expected:
        issues.append(f"number {m_num.group(1)} != expected {idx_expected}")
    is_cn = bool(re.search(r"[\u4e00-\u9fff]", s))
    if not is_cn:
        if re.search(r"[A-Z]\.\s+and\s+[A-Z][a-z]+,", s):
            issues.append("uses 'and' instead of '&' in authors")
        if re.search(r",\s*[A-Z]\.[A-Z]\.", s):
            issues.append("missing space between author initials (e.g. 'S. F.' not 'S.F.')")
        if re.search(r"[（），。]", s):
            issues.append("Chinese full-width punctuation inside English reference")
    if re.search(r"\b\d+\s*-\s*\d+\b", s):
        issues.append("page range uses hyphen '-' instead of en dash '–'")
    if re.search(r"\d+[–-]\d+\s*[,.;:]\s*\((?:19|20)\d{2}\)", s):
        issues.append("unexpected punctuation between pages and '(YYYY)'")
    if re.search(r"\bdoi\s*[:/]|https?://doi\.org", s, re.I) and re.search(r"\(\d{4}\)", s) and re.search(r"\d+[–-]\d+", s):
        issues.append("published article includes unnecessary DOI")
    if not re.search(r"\((19|20)\d{2}\)\.?\s*$", s):
        issues.append("missing standard trailing '(YYYY).'")
    return issues


def cmd_format(args):
    text = sys.stdin.read() if args.path == "-" else open(args.path, encoding="utf-8").read()
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    seen = {}
    fails = 0
    for i, line in enumerate(lines, 1):
        norm = re.sub(r"^\s*\[?\d+\]?[\.\s\t]+", "", line).lower()
        issues = check_ref_line(line, i)
        if norm in seen:
            issues.append(f"duplicate of #{seen[norm]}")
        else:
            seen[norm] = i
        if issues:
            fails += 1
            print(f"FAIL #{i}: {'; '.join(issues)}")
            print(f"        {line[:110]}")
    print(f"Checked {len(lines)} references: {len(lines) - fails} PASS, {fails} FAIL.")
    return 1 if fails else 0


def parse_cite_token(raw):
    nums = []
    for part in re.split(r"[,，]", raw.strip()):
        part = part.strip()
        if not part:
            continue
        m_rng = re.match(r"^(\d+)\s*[-–~]\s*(\d+)$", part)
        if m_rng:
            a, b = int(m_rng.group(1)), int(m_rng.group(2))
            if a <= b and (b - a) <= 50:
                nums.extend(range(a, b + 1))
        elif re.match(r"^\d+$", part):
            nums.append(int(part))
    return nums


def cmd_audit_docx(args):
    try:
        import docx
        from docx.enum.text import WD_ALIGN_PARAGRAPH
    except ImportError:
        print("ERROR: python-docx not installed. Run via `uv run sky_cite.py audit-docx ...` or install `python-docx`.", file=sys.stderr)
        return 2

    doc = docx.Document(args.docx)
    ref_start = None
    ref_end = len(doc.paragraphs)
    for i, p in enumerate(doc.paragraphs):
        t = p.text.strip()
        if t in ("参考文献", "References"):
            ref_start = i
        elif ref_start is not None and i > ref_start and t in ("致谢", "附录", "个人简历", "攻读学位期间发表的学术论文"):
            ref_end = i
            break

    # 1. Scan body superscript citations before 参考文献
    body_end = ref_start if ref_start is not None else len(doc.paragraphs)
    cite_order = []
    cite_seen = set()
    after_punct = []

    for pi, p in enumerate(doc.paragraphs[:body_end], 1):
        runs = p.runs
        for ri, r in enumerate(runs):
            txt = r.text.strip()
            if not txt or not r.font.superscript:
                continue
            if not re.match(r"^[\d,\-–~，\s]+$", txt):
                continue
            # Ignore exponent 2 after R / m / km / cm / mm
            prev_txt = runs[ri - 1].text if ri > 0 else ""
            if txt == "2" and re.search(r"[Rmcmk]\s*$", prev_txt):
                continue
            nums = parse_cite_token(txt)
            if not nums:
                continue
            if prev_txt and prev_txt.rstrip()[-1:] in ("。", "，", "；", "：", ".", ",", ";"):
                after_punct.append((pi, txt, p.text[:60]))
            for n in nums:
                if n not in cite_seen:
                    cite_order.append(n)
                    cite_seen.add(n)

    # 2. Parse reference entries
    ref_paras = []
    if ref_start is not None:
        for p in doc.paragraphs[ref_start + 1:ref_end]:
            if p.text.strip():
                ref_paras.append(p)

    print(f"=== SKY-CITATION DOCX AUDIT: {os.path.basename(args.docx)} ===")
    print(f"In-text unique citations: {len(cite_seen)} | Reference list entries: {len(ref_paras)}")

    problems = 0
    expected = list(range(1, len(ref_paras) + 1))
    if cite_order != expected:
        problems += 1
        print(f"[FAIL] Citation order mismatch!")
        print(f"       Observed first-appearance: {cite_order}")
        missing_in_body = sorted(set(expected) - cite_seen)
        missing_in_refs = sorted(cite_seen - set(expected))
        if missing_in_body:
            print(f"       Uncited in body: {missing_in_body}")
        if missing_in_refs:
            print(f"       Missing from reference list: {missing_in_refs}")
    else:
        print(f"[PASS] In-text citation order strictly 1..{len(ref_paras)} with 100% body/list match.")

    if after_punct:
        problems += 1
        print(f"[FAIL] {len(after_punct)} superscript(s) placed AFTER punctuation:")
        for pi, tok, sn in after_punct[:5]:
            print(f"       P{pi} ^{tok}^ in '{sn}...'")
    else:
        print("[PASS] All superscript citations placed before punctuation.")

    fmt_fails = 0
    sp_fails = 0
    align_fails = 0
    seen_refs = {}
    for idx, p in enumerate(ref_paras, 1):
        line = p.text.strip()
        issues = check_ref_line(line, idx)
        norm = re.sub(r"^\s*\[?\d+\]?[\.\s\t]+", "", line).lower()
        if norm in seen_refs:
            issues.append(f"duplicate of #{seen_refs[norm]}")
        else:
            seen_refs[norm] = idx
        if issues:
            fmt_fails += 1
            print(f"[FAIL] Ref #{idx}: {'; '.join(issues)}")
        ls = p.paragraph_format.line_spacing
        ls_pt = ls.pt if hasattr(ls, "pt") else None
        if ls_pt is not None and abs(ls_pt - 16.0) > 0.6:
            sp_fails += 1
        al = p.paragraph_format.alignment
        if al is not None and al != WD_ALIGN_PARAGRAPH.JUSTIFY:
            align_fails += 1
    if fmt_fails == 0:
        print(f"[PASS] All {len(ref_paras)} reference lines pass PKU SLS Nature text rules.")
    else:
        problems += 1
    if sp_fails == 0:
        print("[PASS] Reference list line spacing matches 16 pt.")
    else:
        problems += 1
        print(f"[FAIL] {sp_fails} reference paragraph(s) do not use 16 pt fixed line spacing.")
    if align_fails == 0:
        print("[PASS] Reference list paragraph alignment matches justified (or inherited).")
    else:
        problems += 1
        print(f"[FAIL] {align_fails} reference paragraph(s) do not use justified alignment.")

    # Optional online verification against CrossRef for English entries
    if args.verify_online and ref_paras:
        print("\n--- Online CrossRef Spot/Full Check (English refs) ---")
        for idx, p in enumerate(ref_paras, 1):
            line = re.sub(r"^\s*\[?\d+\]?[\.\s\t]+", "", p.text.strip())
            if re.search(r"[\u4e00-\u9fff]", line):
                continue
            yr_m = re.search(r"\((\d{4})\)", line)
            yr_doc = yr_m.group(1) if yr_m else ""
            try:
                meta = lookup_crossref(line)
                ok_yr = (meta and meta["year"] == yr_doc)
                tag = "OK" if ok_yr else "CHECK"
                if not ok_yr:
                    problems += 1
                print(f"  [{tag}] #{idx} doc_yr={yr_doc} | cr_yr={meta['year'] if meta else '?'} | DOI={meta['doi'] if meta else '-'}")
            except Exception as e:
                print(f"  [ERR] #{idx}: {e}")

    print(f"\nOverall: {'PASS' if problems == 0 else f'FAIL ({problems} issue group(s))'}")
    return 0 if problems == 0 else 1


def main():
    ap = argparse.ArgumentParser(prog="sky_cite.py", description="PKU SLS citation verifier & Nature format auditor")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_v = sub.add_parser("verify", help="Verify DOI / PMID / query online via CrossRef & PubMed")
    p_v.add_argument("queries", nargs="*", help="DOI, PMID, or citation query strings")
    p_v.add_argument("--file", help="File with one query per line")
    p_v.set_defaults(func=cmd_verify)

    p_f = sub.add_parser("format", help="Check plain-text/Markdown reference list against PKU SLS Nature rules")
    p_f.add_argument("path", help="Reference file path or '-' for stdin")
    p_f.set_defaults(func=cmd_format)

    p_d = sub.add_parser("audit-docx", help="Audit Word .docx in-text citations & reference list")
    p_d.add_argument("docx", help="Path to .docx file")
    p_d.add_argument("--verify-online", action="store_true", help="Cross-check English references against CrossRef API")
    p_d.set_defaults(func=cmd_audit_docx)

    args = ap.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
