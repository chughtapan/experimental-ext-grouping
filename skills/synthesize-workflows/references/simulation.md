# Reference simulator

Use a small representative set of manual requests, sampled production intents with sensitive data removed, or synthetic cases grounded in the catalog. Keep expected outcomes separate from the agent prompt. Map the collected traces to an input like this one.

```json
{
  "tools": {"account": 80, "mail__find": 200, "mail__read": 170, "mail__send": 290},
  "always": ["account"],
  "rates": {"input": 2, "cached": 0.1, "output": 10},
  "reader": 180, "read_output": 40,
  "tasks": [
    {"id":"receipt","tools":["account","mail__find","mail__read"],"turns":6},
    {"id":"compose","tools":["account","mail__send"],"turns":4}
  ]
}
```

Use tokens for schema sizes and USD per million tokens for rates. Measure serialized model-facing schemas with the target tokenizer. Supply one row per rollout with a unique ID and at least one model request. Use flat model request counts for turns. A tool counts once per basket regardless of loops. Inspect false starts and missing steps on failed trajectories. Repeat with successful traces only as a sensitivity check. The simulator gives all rows equal weight.

A candidate plan looks like this.

```json
{
  "always":["account"],
  "groups":{
    "find-mail":{"tools":["mail__find","mail__read"],"notice":32,"body":80},
    "send-mail":{"tools":["mail__send"],"notice":32,"body":80}
  }
}
```

The two numeric fields estimate each always-visible skill notice and the retrieved Markdown plus framing. Defaults are shown above. Use measured values after writing descriptions. Additional fields such as description and instructions pass through the experiment adapter. The simulator requires all allowed tools to be reachable. Group overlap is allowed and repeated definitions are charged once. Top-level tools cannot also be grouped.

## Interpreting results

For every basket, assume all relevant skills load together before work begins. Find the cheapest cover, including overlapping alternatives. The first prompt pays fresh input for top-level schemas, notices and the reader. A read adds output for its call and fresh input for the returned body, the call echoed in history and the union of new schemas. Subsequent requests pay cached input for persistent context. Only cold starts are accepted. Keep cache reuse within the episode. Deduplicate only identical server-local tools.

The objective is the variable disclosure cost. It holds task turns and unrelated messages fixed. It omits schema-induced cache invalidation, tool responses, changes in reasoning, late discovery, cache writes and pricing tier crossings. For PTC measure the generated stubs and sandbox documentation instead. Calibrate assumptions against real traces. Reject a ranking that flips under plausible cache or read costs until evaluated live.

The optimizer starts with observed singletons and residual groups by prefix before double underscores. It tries promoting an observed tool and merging pairs of groups that occur together. It accepts the largest immediate saving, repeats to a local minimum, then tries sharing tools across co-occurring workflows, distributing promoted helpers and removing redundant memberships. Required top-level tools stay pinned. It compares the result against flat and by-prefix alternatives. Use --partition-only to reproduce the earlier disjoint seed. The exact cover search has a 50,000-state guard per basket. The grouping search is greedy. Its emitted flow IDs are placeholders for the optimizer to name.

## Experiments for the optimizer

* Compute task frequency. A small authentication helper can be cheaper at the top level than behind several separate reads. Pin essential controls and honor existing policies for sensitive operations.
* Inspect support, both conditional probabilities and lift. A pair that always appears together on one rare request is weak evidence. High support with low lift can just reflect universally used helpers.
* Estimate each change with replay. Putting B beside A saves reads on joint visits but charges for B on A-only visits. Try asymmetric overlap when A often needs B but B also serves another job.
* Propose splits for large, frequently opened groups with low utilization. Treat prerequisite chains across apps as candidates. Test removing a promotion, swapping boundaries or keeping several near-optimal plans when the greedy search stalls.
* Keep a named fallback for unseen capabilities. Check task-family balance and compare to the incumbent on identical data. Never improve simulated cost by shrinking the allowed catalog.

## Fit a mixed workload

Save the extra task rows as a JSON array in synthetic.json. Use the same tool catalog and rates for both fits. Keep the original training file intact for replay.

```sh
uv run --no-project python "$SKILL/scripts/generate.py" train.json > control.json
uv run --no-project python - <<'PYTHON'
import json
from pathlib import Path

data = json.loads(Path("train.json").read_text())
extra = json.loads(Path("synthetic.json").read_text())
Path("extra-only.json").write_text(json.dumps({**data, "tasks": extra}))
data["tasks"].extend(extra)
Path("mixed-train.json").write_text(json.dumps(data))
PYTHON
uv run --no-project python "$SKILL/scripts/generate.py" mixed-train.json > mixed.json
for sample in train extra-only; do
  for plan in control mixed; do
    uv run --no-project python "$SKILL/scripts/simulate.py" "$sample.json" --plan "$plan.json" > "$sample-$plan.json"
  done
done
```

Treat the extra-only replay as a check that the fit learned the intended workflows. Reserve unseen task families for measuring transfer.
