#!/usr/bin/env python3
"""
AiCan Fly Repository Flattener
Enterprise-grade tool for converting repositories into LLM-friendly Markdown context
"""
import argparse
import fnmatch
import glob
import json
import logging
import os
from pathlib import Path
from typing import List, Set

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("repo_flattener")


class RepoFlattener:
    def __init__(self):
        self.default_excludes = {
            # Directories
            "node_modules/",
            ".git/",
            "dist/",
            "build/",
            "__pycache__/",
            ".pytest_cache/",
            "coverage/",
            ".nyc_output/",
            ".next/",
            ".nuxt/",
            "vendor/",
            "target/",
            ".vscode/",
            ".idea/",
            "tmp/",
            "temp/",
            "logs/",
            ".DS_Store/",
            # File patterns
            "*.log",
            "*.tmp",
            "*.cache",
            "*.lock",
            "*.pid",
            "*.swp",
            "*.swo",
            "*.pyc",
            "*.pyo",
            "*.class",
            "*.o",
            "*.so",
            "*.dylib",
            "*.dll",
            "*.exe",
            "*.bin",
            "*.zip",
            "*.tar",
            "*.gz",
            "*.rar",
            "*.7z",
            "*.jpg",
            "*.jpeg",
            "*.png",
            "*.gif",
            "*.bmp",
            "*.ico",
            "*.svg",
            "*.mp3",
            "*.mp4",
            "*.avi",
            "*.mov",
            "*.wmv",
            "*.flv",
            "*.webm",
            "*.pdf",
            "*.doc",
            "*.docx",
            "*.xls",
            "*.xlsx",
            "*.ppt",
            "*.pptx",
        }

        self.code_extensions = {
            ".py",
            ".js",
            ".ts",
            ".jsx",
            ".tsx",
            ".go",
            ".rs",
            ".java",
            ".c",
            ".cpp",
            ".h",
            ".hpp",
            ".cs",
            ".php",
            ".rb",
            ".swift",
            ".kt",
            ".scala",
            ".clj",
            ".hs",
            ".ml",
            ".f90",
            ".pl",
            ".r",
            ".sh",
            ".bash",
            ".zsh",
            ".fish",
            ".ps1",
            ".bat",
            ".cmd",
        }

        self.config_extensions = {
            ".json",
            ".yaml",
            ".yml",
            ".toml",
            ".ini",
            ".cfg",
            ".conf",
            ".xml",
            ".plist",
            ".env",
            ".dockerignore",
            ".gitignore",
            ".editorconfig",
            ".prettierrc",
            ".eslintrc",
        }

        self.doc_extensions = {".md", ".rst", ".txt", ".adoc", ".textile"}

    def should_exclude(self, path: str, excludes: Set[str]) -> bool:
        """Check if path should be excluded based on patterns"""
        path_parts = Path(path).parts

        # Check directory exclusions
        for part in path_parts:
            if f"{part}/" in excludes:
                return True

        # Check file pattern exclusions
        filename = os.path.basename(path)
        for pattern in excludes:
            if "*" in pattern and fnmatch.fnmatch(filename, pattern):
                return True
            elif pattern == filename:
                return True

        return False

    def get_file_category(self, filepath: str) -> str:
        """Categorize file based on extension"""
        ext = Path(filepath).suffix.lower()

        if ext in self.code_extensions:
            return "Code"
        elif ext in self.config_extensions:
            return "Configuration"
        elif ext in self.doc_extensions:
            return "Documentation"
        elif not ext:
            # Check for common files without extensions
            basename = os.path.basename(filepath).lower()
            if basename in {
                "dockerfile",
                "makefile",
                "rakefile",
                "gemfile",
                "procfile",
            }:
                return "Configuration"
            elif basename in {
                "readme",
                "license",
                "changelog",
                "authors",
                "contributors",
            }:
                return "Documentation"

        return "Other"

    def read_file_content(self, filepath: str) -> str:
        """Safely read file content with encoding detection"""
        encodings = ["utf-8", "latin-1", "cp1252", "iso-8859-1"]

        for encoding in encodings:
            try:
                with open(filepath, "r", encoding=encoding) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue
            except Exception as e:
                logger.warning(f"Error reading {filepath}: {e}")
                return f"[Error reading file: {e}]"

        return "[Binary file or encoding not supported]"

    def get_file_stats(self, content: str) -> dict:
        """Get basic file statistics"""
        lines = content.split("\n")
        return {
            "lines": len(lines),
            "characters": len(content),
            "words": len(content.split()) if content.strip() else 0,
        }

    def flatten_repository(
        self,
        repo_path: str,
        output_file: str,
        additional_excludes: Set[str] = None,
        include_stats: bool = True,
        max_file_size: int = 100000,
    ) -> None:
        """Flatten repository into LLM-friendly Markdown"""

        repo_path = os.path.abspath(repo_path)
        excludes = self.default_excludes.copy()

        if additional_excludes:
            excludes.update(additional_excludes)

        logger.info(f"Flattening repository: {repo_path}")
        logger.info(f"Output file: {output_file}")
        logger.info(f"Excludes: {len(excludes)} patterns")

        # Collect all files
        all_files = []
        total_files = 0
        excluded_files = 0

        for root, dirs, files in os.walk(repo_path):
            # Filter out excluded directories
            dirs[:] = [
                d
                for d in dirs
                if not self.should_exclude(os.path.join(root, d), excludes)
            ]

            for file in files:
                total_files += 1
                filepath = os.path.join(root, file)
                relative_path = os.path.relpath(filepath, repo_path)

                if self.should_exclude(relative_path, excludes):
                    excluded_files += 1
                    continue

                # Check file size
                try:
                    if os.path.getsize(filepath) > max_file_size:
                        logger.warning(
                            f"Skipping large file: {relative_path} ({os.path.getsize(filepath)} bytes)"
                        )
                        excluded_files += 1
                        continue
                except OSError:
                    excluded_files += 1
                    continue

                all_files.append((filepath, relative_path))

        logger.info(
            f"Processing {len(all_files)} files (excluded {excluded_files} of {total_files})"
        )

        # Group files by category
        categorized_files = {}
        for filepath, relative_path in all_files:
            category = self.get_file_category(filepath)
            if category not in categorized_files:
                categorized_files[category] = []
            categorized_files[category].append((filepath, relative_path))

        # Generate Markdown output
        with open(output_file, "w", encoding="utf-8") as out:
            # Header
            out.write(f"# AiCan Fly Repository Context\n\n")
            out.write(f"**Repository**: {os.path.basename(repo_path)}\n")
            out.write(f"**Generated**: {self._get_timestamp()}\n")
            out.write(f"**Total Files**: {len(all_files)}\n")
            out.write(f"**Excluded Files**: {excluded_files}\n\n")

            # Table of Contents
            out.write("## Table of Contents\n\n")
            for category in sorted(categorized_files.keys()):
                file_count = len(categorized_files[category])
                out.write(f"- [{category}](#{category.lower()}) ({file_count} files)\n")
            out.write("\n")

            # Repository structure
            out.write("## Repository Structure\n\n")
            out.write("```\n")
            self._write_tree_structure(out, repo_path, excludes)
            out.write("```\n\n")

            # Statistics
            if include_stats:
                out.write("## Statistics\n\n")
                total_lines = 0
                total_chars = 0

                for category, files in categorized_files.items():
                    out.write(f"### {category} Files\n\n")
                    out.write("| File | Lines | Characters |\n")
                    out.write("|------|-------|------------|\n")

                    for filepath, relative_path in sorted(files):
                        content = self.read_file_content(filepath)
                        stats = self.get_file_stats(content)
                        total_lines += stats["lines"]
                        total_chars += stats["characters"]

                        out.write(
                            f"| {relative_path} | {stats['lines']} | {stats['characters']} |\n"
                        )

                    out.write("\n")

                out.write(f"**Total Lines**: {total_lines:,}\n")
                out.write(f"**Total Characters**: {total_chars:,}\n\n")

            # File contents
            for category in sorted(categorized_files.keys()):
                files = categorized_files[category]
                out.write(f"## {category}\n\n")

                for filepath, relative_path in sorted(files):
                    out.write(f"### {relative_path}\n\n")

                    content = self.read_file_content(filepath)

                    if content.strip():
                        # Determine syntax highlighting
                        ext = Path(filepath).suffix.lower()
                        if ext in {
                            ".py": "python",
                            ".js": "javascript",
                            ".ts": "typescript",
                            ".json": "json",
                            ".yaml": "yaml",
                            ".yml": "yaml",
                            ".sh": "bash",
                            ".md": "markdown",
                            ".sql": "sql",
                            ".go": "go",
                            ".rs": "rust",
                            ".java": "java",
                            ".cpp": "cpp",
                            ".c": "c",
                            ".html": "html",
                            ".css": "css",
                            ".xml": "xml",
                        }.get(ext, "text"):
                            lang = {
                                ".py": "python",
                                ".js": "javascript",
                                ".ts": "typescript",
                                ".json": "json",
                                ".yaml": "yaml",
                                ".yml": "yaml",
                                ".sh": "bash",
                                ".md": "markdown",
                                ".sql": "sql",
                                ".go": "go",
                                ".rs": "rust",
                                ".java": "java",
                                ".cpp": "cpp",
                                ".c": "c",
                                ".html": "html",
                                ".css": "css",
                                ".xml": "xml",
                            }.get(ext, "text")
                        else:
                            lang = "text"

                        out.write(f"```{lang}\n")
                        out.write(content)
                        if not content.endswith("\n"):
                            out.write("\n")
                        out.write("```\n\n")
                    else:
                        out.write("*[Empty file]*\n\n")

        logger.info(f"Repository flattened successfully: {output_file}")
        logger.info(f"File size: {os.path.getsize(output_file):,} bytes")

    def _write_tree_structure(
        self, out, repo_path: str, excludes: Set[str], max_depth: int = 3
    ):
        """Write simplified tree structure"""

        def write_tree(path, prefix="", depth=0):
            if depth > max_depth:
                return

            try:
                items = sorted(os.listdir(path))
                dirs = [
                    item for item in items if os.path.isdir(os.path.join(path, item))
                ]
                files = [
                    item for item in items if os.path.isfile(os.path.join(path, item))
                ]

                # Filter excludes
                dirs = [d for d in dirs if not self.should_exclude(f"{d}/", excludes)][
                    :10
                ]  # Limit dirs
                files = [f for f in files if not self.should_exclude(f, excludes)][
                    :10
                ]  # Limit files

                for i, item in enumerate(dirs + files):
                    is_last = i == len(dirs + files) - 1
                    current_prefix = "└── " if is_last else "├── "
                    out.write(f"{prefix}{current_prefix}{item}\n")

                    if item in dirs and depth < max_depth:
                        next_prefix = prefix + ("    " if is_last else "│   ")
                        write_tree(os.path.join(path, item), next_prefix, depth + 1)

            except PermissionError:
                out.write(f"{prefix}[Permission Denied]\n")

        out.write(f"{os.path.basename(repo_path)}/\n")
        write_tree(repo_path)

    def _get_timestamp(self) -> str:
        """Get current timestamp"""
        from datetime import datetime

        return datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")


def main():
    parser = argparse.ArgumentParser(description="Flatten repository for LLM context")
    parser.add_argument(
        "repo_path",
        nargs="?",
        default=".",
        help="Repository path (default: current directory)",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="aican-fly-context.md",
        help="Output file (default: aican-fly-context.md)",
    )
    parser.add_argument(
        "-e",
        "--exclude",
        action="append",
        default=[],
        help="Additional exclude patterns",
    )
    parser.add_argument(
        "--max-size",
        type=int,
        default=100000,
        help="Maximum file size in bytes (default: 100KB)",
    )
    parser.add_argument(
        "--no-stats", action="store_true", help="Skip statistics generation"
    )

    args = parser.parse_args()

    flattener = RepoFlattener()
    flattener.flatten_repository(
        repo_path=args.repo_path,
        output_file=args.output,
        additional_excludes=set(args.exclude),
        include_stats=not args.no_stats,
        max_file_size=args.max_size,
    )


if __name__ == "__main__":
    main()
