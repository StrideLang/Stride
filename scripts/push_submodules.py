#!/usr/bin/env python3
"""
Cross-platform script to push committed changes in all git submodules
and report any uncommitted changes.

Works on Windows, macOS, and Linux with Python 3.6+.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple


class Colors:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    RED = "\033[31m"
    CYAN = "\033[36m"

    @classmethod
    def disable_if_needed(cls) -> None:
        if not sys.stdout.isatty() or os.environ.get("NO_COLOR"):
            cls.RESET = ""
            cls.BOLD = ""
            cls.GREEN = ""
            cls.YELLOW = ""
            cls.BLUE = ""
            cls.RED = ""
            cls.CYAN = ""


def log_info(msg: str) -> None:
    print(f"{Colors.BLUE}[INFO]{Colors.RESET} {msg}")


def log_success(msg: str) -> None:
    print(f"{Colors.GREEN}[OK]{Colors.RESET} {msg}")


def log_warn(msg: str) -> None:
    print(f"{Colors.YELLOW}[WARN]{Colors.RESET} {msg}")


def log_error(msg: str) -> None:
    print(f"{Colors.RED}[ERROR]{Colors.RESET} {msg}")


def run_git(args: List[str], cwd: Optional[Path] = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git"] + args,
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def get_repo_root() -> Path:
    res = run_git(["rev-parse", "--show-toplevel"])
    if res.returncode == 0 and res.stdout.strip():
        return Path(res.stdout.strip()).resolve()
    return Path(__file__).resolve().parent.parent


def get_submodules(root: Path) -> List[Tuple[str, Path]]:
    gitmodules = root / ".gitmodules"
    if not gitmodules.is_file():
        return []

    res = run_git(
        ["config", "--file", ".gitmodules", "--get-regexp", r"submodule\..*\.path"],
        cwd=root,
    )
    if res.returncode != 0 or not res.stdout.strip():
        return []

    submodules: List[Tuple[str, Path]] = []
    for line in res.stdout.strip().splitlines():
        parts = line.strip().split(maxsplit=1)
        if len(parts) == 2:
            key, rel_path = parts
            name = key.split(".")[1]
            submodules.append((name, (root / rel_path).resolve()))
    return submodules


def get_uncommitted_changes(repo_dir: Path) -> Dict[str, List[str]]:
    """Return staged, modified (unstaged), and untracked file lists."""
    res = run_git(["status", "--porcelain"], cwd=repo_dir)
    staged: List[str] = []
    unstaged: List[str] = []
    untracked: List[str] = []

    if res.returncode != 0:
        return {"staged": staged, "unstaged": unstaged, "untracked": untracked}

    for line in res.stdout.splitlines():
        if len(line) < 4:
            continue
        x, y = line[0], line[1]
        file_path = line[3:]
        if x == "?" and y == "?":
            untracked.append(file_path)
        else:
            if x not in (" ", "?"):
                staged.append(file_path)
            if y not in (" ", "?"):
                unstaged.append(file_path)

    return {"staged": staged, "unstaged": unstaged, "untracked": untracked}


def get_current_branch(repo_dir: Path) -> Optional[str]:
    res = run_git(["symbolic-ref", "--short", "HEAD"], cwd=repo_dir)
    if res.returncode == 0 and res.stdout.strip():
        return res.stdout.strip()
    return None


def get_ahead_count(repo_dir: Path, remote: str, branch: str) -> Tuple[Optional[int], bool]:
    """
    Return (ahead_count, has_upstream).
    If no upstream/remote-tracking branch exists, ahead_count is None.
    """
    upstream_res = run_git(
        ["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"],
        cwd=repo_dir,
    )
    if upstream_res.returncode == 0 and upstream_res.stdout.strip():
        target = upstream_res.stdout.strip()
        has_upstream = True
    else:
        remote_ref = f"{remote}/{branch}"
        ref_check = run_git(["rev-parse", "--verify", remote_ref], cwd=repo_dir)
        if ref_check.returncode != 0:
            return None, False
        target = remote_ref
        has_upstream = False

    count_res = run_git(["rev-list", "--count", f"{target}..HEAD"], cwd=repo_dir)
    if count_res.returncode == 0 and count_res.stdout.strip().isdigit():
        return int(count_res.stdout.strip()), has_upstream
    return None, has_upstream


def process_submodule(
    name: str,
    path: Path,
    remote: str,
    dry_run: bool,
    check_only: bool,
) -> Dict[str, object]:
    result: Dict[str, object] = {
        "name": name,
        "branch": None,
        "dirty": False,
        "changes": {"staged": [], "unstaged": [], "untracked": []},
        "ahead": 0,
        "push_status": "up to date",
        "error": False,
    }

    if not path.exists() or not (path / ".git").exists():
        log_warn(f"{name}: submodule is not initialized at {path}")
        result["push_status"] = "not initialized"
        return result

    changes = get_uncommitted_changes(path)
    result["changes"] = changes
    dirty = bool(changes["staged"] or changes["unstaged"] or changes["untracked"])
    result["dirty"] = dirty

    if dirty:
        parts = []
        if changes["staged"]:
            parts.append(f"{len(changes['staged'])} staged")
        if changes["unstaged"]:
            parts.append(f"{len(changes['unstaged'])} modified")
        if changes["untracked"]:
            parts.append(f"{len(changes['untracked'])} untracked")
        log_warn(f"{name}: uncommitted changes ({', '.join(parts)})")

    branch = get_current_branch(path)
    result["branch"] = branch
    if not branch:
        log_warn(f"{name}: detached HEAD; skipping push")
        result["push_status"] = "skipped (detached HEAD)"
        return result

    ahead, has_upstream = get_ahead_count(path, remote, branch)
    result["ahead"] = ahead

    if ahead == 0:
        log_success(f"{name} ({branch}): up to date with {remote}")
        result["push_status"] = "up to date"
        return result

    ahead_desc = f"{ahead} commit(s) ahead" if ahead is not None else "no upstream branch"
    if check_only:
        log_info(f"{name} ({branch}): {ahead_desc} (check-only, not pushing)")
        result["push_status"] = f"pending ({ahead_desc})"
        return result

    push_cmd = ["push", remote, branch] if has_upstream else ["push", "-u", remote, branch]
    if dry_run:
        log_info(f"[DRY-RUN] {name} ({branch}): would run `git {' '.join(push_cmd)}` ({ahead_desc})")
        result["push_status"] = f"would push ({ahead_desc})"
        return result

    log_info(f"{name} ({branch}): pushing {ahead_desc} to {remote}...")
    push_res = run_git(push_cmd, cwd=path)
    if push_res.returncode != 0:
        err = push_res.stderr.strip() or push_res.stdout.strip() or f"exit code {push_res.returncode}"
        log_error(f"{name} ({branch}): push failed:\n{err}")
        result["push_status"] = "push failed"
        result["error"] = True
        return result

    log_success(f"{name} ({branch}): pushed to {remote}")
    result["push_status"] = f"pushed ({ahead_desc})"
    return result


def main() -> int:
    Colors.disable_if_needed()

    parser = argparse.ArgumentParser(
        description="Push committed changes in all git submodules and report uncommitted changes."
    )
    parser.add_argument(
        "--submodule", "-s",
        nargs="+",
        help="Specific submodule name(s) to process. Defaults to all submodules.",
    )
    parser.add_argument(
        "--remote",
        default="origin",
        help="Git remote to push to (default: 'origin').",
    )
    parser.add_argument(
        "--dry-run", "-n",
        action="store_true",
        help="Show what would be pushed without pushing.",
    )
    parser.add_argument(
        "--check-only", "-c",
        action="store_true",
        help="Only check submodule status and uncommitted changes without pushing.",
    )
    parser.add_argument(
        "--fail-on-dirty",
        action="store_true",
        help="Exit with non-zero status if any submodule has uncommitted changes.",
    )
    args = parser.parse_args()

    root = get_repo_root()
    all_submodules = get_submodules(root)
    if not all_submodules:
        log_warn("No submodules found in .gitmodules.")
        return 0

    submodules = all_submodules
    if args.submodule:
        wanted = set(args.submodule)
        submodules = [(n, p) for (n, p) in all_submodules if n in wanted]
        if not submodules:
            log_error(f"None of the specified submodules {args.submodule} were found.")
            return 1

    print(f"{Colors.BOLD}Processing {len(submodules)} submodule(s) in {root}{Colors.RESET}\n")
    results = [
        process_submodule(
            name=name,
            path=path,
            remote=args.remote,
            dry_run=args.dry_run,
            check_only=args.check_only,
        )
        for name, path in submodules
    ]

    print(f"\n{Colors.BOLD}{Colors.CYAN}==> Summary{Colors.RESET}")
    any_error = False
    any_dirty = False
    for r in results:
        if r["error"]:
            any_error = True
        if r["dirty"]:
            any_dirty = True
        branch_str = f" ({r['branch']})" if r["branch"] else ""
        dirty_str = f"{Colors.YELLOW}dirty{Colors.RESET}" if r["dirty"] else f"{Colors.GREEN}clean{Colors.RESET}"
        print(f"  * {Colors.BOLD}{r['name']}{Colors.RESET}{branch_str}: {r['push_status']} | working tree: {dirty_str}")

    if any_error:
        return 1
    if args.fail_on_dirty and any_dirty:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
