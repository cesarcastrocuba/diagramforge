# Agent and contributor instructions

These rules apply to every contributor, human or AI, whatever tool or model is used. They describe
**roles, not products**. Status lives only in [`STATUS.md`](STATUS.md); decisions live only in
[`docs/decisions.md`](docs/decisions.md).

## Mission

Maintain DiagramForge, the diagram product of the forges: architecture diagrams written as YAML,
laid out once and drawn as SVG, PDF, PNG, draw.io, Mermaid, PlantUML and native Word and
PowerPoint shapes. DocForge, the books and MediaForge use it. The look comes from the caller's
tokens (`diagramforge.host`); document types, books and videos stay in their forge.

## Roles

| Role | Responsibility |
| --- | --- |
| **Owner** | Approves decisions marked *Owner*, new diagram types, icon pack licences and releases. Merges to `main`. |
| **Implementer** | Makes one scoped change in an exclusive write set, runs the checks and records evidence. |
| **Reviewer** | A *different* person or agent. Reviews the exact pull-request HEAD and posts classified findings. |

An implementer must never review or merge their own work.

## Workflow

1. Read `STATUS.md`, `docs/decisions.md` and the pull request or issue that scopes the change.
2. Create a short-lived branch from `main` named `<type>/<topic>`; the pull request title is a
   Conventional Commit.
3. Run `make check` (and `make full` before handoff) and record the commands and results in the
   pull request.
4. The Owner merges (squash only, except an import that must keep history) and approves releases.

## Rules

- DiagramForge imports no forge. What it needs from its caller goes through `diagramforge.host`
  (`tests/test_host_boundary.py`).
- A change to a golden SVG changes every published diagram of that kind: say so in the pull request
  and in `CHANGELOG.md`.
- Callers pin DiagramForge by a released commit; released tags are never moved or deleted.
- Never invent build results or validation claims. Report the commands actually run.
- No secrets, personal data or unlicensed third-party assets; vendor icons are never committed
  (each pack's `SOURCE.md` says where they come from and on which terms).
- Repository documentation is written in English.
