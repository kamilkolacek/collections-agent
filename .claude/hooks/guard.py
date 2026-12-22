#!/usr/bin/env python3
"""Claude Code PreToolUse guard for the collections agent.

Runs before every Bash / Write / Edit tool call Claude makes in this repo and
blocks anything that would let the agent act as the human in the loop:

  * approving or rejecting a draft, by any route (CLI, python -c, a pseudo-terminal)
  * writing approval fields (status APPROVED / approved_by ...) into a draft
  * writing to data/, approved/ or any audit_log.jsonl
  * sending email or posting to the network from the shell

Permission rules in settings.json match command prefixes; this hook inspects the
whole command, so rewording the command does not get around it.

Protocol: Claude Code passes the tool call as JSON on stdin. Exit code 2 blocks
the call and shows stderr to Claude. Exit 0 allows it.
"""
from __future__ import annotations

import json
import re
import sys

BLOCK_BASH = [
    (r"collections_agent\s+(approve|reject)\b", "approving or rejecting drafts is for a named human approver"),
    (r"\b(review_queue|rq)\s*\.\s*(approve|reject|_set_status)\b", "approving or rejecting drafts is for a named human approver"),
    (r"(^|[\s;&|(])(script|unbuffer|expect|socat)\s", "pseudo-terminal tools could bypass the human-only terminal check"),
    (r"\bpty\b|\bopenpty\b|\bforkpty\b", "pseudo-terminal tools could bypass the human-only terminal check"),
    (r"\b(sendmail|mailx?|mutt|msmtp|swaks)\b|\bsmtplib\b", "the agent never sends email"),
    (r"\bcurl\b[^|;&]*\s(-d|--data|-F|--form|-T|--upload-file|-X\s*POST)\b", "the agent never posts data to the network"),
]
PROTECTED_PATHS = r"(^|[\s'\"=/])(data/|approved/|audit_log\.jsonl)"
WRITE_VERBS = r"(>|\btee\b|\bcp\b|\bmv\b|\brm\b|\bsed\s+-i|\btruncate\b|\bchmod\b|\bln\b|\btouch\b|\bpython3?\b|\bperl\b|\bdd\b)"
APPROVAL_FIELDS = r"^\s*(status:\s*(APPROVED|REJECTED|PENDING_SECOND_APPROVAL)|approved_by:|approved_at:|first_approved_by:|rejected_by:|content_sha256:)"


def block(reason: str) -> None:
    print(f"Blocked by .claude/hooks/guard.py: {reason}. "
          "See HUMAN_IN_THE_LOOP.md. Ask the user to do this step themselves.", file=sys.stderr)
    sys.exit(2)


def check(call: dict) -> None:
    tool = call.get("tool_name", "")
    inp = call.get("tool_input", {}) or {}

    if tool == "Bash":
        cmd = inp.get("command", "")
        for pattern, reason in BLOCK_BASH:
            if re.search(pattern, cmd, re.I):
                block(reason)
        if re.search(PROTECTED_PATHS, cmd) and re.search(WRITE_VERBS, cmd):
            block("data/, approved/ and audit logs are read-only for the agent")
        if re.search(APPROVAL_FIELDS, cmd, re.M):
            block("approval fields are written only by the approve command")
        return

    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        path = inp.get("file_path", "") or inp.get("notebook_path", "")
        if re.search(r"(^|/)(data|approved)/|audit_log\.jsonl$", path):
            block("data/, approved/ and audit logs are read-only for the agent")
        text = "\n".join(str(inp.get(k, "")) for k in ("content", "new_string", "new_source"))
        for edit in inp.get("edits", []) or []:
            text += "\n" + str(edit.get("new_string", ""))
        if re.search(APPROVAL_FIELDS, text, re.M):
            block("drafts must stay PENDING_APPROVAL; approval fields are written only by the approve command")


def main() -> None:
    try:
        call = json.load(sys.stdin)
    except ValueError:
        block("could not read the tool call, so it was not allowed")
    check(call)
    sys.exit(0)


if __name__ == "__main__":
    main()
