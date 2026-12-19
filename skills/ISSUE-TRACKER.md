# Issue tracker

Where tickets live and how skills use them: "publish" creates an issue (or local file); "fetch the ticket" reads it with its comments.

## Pick the tracker

First match wins:

1. The repo's `CLAUDE.md` or `AGENTS.md` names a tracker: use it.
2. The `origin` remote is under `gitlab.atomity.de/atomity/`: Nextcloud Deck.
3. The `origin` remote (`git remote -v`) points at a git host with issues enabled: use its section below. Recognise the host by domain or by its CLI answering for it: `github.com` or GitHub Enterprise (`gh auth status`), `gitlab.com` or self-hosted GitLab (`glab auth status`), `codeberg.org`, Gitea or Forgejo (`tea login list`), `bitbucket.org`.
4. No remote, or a host without issues: local files.

When none settles it, or the user tracks work elsewhere (Jira, Linear, …), ask once, then offer to record the answer as an `Issue tracker:` line in the repo's `CLAUDE.md` (or its existing `AGENTS.md`) so rule 1 settles it next time.

State the tracker you picked before the first write.

## Rules for every tracker

- **Target**: the user's own project. A fork can default to its upstream, so before a session's first create, check the target (`gh repo view --json nameWithOwner`, `glab repo view`, `tea repo`) and confirm with the user when it isn't theirs.
- **Triage labels**: the skills use one role, `ready-for-agent` (fully specified, an agent can take it unattended); siblings are `needs-triage`, `needs-info`, `ready-for-human` and `wontfix`. Apply the project's own name for a role when it has one; otherwise create the label first. Deck has none: see its section.
- **Blocking**: the native blocking link; without one, or when the call fails, a `Blocked by: #<n>, #<n>` line at the top of the body. A ticket is unblocked once every blocker is closed.
- **Parent**: native sub-issues; without them, `Part of #<parent>` at the top of the child body.
- **Closing**: comment the explanation first, then close; several CLIs drop a comment passed to the close command.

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

## Nextcloud Deck (`deck`)

`deck` (run it bare for usage) works on one board, `$DECK_BOARD`. Tickets are cards, referenced as `deck-<id>`.

- **Create**: `deck add "title" -d "..."`, a heredoc for multi-line bodies; prints `deck-<id>` and the card URL. `-s <stack>` picks the column (default: the first), `-l <label>` adds a label.
- **Read**: `deck show <id>`, with comments.
- **Edit**: `deck edit <id> -d "..."` replaces the description; read it first with `deck show`.
- **List**: `deck ls [-s <stack>] [-u <user>]`; `✓` marks done cards. `deck ls -a` lists archived ones.
- **Comment / label / assign**: `deck comment <id> "..."`, `deck label <id> <label>`, `deck assign <id> [nextcloud-user]` and `deck unassign <id> [nextcloud-user]` (default: you). `deck mv <id> <stack>` moves it between columns (To Do, In Progress, Done).
- **Checklist**: `deck check <id> <text>` ticks the one open `- [ ]` item containing the text, e.g. a GitLab issue reference on a feature card.
- **Close**: delivered: `deck done <id>` (marks it done and moves it to the Done stack). Dropped: comment why, `deck archive <id>` (`deck unarchive <id>` undoes it), and update the `Blocked by:` lines of the tickets it blocked.
- **Triage labels**: none. Labels describe a ticket's content only, so skip the triage step.
- **Blocking / Parent**: no native links: `Blocked by: deck-<id>, deck-<id>` and `Part of deck-<id>` lines at the top of the description. A ticket is unblocked once every blocker is done.
- **Code**: branch `deck-<id>-<slug>`, and the MR description links the card; `Closes #<n>` only closes GitLab issues.

## Gitea, Forgejo, Codeberg (`tea`)

`tea` speaks to Gitea and Forgejo alike; check `tea <command> --help` for flags.

- **Create / read / list**: `tea issues create --title "..." --description "..."`, `tea issues <n>`, `tea issues list`.
- **Comment / close**: `tea comment <n> "..."`, `tea issues close <n>`.
- **Blocking**: native issue dependencies when the repo enables them (set in the web UI); otherwise the `Blocked by:` line.
- Without `tea`, call the host's REST API (`/api/v1/repos/{owner}/{repo}/issues`) with a token from the environment.

## Bitbucket

A repo linking a Jira project uses Jira (rule 1, or ask). Bitbucket Cloud's own issue tracker has no official CLI: use its REST API (`/2.0/repositories/{workspace}/{repo}/issues`) with a token from the environment, and the `Blocked by:` and `Part of` lines, since it has no native links.

## Local files

- Tickets: `tickets/<NN>-<slug>.md` in the feature folder (CLAUDE.md's **Feature state**), numbered from `01`, one ticket per file.
- Triage state: a `Status:` line near the top.
- Comments: appended under a `## Comments` heading at the bottom.
