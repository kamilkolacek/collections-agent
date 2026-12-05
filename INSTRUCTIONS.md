# Instructions: Collections Agent

## Prerequisites

- Python 3.10+
- [Claude Code](https://docs.claude.com/en/docs/claude-code/overview)
- Git

All data in this repo is synthetic. No real company or personal data is needed.

## Setup and run

```bash
git clone https://github.com/kamilkolacek/collections-agent.git
cd collections-agent
python -m collections_agent analyze   # deterministic analysis, standard library only
```

Then open the folder in Claude Code for the judgment step (account rationale, watchlist narratives, email drafts). See `examples/sample-run/` for a complete sample and `EVALS.md` for how the agent is tested.


## Troubleshooting

- Read `README.md` for the architecture and sample outputs, and `CLAUDE.md` for the rules Claude Code follows in this repo.
- Read `HUMAN_IN_THE_LOOP.md` before connecting this agent to real data or external systems.

## License

MIT. See `LICENSE`.
