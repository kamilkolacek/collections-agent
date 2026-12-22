# Instructions: Collections Agent

The full walkthrough is the [5-minute quickstart in the README](README.md#5-minute-quickstart).
This page is the short version.

## Prerequisites

- Python 3.10+ (`python3 --version`)
- [Claude Code](https://docs.claude.com/en/docs/claude-code/overview)
- Git

No packages to install. All data in this repo is synthetic.

## Run it

```bash
git clone https://github.com/kamilkolacek/collections-agent.git
cd collections-agent
python3 -m collections_agent analyze     # the math
claude                                   # then type: /collections-run
python3 -m collections_agent status      # see what is waiting for you
```

Approving is a human step. See [README: Approve and send](README.md#approve-and-send).

## Troubleshooting

| Problem | Fix |
|---|---|
| `python3: command not found` | Install Python 3.10+ from python.org |
| `DATA ERROR: ...` | The input data failed a check. The message names the file and row. Fix the data, don't bypass the check |
| `'<name>' is not an authorized approver` | Use a name from `APPROVERS` in `collections_agent/config.py`, or add yourself there (a logged policy change) |
| Claude says a command was "Blocked by guard.py" | Working as designed: that step is for a person. See [HUMAN_IN_THE_LOOP.md](HUMAN_IN_THE_LOOP.md) |
| Tests | `python3 -m unittest discover tests -v` |

## More

- [README.md](README.md): architecture, diagrams, controls, metric definitions
- [CLAUDE.md](CLAUDE.md): the rules Claude Code follows in this repo
- [HUMAN_IN_THE_LOOP.md](HUMAN_IN_THE_LOOP.md) and [SECURITY.md](SECURITY.md): read before using real data

## License

MIT. See [LICENSE](LICENSE).
