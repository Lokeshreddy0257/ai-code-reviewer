# AI Code Reviewer

A Claude-powered code review tool that analyzes source files, directories, or GitHub Pull Requests — detecting bugs, security vulnerabilities, performance issues, and style problems with actionable fix suggestions.

## Architecture

```
┌────────────────────────────────────────────────┐
│            main.py (CLI Entry Point)            │
│  Subcommands: file | dir | pr                   │
├────────────────────────────────────────────────┤
│                                                │
│  ┌──────────────────────────────────────────┐  │
│  │           src/parser.py                  │  │
│  │  ─ read_file()      single file          │  │
│  │  ─ iter_directory() recursive dir walk   │  │
│  │  ─ parse_pr_diff()  gh pr diff → files   │  │
│  └────────────────────┬─────────────────────┘  │
│                       │                        │
│  ┌────────────────────▼─────────────────────┐  │
│  │           src/reviewer.py                │  │
│  │  CodeReviewer                            │  │
│  │  ─ Sends code + language → Claude        │  │
│  │  ─ Parses JSON response into Issues      │  │
│  │  ─ Sorts by severity (critical first)    │  │
│  └────────────────────┬─────────────────────┘  │
│                       │                        │
│  ┌────────────────────▼─────────────────────┐  │
│  │           src/reporter.py                │  │
│  │  ─ print_result()   rich terminal table  │  │
│  │  ─ print_summary()  multi-file summary   │  │
│  │  ─ export_markdown() save .md report     │  │
│  └──────────────────────────────────────────┘  │
└────────────────────────────────────────────────┘
```

## Quick Start

```bash
# 1. Clone and install
git clone https://github.com/Lokeshreddy0257/ai-code-reviewer.git
cd ai-code-reviewer
pip install -r requirements.txt

# 2. Set API key
cp .env.example .env
# Edit .env → add ANTHROPIC_API_KEY

# 3. Review a file
python main.py file examples/sample_bad.py

# 4. Review a directory
python main.py dir ./my_project --output reports/review.md

# 5. Review a GitHub PR (requires gh CLI)
python main.py pr 42
python main.py pr 42 --repo owner/repo
```

## Review Dimensions

| Category      | What It Checks                                       |
|---------------|------------------------------------------------------|
| `bug`         | Logic errors, off-by-ones, null dereferences         |
| `security`    | Injections, hardcoded secrets, unsafe deserialization |
| `performance` | O(n²) lookups, missing indexes, unnecessary copies   |
| `style`       | Naming, formatting, non-idiomatic patterns           |
| `logic`       | Incorrect algorithms, edge cases, wrong assumptions  |
| `documentation` | Missing docstrings, unclear variable names         |

## Severity Levels

| Level        | Meaning                                             |
|--------------|-----------------------------------------------------|
| `critical`   | Crashes, data loss, security holes, wrong behavior  |
| `warning`    | Potential bugs, bad practices, missing error handling |
| `suggestion` | Style improvements, minor optimizations             |

## Example Output

```
╭──────────────────────────────────────────────────╮
│  Code Review                                      │
│  sample_bad.py  Score: 3.2/10                    │
│  Python  4 critical  5 warnings  3 suggestions   │
│                                                   │
│  Multiple critical security issues including SQL  │
│  injection and hardcoded credentials. Logic bugs  │
│  in list mutation and empty-collection handling.  │
╰──────────────────────────────────────────────────╯

 Line │ Sev      │ Category │ Issue                        │ Fix
──────┼──────────┼──────────┼──────────────────────────────┼───────────────────────────────
   11 │ ✖ critical│ security │ Hardcoded DB password        │ Use os.environ["DB_PASS"]
   22 │ ✖ critical│ security │ SQL injection via string +   │ Use parameterized queries
   31 │ ✖ critical│ security │ MD5 is cryptographically weak│ Use bcrypt or hashlib.sha256
   36 │ ✖ critical│ security │ Unsafe pickle deserialization│ Use json.load() instead
   43 │ ⚠ warning │ bug      │ Division by zero not handled │ Check b != 0 before dividing
   49 │ ⚠ warning │ bug      │ Mutating list during iteration│ Use list comprehension
```

## Supported Languages

Python, JavaScript, TypeScript, React JSX/TSX, Go, Java, Rust, C/C++, C#, Ruby, PHP, Shell, SQL, Kotlin, Swift

## Project Structure

```
ai-code-reviewer/
├── main.py                   # CLI with file / dir / pr subcommands
├── requirements.txt
├── .env.example
├── src/
│   ├── reviewer.py           # Claude integration + Issue dataclasses
│   ├── parser.py             # File/directory/PR diff parsing
│   └── reporter.py          # Rich terminal output + markdown export
├── examples/
│   ├── sample_bad.py         # Intentionally flawed code for demo
│   └── sample_good.py        # Clean reference implementation
└── reports/                  # Auto-saved PR review reports (git-ignored)
```

## Environment Variables

| Variable            | Description            |
|---------------------|------------------------|
| `ANTHROPIC_API_KEY` | Your Anthropic API key |

## Tech Stack

| Component    | Library                              |
|--------------|--------------------------------------|
| LLM          | Anthropic Claude (claude-sonnet-4-6) |
| Terminal UI  | rich                                 |
| PR diffs     | GitHub CLI (`gh`)                    |
| Config       | python-dotenv                        |
