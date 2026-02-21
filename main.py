#!/usr/bin/env python3
"""AI Code Reviewer — Claude-powered code review for files, directories, and GitHub PRs."""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel

from src.parser import detect_language, iter_directory, parse_pr_diff, read_file
from src.reporter import export_markdown, print_result, print_summary
from src.reviewer import CodeReviewer

load_dotenv()
console = Console()


def get_api_key(args) -> str:
    key = getattr(args, "api_key", None) or os.getenv("ANTHROPIC_API_KEY")
    if not key:
        console.print(
            "[red]Error: Anthropic API key required.\n"
            "Set ANTHROPIC_API_KEY env var or pass --api-key[/red]"
        )
        sys.exit(1)
    return key


def cmd_file(args) -> None:
    """Review a single file."""
    reviewer = CodeReviewer(get_api_key(args))
    path = Path(args.path)

    try:
        code, language = read_file(path)
    except FileNotFoundError as e:
        console.print(f"[red]{e}[/red]")
        sys.exit(1)

    if language == "Unknown":
        console.print(f"[yellow]Warning: unknown file type '{path.suffix}', reviewing as plain text[/yellow]")
        language = "Text"

    console.print(f"\n[dim]Reviewing {path.name} ({language})...[/dim]")

    with console.status("[bold yellow]Claude is reviewing your code...[/bold yellow]", spinner="dots"):
        result = reviewer.review(code, path.name, language)

    print_result(result)

    if args.output:
        out = export_markdown([result], args.output)
        console.print(f"[dim]Report saved → {out}[/dim]")


def cmd_dir(args) -> None:
    """Review all source files in a directory."""
    reviewer = CodeReviewer(get_api_key(args))
    root = Path(args.path)

    files = list(iter_directory(root))
    if not files:
        console.print(f"[yellow]No reviewable source files found in '{root}'[/yellow]")
        sys.exit(0)

    console.print(
        Panel.fit(
            f"[bold cyan]AI Code Reviewer[/bold cyan]\n"
            f"[dim]Found {len(files)} file(s) to review in [bold]{root}[/bold][/dim]",
            border_style="cyan",
        )
    )

    results = []
    for i, file_path in enumerate(files, 1):
        rel = file_path.relative_to(root)
        console.print(f"[dim]({i}/{len(files)})[/dim] Reviewing [cyan]{rel}[/cyan]...")
        try:
            code, language = read_file(file_path)
            with console.status("[bold yellow]Analyzing...[/bold yellow]", spinner="dots"):
                result = reviewer.review(code, str(rel), language)
            results.append(result)
            print_result(result)
        except Exception as e:
            console.print(f"  [red]Skipped — {e}[/red]\n")

    print_summary(results)

    if args.output:
        out = export_markdown(results, args.output)
        console.print(f"[dim]Report saved → {out}[/dim]")


def cmd_pr(args) -> None:
    """Review a GitHub Pull Request."""
    reviewer = CodeReviewer(get_api_key(args))

    console.print(
        Panel.fit(
            f"[bold cyan]AI Code Reviewer[/bold cyan]\n"
            f"[dim]Fetching PR [bold]#{args.number}[/bold]"
            + (f" from {args.repo}" if args.repo else "")
            + "[/dim]",
            border_style="cyan",
        )
    )

    try:
        files = list(parse_pr_diff(args.number, repo=args.repo))
    except RuntimeError as e:
        console.print(f"[red]{e}[/red]")
        sys.exit(1)

    if not files:
        console.print("[yellow]No reviewable files found in this PR.[/yellow]")
        sys.exit(0)

    console.print(f"[dim]Found {len(files)} changed file(s) to review[/dim]\n")

    results = []
    for i, (filename, code, language) in enumerate(files, 1):
        console.print(f"[dim]({i}/{len(files)})[/dim] Reviewing [cyan]{filename}[/cyan] ({language})...")
        try:
            with console.status("[bold yellow]Analyzing...[/bold yellow]", spinner="dots"):
                result = reviewer.review(code, filename, language)
            results.append(result)
            print_result(result)
        except Exception as e:
            console.print(f"  [red]Skipped — {e}[/red]\n")

    print_summary(results)

    # Auto-save PR report
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    default_out = args.output or f"reports/pr_{args.number}_{timestamp}.md"
    out = export_markdown(results, default_out)
    console.print(f"[dim]Report saved → {out}[/dim]")


def main():
    parser = argparse.ArgumentParser(
        description="AI Code Reviewer — Claude-powered code review",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Commands:
  file <path>          Review a single source file
  dir  <path>          Review all source files in a directory
  pr   <number>        Review a GitHub Pull Request

Examples:
  python main.py file src/app.py
  python main.py dir ./my_project --output reports/review.md
  python main.py pr 42
  python main.py pr 42 --repo owner/repo
        """,
    )
    parser.add_argument("--api-key", help="Anthropic API key (or set ANTHROPIC_API_KEY)")
    sub = parser.add_subparsers(dest="command", required=True)

    # file subcommand
    p_file = sub.add_parser("file", help="Review a single file")
    p_file.add_argument("path", help="Path to source file")
    p_file.add_argument("--output", "-o", help="Save markdown report to this path")
    p_file.set_defaults(func=cmd_file)

    # dir subcommand
    p_dir = sub.add_parser("dir", help="Review all source files in a directory")
    p_dir.add_argument("path", help="Path to directory")
    p_dir.add_argument("--output", "-o", help="Save markdown report to this path")
    p_dir.set_defaults(func=cmd_dir)

    # pr subcommand
    p_pr = sub.add_parser("pr", help="Review a GitHub Pull Request")
    p_pr.add_argument("number", type=int, help="PR number")
    p_pr.add_argument("--repo", "-r", help="GitHub repo (owner/repo), defaults to current repo")
    p_pr.add_argument("--output", "-o", help="Save markdown report to this path")
    p_pr.set_defaults(func=cmd_pr)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
