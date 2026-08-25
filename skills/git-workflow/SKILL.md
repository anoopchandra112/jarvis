---
name: git-workflow
purpose: Safe version control operations, atomic commits, branch management, and diff reviews.
when_to_use:
  - git
  - commit
  - branch
  - checkout
  - diff
  - version control
tools_required:
  - git_status
  - git_diff
  - git_log
  - git_branch
  - git_commit
constraints:
  - Check `git status` and `git diff` before modifying or staging files.
  - Never run destructive git reset --hard or git clean without explicit confirmation.
  - "Write concise, imperative commit messages (e.g., 'feat: add oauth2 token validation')."
expected_output: Clean Git state and atomic commits.
---

# Git Workflow Skill

## Checklist
1. Review `git status` to identify modified/untracked files.
2. Review `git diff` to ensure no stray debug code or credentials are staged.
3. Commit with semantic prefixes (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`).
