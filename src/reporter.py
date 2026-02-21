"""Rich terminal display and markdown report export."""

from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .reviewer import ReviewResult

console = Console()

SEVERITY_STYLE = {
    "critical":   ("red", "✖"),
    "warning":    ("yellow", "⚠"),
    "suggestion": ("cyan", "◈"),
}

CATEGORY_ICON = {
    "bug":           "🐛",
    "security":      "🔒",
    "performance":   "⚡",
    "style":         "✨",
    "documentation": "📄",
    "logic":         "🧠",
}


def _score_color(score: float) -> str:
    if score >= 8.0:
        return "green"
    if score >= 6.0:
        return "yellow"
    return "red"


def print_result(result: ReviewResult) -> None:
    """Print a ReviewResult to the terminal using rich."""
    score_color = _score_color(result.score)

    # Header panel
    console.print(
        Panel.fit(
            f"[bold]{result.filename}[/bold]  [{score_color}]Score: {result.score:.1f}/10[/{score_color}]\n"
            f"[dim]{result.language}[/dim]  "
            f"[red]{result.critical_count} critical[/red]  "
            f"[yellow]{result.warning_count} warnings[/yellow]  "
            f"[cyan]{result.suggestion_count} suggestions[/cyan]\n\n"
            f"[italic]{result.summary}[/italic]",
            title="[bold cyan]Code Review[/bold cyan]",
            border_style="cyan",
        )
    )

    if not result.issues:
        console.print("[green]  No issues found — clean code![/green]\n")
        return

    table = Table(
        show_header=True,
        header_style="bold blue",
        border_style="dim",
        expand=True,
    )
    table.add_column("Line", style="dim", width=5, justify="right")
    table.add_column("Sev", width=10)
    table.add_column("Category", width=14)
    table.add_column("Issue", ratio=2)
    table.add_column("Fix", ratio=3)

    for issue in result.issues:
        style, icon = SEVERITY_STYLE.get(issue.severity, ("white", "•"))
        cat_icon = CATEGORY_ICON.get(issue.category, "")
        line_str = str(issue.line) if issue.line else "—"

        table.add_row(
            line_str,
            Text(f"{icon} {issue.severity}", style=style),
            f"{cat_icon} {issue.category}",
            issue.message,
            f"[dim]{issue.fix}[/dim]",
        )

    console.print(table)
    console.print()


def print_summary(results: list[ReviewResult]) -> None:
    """Print a multi-file summary table."""
    if len(results) <= 1:
        return

    avg_score = sum(r.score for r in results) / len(results)
    total_critical = sum(r.critical_count for r in results)
    total_warnings = sum(r.warning_count for r in results)
    total_suggestions = sum(r.suggestion_count for r in results)

    console.print(
        Panel.fit(
            f"[bold]Files reviewed:[/bold] {len(results)}   "
            f"[bold]Avg score:[/bold] [{_score_color(avg_score)}]{avg_score:.1f}/10[/{_score_color(avg_score)}]\n"
            f"[red]{total_critical} critical[/red]  "
            f"[yellow]{total_warnings} warnings[/yellow]  "
            f"[cyan]{total_suggestions} suggestions[/cyan]",
            title="[bold cyan]Review Summary[/bold cyan]",
            border_style="cyan",
        )
    )

    table = Table(
        show_header=True, header_style="bold blue", border_style="dim"
    )
    table.add_column("File", style="white")
    table.add_column("Lang", style="dim")
    table.add_column("Score", justify="center")
    table.add_column("Critical", justify="center", style="red")
    table.add_column("Warnings", justify="center", style="yellow")
    table.add_column("Suggestions", justify="center", style="cyan")

    for r in sorted(results, key=lambda x: x.score):
        sc = _score_color(r.score)
        table.add_row(
            r.filename,
            r.language,
            f"[{sc}]{r.score:.1f}[/{sc}]",
            str(r.critical_count),
            str(r.warning_count),
            str(r.suggestion_count),
        )

    console.print(table)
    console.print()


def export_markdown(results: list[ReviewResult], output_path: str) -> str:
    """Export all results as a Markdown report. Returns the file path."""
    lines = [
        "# AI Code Review Report",
        f"*Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*",
        "",
    ]

    if len(results) > 1:
        avg_score = sum(r.score for r in results) / len(results)
        total_issues = sum(len(r.issues) for r in results)
        lines += [
            "## Summary",
            f"| Files | Avg Score | Total Issues |",
            f"|-------|-----------|--------------|",
            f"| {len(results)} | {avg_score:.1f}/10 | {total_issues} |",
            "",
        ]

    for result in results:
        lines += [
            f"## {result.filename}",
            f"**Language:** {result.language}  |  **Score:** {result.score:.1f}/10",
            "",
            f"> {result.summary}",
            "",
        ]

        if not result.issues:
            lines += ["✅ No issues found.", ""]
            continue

        lines += [
            "| Line | Severity | Category | Issue | Fix |",
            "|------|----------|----------|-------|-----|",
        ]
        for issue in result.issues:
            icon, _ = SEVERITY_STYLE.get(issue.severity, ("", "•"))
            line_str = str(issue.line) if issue.line else "—"
            lines.append(
                f"| {line_str} | {issue.severity} | {issue.category} "
                f"| {issue.message} | {issue.fix} |"
            )
        lines.append("")

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    Path(output_path).write_text("\n".join(lines), encoding="utf-8")
    return output_path
