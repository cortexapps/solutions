# Cortex solutions

Tools, scripts and examples from the Cortex Solutions Engineering team that **customers and prospects can use themselves**: importers, CI steps, CLI helpers, Scaffolder templates and example configuration for [Cortex](https://www.cortex.io).

**This repository is public.** Everything in it can be read, forked, cached and indexed by anyone.

## Layout

```
<area>/<tool-name>/
  README.md      # what it does, prerequisites, how to run it, what it changes in a tenant
  ...            # the code or config
```

Use one folder per tool or example, grouped by area, for example `importers/`, `ci/`, `scaffolders/` or `examples/`. Every tool needs a README that a customer can follow without help from Cortex.

[`agent-skills/`](agent-skills/) holds reference specs and skills for AI coding agents: a spec for writing Cortex Workflows, and a skill that scaffolds a practice environment across GitHub, PagerDuty, Jira and Slack.

## Publishing checklist

Check all of these before opening a pull request:

- [ ] **Nothing internal.** No demo talk tracks, sandbox or Engrams details, internal tenant names, approval flows, roadmap or competitive notes.
- [ ] **No customer or prospect data.** No company names, people, repo or service names, site codes or architecture details from an engagement. Use made-up names.
- [ ] **No tenant IDs, URLs or secrets.** API keys, tokens and IDs come from environment variables or prompts. Example values are obviously fake and clearly marked.
- [ ] **Safe by default.** Scripts that write to a Cortex tenant show what they'll change first (`--dry-run`, or a plan by default) and touch only what they create.
- [ ] **Uses public APIs only.** Customers can run it with a normal API key.
- [ ] **It's yours to publish.** No code copied from places that don't allow redistribution.

Once something is pushed here, deleting it doesn't remove it from forks, caches or the git history. If something sensitive gets in, tell the team right away. Don't just fix it in a new commit.

## Contributing

Open a pull request into `master` and ask for a review from the Solutions Engineering team. Internal demo work lives in the team's private repository. Copy over only the clean, standalone parts that a customer should have.

## Archive

[`archive/`](archive/) holds this repo's earlier tools and examples, unchanged except for their location. They aren't maintained, but they're kept so existing links and forks still make sense. To bring one back, move it out of `archive/` in a pull request, then update it and give it a README.
