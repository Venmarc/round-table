# Install The OpenCode Skill

Install Round Table first from the repository root:

```bash
python3 -m venv .venv
.venv/bin/pip install -e "."
```

Copy this `round-table-review` directory into a skills directory that the host
loads. Native installation support for the direct and delegated skills remains
a future roadmap item.

Restart OpenCode after installation. Ask the agent to run a Round Table review
and provide an explicit configuration path. The setup check must stop before a
live provider call. Provider credentials stay in the environment variable named
by that configuration.

The delegated flow collects the review instruction and approved source material,
retains a request artifact, runs `round-table review`, and returns the
synthesized Markdown report with its JSON result when available.

The skill writes requests under `.round-table/requests/`. The selected Round
Table configuration controls the result directory.
