# Specs and skills for AI agents

Reference specs and agent skills that help an AI coding agent (Claude Code, Cursor, Copilot and others) build things in Cortex correctly: the schemas, patterns and known gotchas that aren't obvious from the API reference alone.

| File | What it covers |
|---|---|
| [`cortex-workflows-spec.md`](cortex-workflows-spec.md) | Writing Cortex Workflows as YAML: structure, action types, template variables, async HTTP callbacks, GitHub Actions integration and common mistakes |

## How to use them

Download a spec into your project, then point your agent at it:

```bash
curl -sSL -o docs/cortex-workflows-spec.md \
  https://raw.githubusercontent.com/cortexapps/solutions/master/agent-skills/cortex-workflows-spec.md
```

- **Claude Code:** add `@docs/cortex-workflows-spec.md` to your `CLAUDE.md`, or mention the file in your prompt.
- **Other agents:** add it to the agent's rules or context files, or attach it to the conversation.

Then ask for what you want, for example: "Using docs/cortex-workflows-spec.md, write a Cortex workflow that asks for a service name and triggers our provisioning GitHub Action."

## Adding a spec or skill

- **Specs** are single Markdown files: `agent-skills/<topic>-spec.md`.
- **Skills** go in their own folder with a `SKILL.md`: `agent-skills/<skill-name>/SKILL.md`, plus any files the skill needs.

Write for an agent that has never seen Cortex: show real YAML or JSON, say what's required, and list the mistakes it's likely to make. Use only made-up names, and run through the publishing checklist in the [main README](../README.md) before opening a pull request.
