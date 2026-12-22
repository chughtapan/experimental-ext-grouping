---
name: synthesize-workflows
description: Build and optimize workflow-oriented MCP skills from real or synthetic task requests, tool traces, and outcome checks. Use when deciding which tools stay visible, which belong together, or why an agent opens the wrong skills in a target harness.
---

# Synthesize workflow skills

Deliver a runnable catalog, a reproducible comparison and the evidence for accepting or rejecting it. Keep experiment artifacts outside this skill. Use the user's actual harness and pricing. Preserve tool identities, authorization, and complete reachability across the union of all groups and visible tools.

## Establish the workload

1. Collect representative requests and their expected observable outcomes. Mix ordinary jobs, rare operations, multi-app jobs, ambiguous wording, near misses and requests needing no skill. Label synthetic cases and their source. Define acceptable alternatives and forbidden side effects before collecting answers.
2. Split by task family before optimization. Use training traces to propose groups, tuning cases to debug discovery, and untouched families for a final paired check. Keep paraphrases together. Freeze the model, tool versions, permissions, budget, scoring and initial state per case. Use fresh disposable fixtures for actions.
3. Run flat discovery and the incumbent on the same cases. Record task ID, outcome, ordered API names, skill reads and errors, model attempts, billing usage by category and latency. Keep arguments and private payloads out of shared artifacts. A trace is evidence of one approach. Review mistakes, retries and alternate successful paths before treating a tool as required. Keep failures in the outcome denominator.

## Placement and evaluation rules

Keep tools directly visible when required or economical. A fully flat catalog is a valid outcome. Each remaining tool may belong to one or many skills. Preserve the same server-local identity and schema in every group. Loading two skills must expose a shared tool only once. No nested skill hierarchy is required.

Start each episode cold. Price all input on the first model request as fresh even if the provider reports a cache hit. Preserve measured reuse on later requests. Keep original counters for audit and label normalized prices as estimates. Exclude incomplete first-request records from paired cost comparisons.

## A. Optimize the groups assuming perfect discovery

Use [the simulator contract](references/simulation.md) to replay required tool sets. Start with the bundled script. It needs only Python.

```sh
uv run --no-project python "$SKILL/scripts/simulate.py" train.json > fit.json
uv run --no-project python "$SKILL/scripts/generate.py" train.json > draft.json
uv run --no-project python "$SKILL/scripts/test_simulate.py"
uv run --no-project python "$SKILL/scripts/simulate.py" train.json --plan proposed.json > replay.json
```

Set SKILL to this skill directory. Compare the flat, app and proposed costs. Review frequency, pairs, accepted moves and selected reads. Manually consider alternative splits, overlaps, demotions and cross-app bundles. Keep the best feasible layout. Explain the intended job for each group with a verb and object. Give the reader enough procedural guidance to handle prerequisites, pagination, state checks and errors. Preserve an explicit path for rare and unseen tools.

### Train on gaps in the recorded workflows

First generate a control from recorded traces alone. Look for jobs that open a large fallback to use just one or two tools. Write a small batch of synthetic traces for those gaps using real tool names, prerequisites, state checks and estimated turns. Vary one thing at a time. For example, queue a track by title or from a playlist, then download from those same two sources. This helps separate shared lookup tools from action-specific tools. Include a nearby job that should stop after lookup.

[Refit with the extra traces](references/simulation.md#fit-a-mixed-workload). Check which tools moved out of the fallback and whether shared prerequisites remain accessible on each path. Replay both catalogs separately on recorded and synthetic baskets. Each extra row changes the weight of its workflow. If recorded costs rise, try fewer examples or a smaller split. Test both drafts on the same live requests before tuning descriptions. For bulk jobs, check call counts and total cost alongside exposed tools. A playlist download can use one narrow skill yet spend more by calling the download tool for more tracks. Verify the intended item set before crediting savings.

## Test generation explicitly

Generate a fresh plan from traces in a clean directory. Exercise both a workload that favors direct tools and one with a shared prerequisite. Check the exact top-level set, full reachability, independent discovery of the shared tool from each workflow, deduplication after both reads, dispatch and reset. Bind the new output to the target harness and run real tasks before editing the draft. Preserve this score separately from reviewed versions. The draft derives text from names and needs editorial review.

## B. Optimize discovery with membership fixed

Bind the plan to the live server. In Skills v2 retain the skill URI, expose tool definitions through skills/get and invoke tools by name. Run ordinary agents with no oracle hints. Use [the evaluation guide](references/evaluation.md) to compare actual reads, tool availability, task checks and cost against the incumbent. Review errors before changing descriptions. Edit only names and descriptions in this phase, freeze bodies and membership, and rerun the same tuning cases. Track the mapping if names change.

## Alternate and stop

Feed demonstrated grouping problems back into A, rerun the oracle, then retest discovery. Prefer the cheapest version meeting the predeclared outcome and safety constraints. Report ties or tradeoffs when noise prevents a clear choice. Stop at the agreed budget, no material improvement, or a regression. Keep the incumbent when evidence is insufficient. Freeze the candidate before the held-out run. Report failed attempts, cache assumptions and uncertainty alongside spend per task and total spend divided by successes. Never use the simulator estimate as a live bill.
