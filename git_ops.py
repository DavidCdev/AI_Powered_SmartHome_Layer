import subprocess
from pathlib import Path
from typing import List


class GitOps:
    def __init__(self, repo_path: str = "."):
        self.repo = Path(repo_path)

    def _run(self, args: List[str], **kwargs):
        return subprocess.run(args, cwd=str(self.repo), check=True, capture_output=True, text=True, **kwargs)

    def create_branch(self, branch_name: str, base: str = "HEAD") -> str:
        self._run(["git", "checkout", "-b", branch_name, base])
        return branch_name

    def commit_files(self, files: List[str], message: str, branch: str):
        # assumes current branch is already the target branch
        self._run(["git", "add", *files])
        self._run(["git", "commit", "-m", message])

    def push_branch(self, branch: str, remote: str = "origin"):
        self._run(["git", "push", "-u", remote, branch])

    def create_pr_with_gh(self, branch: str, title: str, body: str = "") -> bool:
        # Requires GitHub CLI `gh` to be installed and authenticated in user environment
        try:
            self._run(["gh", "pr", "create", "--fill", "--title", title, "--body", body])
            return True
        except Exception:
            return False


