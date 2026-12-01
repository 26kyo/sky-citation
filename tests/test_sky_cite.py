from __future__ import annotations

import io
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

try:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt

    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "sky-citation" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import sky_cite  # noqa: E402


def run_cli(*args: str, stdin_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "sky_cite.py"), *args],
        input=stdin_text,
        capture_output=True,
        text=True,
    )


class SkyCiteUnitTests(unittest.TestCase):
    def test_normalize_initials_and_authors(self) -> None:
        self.assertEqual(sky_cite.normalize_initials("Salman F."), "S. F.")
        self.assertEqual(sky_cite.normalize_initials("jean-luc"), "J. L.")
        self.assertEqual(sky_cite.format_authors_nature([]), "[Author missing]")
        self.assertEqual(
            sky_cite.format_authors_nature([{"family": "DARWIN", "given": "Charles Robert"}]),
            "Darwin, C. R.",
        )
        self.assertEqual(
            sky_cite.format_authors_nature(
                [
                    {"family": "Smith", "given": "Alice"},
                    {"family": "Lee", "given": "Bo"},
                ]
            ),
            "Smith, A. & Lee, B.",
        )
        five = [{"family": f"Author{i}", "given": "A"} for i in range(1, 6)]
        self.assertEqual(
            sky_cite.format_authors_nature(five),
            "Author1, A., Author2, A., Author3, A., Author4, A. & Author5, A.",
        )
        six = [{"family": f"Author{i}", "given": "A"} for i in range(1, 7)]
        self.assertEqual(sky_cite.format_authors_nature(six), "Author1, A. et al.")

    def test_sentence_case_title_and_format_nature_entry(self) -> None:
        self.assertEqual(
            sky_cite.sentence_case_title("ALL CAPS TITLE FOR TESTING."),
            "All caps title for testing",
        )
        self.assertEqual(
            sky_cite.sentence_case_title("Genomic analysis of *Ursus arctos* populations."),
            "Genomic analysis of *Ursus arctos* populations",
        )

        full_meta = {
            "authors": "Banani, S. F. & Rosen, M. K.",
            "title": "Biomolecular condensates",
            "journal": "Nat. Rev. Mol. Cell Biol.",
            "volume": "18",
            "pages": "285-298",
            "year": "2017",
            "doi": "10.1038/nrm.2017.7",
        }
        self.assertEqual(
            sky_cite.format_nature_entry(full_meta),
            "Banani, S. F. & Rosen, M. K. Biomolecular condensates. *Nat. Rev. Mol. Cell Biol.* **18**, 285–298 (2017).",
        )

        vol_only = {**full_meta, "pages": ""}
        self.assertEqual(
            sky_cite.format_nature_entry(vol_only),
            "Banani, S. F. & Rosen, M. K. Biomolecular condensates. *Nat. Rev. Mol. Cell Biol.* **18** (2017).",
        )

        aop_meta = {**full_meta, "volume": "", "pages": ""}
        self.assertEqual(
            sky_cite.format_nature_entry(aop_meta),
            "Banani, S. F. & Rosen, M. K. Biomolecular condensates. *Nat. Rev. Mol. Cell Biol.* (2017). https://doi.org/10.1038/nrm.2017.7",
        )

    def test_parse_cite_token(self) -> None:
        self.assertEqual(sky_cite.parse_cite_token("1"), [1])
        self.assertEqual(sky_cite.parse_cite_token("1, 3，5"), [1, 3, 5])
        self.assertEqual(sky_cite.parse_cite_token("2-4, 7–8"), [2, 3, 4, 7, 8])

    def test_check_ref_line_rules(self) -> None:
        ok_line = (
            "1. Banani, S. F., Lee, H. O., Hyman, A. A. & Rosen, M. K. "
            "Biomolecular condensates: organizers of cellular biochemistry. "
            "*Nat. Rev. Mol. Cell Biol.* **18**, 285–298 (2017)."
        )
        self.assertEqual(sky_cite.check_ref_line(ok_line, 1), [])

        bad_bracket = "[1] Banani, S. F. Title. *Nature* **10**, 1–5 (2020)."
        self.assertTrue(any("[N]" in msg for msg in sky_cite.check_ref_line(bad_bracket, 1)))

        bad_seq = "3. Banani, S. F. Title. *Nature* **10**, 1–5 (2020)."
        self.assertTrue(any("!= expected 1" in msg for msg in sky_cite.check_ref_line(bad_seq, 1)))

        bad_and = "1. Banani, S. F. and Rosen, M. K. Title. *Nature* **10**, 1–5 (2020)."
        self.assertTrue(any("'and'" in msg for msg in sky_cite.check_ref_line(bad_and, 1)))

        bad_cn_punct = "1. Banani, S. F. Title（note）. *Nature* **10**, 1–5 (2020)."
        self.assertTrue(any("full-width" in msg for msg in sky_cite.check_ref_line(bad_cn_punct, 1)))

        bad_hyphen = "1. Banani, S. F. Title. *Nature* **10**, 1-5 (2020)."
        self.assertTrue(any("hyphen" in msg for msg in sky_cite.check_ref_line(bad_hyphen, 1)))

        bad_doi = "1. Banani, S. F. Title. *Nature* **10**, 1–5 (2020). https://doi.org/10.1038/x"
        self.assertTrue(any("unnecessary DOI" in msg for msg in sky_cite.check_ref_line(bad_doi, 1)))

        ok_pnas = (
            "1. Smith, J. A. & Doe, J. Sample evolutionary study. "
            "*Proc. Natl. Acad. Sci. U.S.A.* **112**, 100–105 (2015)."
        )
        self.assertEqual(sky_cite.check_ref_line(ok_pnas, 1), [])

        bad_initials = "1. Banani, S.F. & Rosen, M. K. Title. *Nature* **10**, 1–5 (2020)."
        self.assertTrue(any("author initials" in msg for msg in sky_cite.check_ref_line(bad_initials, 1)))

        bad_page_comma = "1. Banani, S. F. Title. *Nature* **10**, 1–5, (2020)."
        self.assertTrue(any("between pages" in msg for msg in sky_cite.check_ref_line(bad_page_comma, 1)))

        bad_page_dot = "1. Banani, S. F. Title. *Nature* **10**, 1–5. (2020)."
        self.assertTrue(any("between pages" in msg for msg in sky_cite.check_ref_line(bad_page_dot, 1)))

        bad_year = "1. Banani, S. F. Title. *Nature* **10**, 1–5"
        self.assertTrue(any("(YYYY)" in msg for msg in sky_cite.check_ref_line(bad_year, 1)))

    def test_cli_format_pass_and_fail(self) -> None:
        valid_refs = (
            "1. Banani, S. F. & Rosen, M. K. Biomolecular condensates. *Nat. Rev. Mol. Cell Biol.* **18**, 285–298 (2017).\n"
            "2. 张三, 李四. 某生命科学综述. 科学通报 **65**, 100–110 (2020).\n"
        )
        res_ok = run_cli("format", "-", stdin_text=valid_refs)
        self.assertEqual(res_ok.returncode, 0, res_ok.stderr)
        self.assertIn("2 PASS, 0 FAIL", res_ok.stdout)

        bad_refs = (
            "[1] Smith, A. and Jones, B. Test title. *Nature* **1**, 10-20 (2020).\n"
            "2. Smith, A. and Jones, B. Test title. *Nature* **1**, 10-20 (2020).\n"
        )
        res_fail = run_cli("format", "-", stdin_text=bad_refs)
        self.assertEqual(res_fail.returncode, 1)
        self.assertIn("duplicate of #1", res_fail.stdout)
        self.assertIn("2 FAIL", res_fail.stdout)

    def test_verify_crossref_and_pubmed_mocked(self) -> None:
        crossref_work = {
            "message": {
                "DOI": "10.1073/pnas.1503283112",
                "author": [
                    {"family": "Smith", "given": "John A."},
                    {"family": "Doe", "given": "Jane"},
                ],
                "title": ["Sample evolutionary study"],
                "container-title": ["Proceedings of the National Academy of Sciences"],
                "short-container-title": [],
                "volume": "112",
                "page": "100-105",
                "published-print": {"date-parts": [[2015]]},
            }
        }
        authorless_item = {
            "DOI": "10.1000/summary",
            "title": ["Authorless summary"],
            "container-title": ["Nature"],
            "published-print": {"date-parts": [[2015]]},
        }
        crossref_search = {"message": {"items": [authorless_item, crossref_work["message"]]}}
        crossref_fallback = {
            "message": {
                "items": [
                    {
                        "DOI": "10.1101/preprint.001",
                        "author": [{"family": "Chen", "given": "Wei"}],
                        "title": ["Preprint fallback study"],
                        "container-title": ["bioRxiv"],
                        "published-online": {"date-parts": [[2024]]},
                    }
                ]
            }
        }
        pubmed_summary = {
            "result": {
                "26080412": {
                    "articleids": [{"idtype": "doi", "value": "10.1073/pnas.1503283112"}],
                    "authors": [{"name": "Smith JA"}, {"name": "Doe J"}],
                    "title": "Sample evolutionary study",
                    "source": "Proc Natl Acad Sci U S A",
                    "fulljournalname": "Proceedings of the National Academy of Sciences",
                    "volume": "112",
                    "pages": "100-105",
                    "pubdate": "2015 Jul",
                }
            }
        }
        pubmed_no_doi = {
            "result": {
                "99999999": {
                    "articleids": [],
                    "authors": [{"name": "Wang X"}, {"name": "Li Y"}],
                    "title": "Fallback PubMed record",
                    "source": "Nucleic Acids Res.",
                    "fulljournalname": "Nucleic Acids Research",
                    "volume": "50",
                    "pages": "12-20",
                    "pubdate": "2022 Jan",
                }
            }
        }

        def fake_http_json(url: str, timeout: int = 10):
            if "filter=type:journal-article" in url:
                if "FallbackPreprintQuery" in url:
                    return {"message": {"items": []}}
                return crossref_search
            if "api.crossref.org/works?" in url:
                return crossref_fallback
            if "api.crossref.org/works/" in url:
                return crossref_work
            if "id=26080412" in url:
                return pubmed_summary
            if "id=99999999" in url:
                return pubmed_no_doi
            raise AssertionError(f"Unexpected URL: {url}")

        with patch.object(sky_cite, "http_json", side_effect=fake_http_json):
            buf = io.StringIO()
            args = type(
                "Args",
                (),
                {
                    "queries": [
                        "10.1073/pnas.1503283112",
                        "Clarke 1993 evolutionary study",
                        "FallbackPreprintQuery",
                        "PMID:26080412",
                        "PMID:99999999",
                    ],
                    "file": None,
                },
            )()
            with redirect_stdout(buf):
                rc = sky_cite.cmd_verify(args)

        out = buf.getvalue()
        self.assertEqual(rc, 0, out)
        self.assertIn("Proc. Natl. Acad. Sci. U.S.A.", out)
        self.assertIn("100–105 (2015).", out)
        self.assertIn("Chen, W. Preprint fallback study. *bioRxiv* (2024). https://doi.org/10.1101/preprint.001", out)
        self.assertNotIn("Authorless summary", out)
        self.assertIn("PubMed(26080412)->CrossRef", out)
        self.assertIn("PubMed(99999999)", out)
        self.assertIn("Wang, X. & Li, Y. Fallback PubMed record. *Nucleic Acids Res.* **50**, 12–20 (2022).", out)


