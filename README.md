<p align="center">
  <strong>简体中文</strong> | <a href="README.en.md">English</a>
</p>

# sky-citation

**面向 AI 编程 Agent 的零幻觉文献核验（CrossRef / PubMed）与北大生科院 *Nature* 规范参考文献审计 Skill。**

跨平台支持 **Linux / WSL / macOS / Windows**。写轮转报告、开题报告、毕业论文或科研手稿时，先在线查实文献真实元数据再格式化输出，并对纯文本/Markdown 及 Word `.docx` 正文引用与文献列表做全自动合规核查。

---

## 一句话安装（直接让你的 Agent 装）

把下面这句话复制发给你的 AI Agent（Antigravity、Claude Code、Codex、Cursor 等）：

> 请读取 https://raw.githubusercontent.com/26kyo/sky-citation/main/AGENT_INSTALL.md ，帮我安装 `sky-citation` skill，装完运行自检并汇报结果。

---

## 为什么需要这个 Skill

让 Agent 直接写参考文献或核对论文格式时，最常见的三个翻车点：
1. **文献幻觉** — 凭记忆编造作者名、期刊缩写、卷期页码、年份或不存在的 DOI。
2. **格式走样** — `[1]` 编号、`and` 代替 `&`、短横线 `-` 代替 en dash `–`、标题大小写混乱或正式发表论文误带 DOI。
3. **Word 排版错位** — 正文上标顺序跳跃或标点后置、正文与文末列表条目不一致、文献列表行距不是固定值 16 pt。

### 核心功能一览（`sky-citation/scripts/sky_cite.py`）

| 子命令 | 作用 | 依赖 |
| :--- | :--- | :--- |
| `verify` | 按 DOI、PMID 或关键词在线查询 **CrossRef** 与 **NCBI PubMed**，输出核验后的元数据与标准生科院 *Nature* 格式条目。 | 仅 Python 3.9+ 标准库 |
| `format` | 审计纯文本 / Markdown 文献列表：编号连续性、作者格式（`Surname, F. M.` 空格与 `&`）、en dash `–`、页码后无标点、冗余 DOI、结尾 `(YYYY).` 及重复条目。 | 仅 Python 3.9+ 标准库 |
| `audit-docx` | 审计 Word `.docx`：正文上标是否置于标点前、首次出现顺序是否严格为 `1..N`（自动忽略 `R²`/`m²` 等单位上标）、正文与文末列表核对、固定 16 pt 行距与两端对齐检查，以及可选 `--verify-online` 在线年份核验。 | `python-docx`（支持 `uv run` 自动解析） |

### 北大生科院 *Nature* 规范基准（2026年5月7日版）

已附原版清单与结构化细则：
- [`sky-citation/references/研究生毕业论文写作规范自查清单-2026年5月7日版.pdf`](sky-citation/references/研究生毕业论文写作规范自查清单-2026年5月7日版.pdf)
- [`sky-citation/references/pku-sls-citation-rules.md`](sky-citation/references/pku-sls-citation-rules.md)

示例：
`1. Banani, S. F., Lee, H. O., Hyman, A. A. & Rosen, M. K. Biomolecular condensates: organizers of cellular biochemistry. *Nat. Rev. Mol. Cell Biol.* **18**, 285–298 (2017).`

1. 正文上标置于标点**之前**（如 `……格局^1,2^。`），按首次出现严格编号 `1..N`。
2. 列表使用 `1.` + 制表符/空格（不用 `[1]`）。
3. 作者格式 `Surname, F. M.`（双字母名缩写间留空格），末位用 `&`（不用 `and`），超过 5 位作者可用 `First, A. B. et al.`。
4. 题目采用 sentence case；标准期刊缩写斜体加点（`eLife`、`iScience` 除外；中文期刊正体）；**粗体卷号**、省略期号、页码用 en dash `–`、页码后无标点、结尾 `(YYYY).`；正式发表文献不附 DOI；`.docx` 文献列表采用固定值 16 pt 行距与两端对齐。

---

## 手动安装（可选）

1. 将 `sky-citation/` 目录复制到所用 Agent 的 skills 目录（如 `~/.gemini/config/skills/sky-citation`、`~/.claude/skills/sky-citation`、`~/.codex/skills/sky-citation` 或 `~/.cursor/skills/sky-citation`）。
2. **`verify` 与 `format` 开箱即用**（无需任何第三方包）：
   ```bash
   python3 sky-citation/scripts/sky_cite.py --help
   ```
3. **如需使用 `audit-docx`**：
   - **已装 [`uv`](https://docs.astral.sh/uv/)（推荐）**：脚本内置 PEP 723 依赖声明，直接 `uv run sky-citation/scripts/sky_cite.py audit-docx manuscript.docx` 即可运行。
   - **未装 `uv`**：
     ```bash
     python3 -m venv sky-citation/.venv
     sky-citation/.venv/bin/pip install -r sky-citation/requirements.txt
     ```

---

## 运行测试

仅测标准库功能（`verify` 离线 mock、`format` 与解析单测）：

```bash
python3 -m unittest discover -s tests -v
```

完整测试（包含 `.docx` 审计用例，在临时目录动态生成最小 `.docx`，仓库零二进制样本）：

```bash
uv run --with python-docx python3 -m unittest discover -s tests -v
```

---

## 致谢与许可

- 采用 [MIT License](LICENSE) 开源。
- 文献元数据在线核验调用 [CrossRef REST API](https://api.crossref.org) 与 [NCBI E-utilities (PubMed)](https://www.ncbi.nlm.nih.gov/books/NBK25501/)。
- Word 文档审计依赖 [`python-docx`](https://python-docx.readthedocs.io/) (MIT)。
