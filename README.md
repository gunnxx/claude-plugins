# claude-plugins

Personal Claude Code plugin marketplace.

| Plugin | Skill | What it does |
| --- | --- | --- |
| `book-doc` | `book-doc` | Book-style technical guides as HTML and LaTeX/PDF, with an optional three-column cheat sheet |
| `python-style` | `python-style` | Python code style conventions |
| `isaaclab-style` | `isaaclab-config` | Isaac Lab configclass conventions |
| `harness-report-and-viz` | `harness-report-and-viz` | Evaluation reports and episode replays of an AI agent's harness, as standalone HTML |
| `model-diagram` | `model-diagram` | Complete architecture figures of ML models as SVG, with real shapes and token counts, and print-ready A4 PDFs |
| `harness-explainer` | `harness-explainer` | Explainer pages of how an AI agent's harness works and what its training changes, with a step-by-step viewer of one recorded episode |

## Install

```bash
claude plugin marketplace add gunnxx/claude-plugins

# everywhere
claude plugin install book-doc@gunnxx-plugins
claude plugin install python-style@gunnxx-plugins
claude plugin install harness-report-and-viz@gunnxx-plugins
claude plugin install model-diagram@gunnxx-plugins
claude plugin install harness-explainer@gunnxx-plugins

# per project, from inside an Isaac Lab repo
claude plugin install isaaclab-style@gunnxx-plugins --scope project
```

## Update

Bump `version` in the plugin's `.claude-plugin/plugin.json`, push, then on each machine:

```bash
claude plugin marketplace update gunnxx-plugins
claude plugin update <plugin>@gunnxx-plugins
```
