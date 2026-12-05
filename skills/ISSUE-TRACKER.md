# Issue tracker

Where tickets live, and how skills read and write them. A skill that says "publish to the issue tracker" creates an issue (or a local file); one that says "fetch the ticket" reads it with its comments. Specs never go to a tracker: they live in the feature folder of the Obsidian vault.

## Pick the tracker

Take the first that applies:

1. The repo's `CLAUDE.md` or `AGENTS.md` names a tracker: use it.
2. The `origin` remote (`git remote -v`) points at a git host with issues enabled: use that host's section below. A host is recognised by its domain or by its CLI answering for it: `github.com` or GitHub Enterprise (`gh auth status`), `gitlab.com` or self-hosted GitLab (`glab auth status`), `codeberg.org`, Gitea or Forgejo (`tea login list`), `bitbucket.org`.
3. No remote, or a host without issues: local files.

When none of these settles it, or the user tracks work elsewhere (Jira, Linear, …), ask once, then offer to record the answer as a one-line `Issue tracker:` entry in the repo's `CLAUDE.md` (or `AGENTS.md` when that is the file the repo already has) so rule 1 settles it next time.

State the tracker you picked before the first write.

## Rules for every tracker

- **Target**: file only into the user's own project. A fork can default to its upstream, so before the first create of a session, check the target project (`gh repo view --json nameWithOwner`, `glab repo view`, `tea repo`) and confirm with the user when it isn't theirs.
- **Triage labels**: the skills use one role, `ready-for-agent` (fully specified, an agent can take it unattended). Its siblings are `needs-triage`, `needs-info`, `ready-for-human` and `wontfix`. When the project already uses another name for a role, apply that label; otherwise create the missing label before applying it.
- **Blocking**: use the tracker's native blocking link where it has one. Where it doesn't, or the call fails, put a `Blocked by: #<n>, #<n>` line at the top of the body. A ticket is unblocked when every blocker is closed.
- **Parent**: use native sub-issues where they exist; otherwise put `Part of #<parent>` at the top of the child body.
- **Closing**: post the explanation as a comment first, then close. Several CLIs drop a comment passed to the close command.

## GitHub (`gh`)

- **Create**: `gh issue create --title "..." --body "..."`, a heredoc for multi-line bodies.
- **Read**: `gh issue view <n> --json number,title,body,labels,comments`.
- **List**: `gh issue list --state open --label <label> --json number,title,labels`.
- **Comment / label / close**: `gh issue comment <n> --body "..."`, `gh issue edit <n> --add-label "..."` / `--remove-label "..."`, `gh issue close <n>`.
- **Sub-issue**: `gh issue create --parent <parent> ...` or `gh issue edit <parent> --add-sub-issue <child>` (`gh` 2.94+). Older `gh`: `gh api --method POST repos/{owner}/{repo}/issues/<parent>/sub_issues -F sub_issue_id=<child-db-id>`.
- **Blocking**: `gh issue create --blocked-by <n>,<n> ...` or `gh issue edit <child> --add-blocked-by <blocker>` (`gh` 2.94+). Older `gh`: `gh api --method POST repos/{owner}/{repo}/issues/<child>/dependencies/blocked_by -F issue_id=<blocker-db-id>`.
- **Database id** (the API takes it, not the `#number` or `node_id`): `gh api repos/{owner}/{repo}/issues/<n> --jq .id`.
- **Open blockers**: `gh api repos/{owner}/{repo}/issues/<n> --jq .issue_dependencies_summary.blocked_by` (0 means it can start).
- Issues and PRs share one number space: resolve a bare `#42` with `gh pr view 42`, falling back to `gh issue view 42`.

## GitLab (`glab`)

- **Create**: `glab issue create --title "..." --description "..."`.
- **Read**: `glab issue view <n> --comments` (`-F json` for machine-readable output).
- **List**: `glab issue list --label <label> -O json`.
- **Comment / label / close**: `glab issue note <n> --message "..."` (GitLab calls comments notes), `glab issue update <n> --label "..."` / `--unlabel "..."`, `glab issue close <n>`.
- **Parent**: `Part of #<parent>` in the description plus `glab issue create --linked-issues <parent> --link-type relates_to`.
- **Blocking**: post the `/blocked_by #<blocker>` quick action as a note: `glab issue note <child> --message "/blocked_by #<blocker>"`. Native blocking links need Premium or Ultimate; on the free tier use the `Blocked by:` line.
- **Labels**: `glab label create`.
- PRs are merge requests: `glab mr create`, `glab mr view`, `glab mr note`. Write MR descriptions with the `pr` skill. Issues and MRs are numbered separately.

## Gitea, Forgejo, Codeberg (`tea`)

`tea` speaks to Gitea and Forgejo alike; check `tea <command> --help` for flags.

- **Create / read / list**: `tea issues create --title "..." --description "..."`, `tea issues <n>`, `tea issues list`.
- **Comment / close**: `tea comment <n> "..."`, `tea issues close <n>`.
- **Blocking**: native issue dependencies when the repo enables them (set in the web UI); otherwise the `Blocked by:` line.
- Without `tea`, call the host's REST API (`/api/v1/repos/{owner}/{repo}/issues`) with a token from the environment.

## Bitbucket

Bitbucket teams usually track work in Jira: when the repo links a Jira project, Jira is the tracker (rule 1 or ask). Bitbucket Cloud's own per-repo issue tracker has no official CLI: use its REST API (`/2.0/repositories/{workspace}/{repo}/issues`) with a token from the environment, and the `Blocked by:` and `Part of` lines, since it has no native links.

## Local files

- One folder per feature, shared by every repo the feature touches: `~/Documents/Obsidian/features/<Feature-Name>/`.
- Tickets: `tickets/<NN>-<slug>.md` in that folder, numbered from `01`, one ticket per file.
- Triage state: a `Status:` line near the top of each ticket.
- Comments append at the bottom of the file under a `## Comments` heading.