@unittest.skipUnless(HAS_DOCX, "python-docx not installed")
class SkyCiteDocxAuditTests(unittest.TestCase):
    @staticmethod
    def _add_sup(para, text: str) -> None:
        run = para.add_run(text)
        run.font.superscript = True

    def test_audit_docx_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "valid.docx"
            doc = Document()

            p1 = doc.add_paragraph("物种演化研究已有系统总结")
            self._add_sup(p1, "1")
            p1.add_run("，模型拟合度 R")
            self._add_sup(p1, "2")
            p1.add_run(" 较高。")

            p2 = doc.add_paragraph("后续工作进一步扩展到多组学整合")
            self._add_sup(p2, "2,3")
            p2.add_run("，覆盖面积达 10 km")
            self._add_sup(p2, "2")
            p2.add_run("。")

            doc.add_paragraph("参考文献")
            refs = [
                "1. Banani, S. F. & Rosen, M. K. Biomolecular condensates. Nat. Rev. Mol. Cell Biol. 18, 285–298 (2017).",
                "2. Clarke, K. R. Non-parametric multivariate analyses. Aust. J. Ecol. 18, 117–143 (1993).",
                "3. 张三, 李四. 生态基因组学进展. 科学通报 65, 100–110 (2020).",
            ]
            for r in refs:
                rp = doc.add_paragraph(r)
                rp.paragraph_format.line_spacing = Pt(16)
                rp.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

            doc.save(path)

            res = run_cli("audit-docx", str(path))
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("Overall: PASS", res.stdout)
            self.assertIn("strictly 1..3", res.stdout)
            self.assertIn("matches justified", res.stdout)

    def test_audit_docx_fail_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid.docx"
            doc = Document()

            # Out-of-order (2 before 1) and superscript placed after period
            p1 = doc.add_paragraph("结果异常。")
            self._add_sup(p1, "2")

            p2 = doc.add_paragraph("补充说明")
            self._add_sup(p2, "1")
            p2.add_run("。")

            doc.add_paragraph("参考文献")
            bad_refs = [
                "1. Smith, A. and Doe, B. Title. Nature 1, 10-20 (2020).",
                "2. Smith, A. and Doe, B. Title. Nature 1, 10-20 (2020).",
            ]
            for r in bad_refs:
                rp = doc.add_paragraph(r)
                rp.paragraph_format.line_spacing = Pt(20)
                rp.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

            doc.save(path)

            res = run_cli("audit-docx", str(path))
            self.assertEqual(res.returncode, 1)
            self.assertIn("Citation order mismatch!", res.stdout)
            self.assertIn("placed AFTER punctuation", res.stdout)
            self.assertIn("duplicate of #1", res.stdout)
            self.assertIn("do not use 16 pt fixed line spacing", res.stdout)
            self.assertIn("do not use justified alignment", res.stdout)
            self.assertIn("Overall: FAIL", res.stdout)


if __name__ == "__main__":
    unittest.main()
