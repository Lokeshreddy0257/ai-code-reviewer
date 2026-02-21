import json
from dataclasses import dataclass, field
from typing import Optional

import anthropic

SYSTEM_PROMPT = """You are a senior software engineer performing a thorough code review.
Analyze the provided code and return a JSON object with exactly this structure:

{
  "score": <float 0.0–10.0, overall code quality>,
  "summary": "<2-3 sentence overall assessment>",
  "issues": [
    {
      "line": <integer or null for file-level>,
      "severity": "critical" | "warning" | "suggestion",
      "category": "bug" | "security" | "performance" | "style" | "documentation" | "logic",
      "message": "<concise description of the problem>",
      "fix": "<specific, actionable fix>"
    }
  ]
}

Severity guide:
- critical: causes crashes, data loss, security vulnerabilities, or incorrect behavior
- warning:  code smells, potential bugs, non-idiomatic patterns, missing error handling
- suggestion: style improvements, documentation gaps, minor optimizations

Return ONLY valid JSON. No markdown fences, no explanations outside the JSON."""

# Languages detected by file extension
LANGUAGE_MAP = {
    ".py": "Python", ".js": "JavaScript", ".ts": "TypeScript",
    ".jsx": "React JSX", ".tsx": "React TSX", ".go": "Go",
    ".java": "Java", ".rs": "Rust", ".cpp": "C++", ".c": "C",
    ".cs": "C#", ".rb": "Ruby", ".php": "PHP", ".sh": "Shell",
    ".sql": "SQL", ".kt": "Kotlin", ".swift": "Swift",
}


@dataclass
class Issue:
    line: Optional[int]
    severity: str      # critical | warning | suggestion
    category: str      # bug | security | performance | style | documentation | logic
    message: str
    fix: str


@dataclass
class ReviewResult:
    filename: str
    language: str
    score: float
    summary: str
    issues: list[Issue] = field(default_factory=list)

    @property
    def critical_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "critical")

    @property
    def warning_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "warning")

    @property
    def suggestion_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "suggestion")


class CodeReviewer:
    """Reviews code using Claude and returns structured findings."""

    def __init__(self, api_key: str):
        self.client = anthropic.Anthropic(api_key=api_key)

    def review(self, code: str, filename: str, language: str) -> ReviewResult:
        """Review a single file's code. Returns a ReviewResult."""
        prompt = (
            f"File: {filename}\n"
            f"Language: {language}\n"
            f"Lines: {code.count(chr(10)) + 1}\n\n"
            f"```{language.lower()}\n{code}\n```"
        )

        response = self.client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )

        raw = response.content[0].text.strip()
        # Strip markdown fences if Claude adds them
        if raw.startswith("```"):
            raw = "\n".join(raw.split("\n")[1:])
        if raw.endswith("```"):
            raw = "\n".join(raw.split("\n")[:-1])

        data = json.loads(raw)

        issues = [
            Issue(
                line=item.get("line"),
                severity=item.get("severity", "suggestion"),
                category=item.get("category", "style"),
                message=item.get("message", ""),
                fix=item.get("fix", ""),
            )
            for item in data.get("issues", [])
        ]

        return ReviewResult(
            filename=filename,
            language=language,
            score=float(data.get("score", 5.0)),
            summary=data.get("summary", ""),
            issues=sorted(issues, key=lambda i: (
                {"critical": 0, "warning": 1, "suggestion": 2}.get(i.severity, 3),
                i.line or 9999,
            )),
        )
