"""The hands of an agent: an MCP server on stdin and stdout, whose commands run in practice machines only.

The agent's own program starts it (`agent.py serve <job> <mode> [lab]`). The mode is what the agent is:
student (one lab, and no look at how it is checked), reader (every lab) or author (and the gates).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from bench import MACHINES, Bench, Job, Problem, all_labs, run_gates

LIMIT = 20_000  # characters of a result; the agent pays for each one


def tool(name, description, required=(), **properties) -> dict:
    schema = {"type": "object", "properties": properties, "required": list(required), "additionalProperties": False}
    return {"name": name, "description": description, "inputSchema": schema}


class Hands:
    def __init__(self, folder, mode, lab=""):
        self.folder, self.mode, self.only = folder, mode, lab
        self.lab = lab  # the lab that `check` means
        self.bench = Bench(Job.load(folder))

    def tools(self) -> list[dict]:
        text = {"type": "string"}
        command = {"type": "string", "description": "a Bash script; each call is a new login shell in the home directory"}
        check = tool("check", "Checks the work done in the machine, as ./lab check does: what is right, and what is missing.")
        if self.mode == "student":
            return [
                tool("start", "Gives you a fresh machine with the lab set up, and shows the task. Undoes all your work."),
                tool("run", "Runs commands in the practice machine, as student. sudo needs no password.", ["command"], command=command),
                check,
            ]
        tools = [
            tool("start", "Fresh practice machines with this lab set up. Undoes everything done in them.", ["lab"], lab=text),
            tool(
                "run", "Runs commands in a practice machine (default: the first machine of the lab you started, as student).",
                ["command"], command=command,
                user={"type": "string", "enum": ["student", "root"]}, machine={"type": "string", "enum": list(MACHINES)},
            ),
            check,
        ]
        if self.mode == "author":
            tools.append(tool("test", "Runs the gates on your files as they are now: scope, static checks, self-test, findings."))
        return tools

    def start(self, lab="") -> str:
        lab = self.only or lab
        known = all_labs(self.bench.job.course)
        if lab not in known:
            return f"There is no lab '{lab}'. There are: {', '.join(known)}"
        status, output = self.bench.start(lab)
        self.lab = lab
        return output if status == 0 else f"The setup failed:\n{output}"

    def run(self, command, user="student", machine="") -> str:
        machine = machine or (self.bench.machine_of(self.lab) if self.lab else "debian")
        status, output = self.bench.run(f"set +e\n{command}\n", user, machine)
        return f"{output}\n[exit status {status}]"

    def check(self) -> str:
        return self.bench.check(self.lab)[1] if self.lab else "Start a lab first."

    def test(self) -> str:
        results = run_gates(Job.load(self.folder), self.bench)
        lines = [f"{'ok' if result['ok'] else 'FAILED'}  {result['name']}\n{result['detail']}" for result in results]
        return "\n\n".join(lines)

    def call(self, name, arguments) -> dict:
        if name not in {tool["name"] for tool in self.tools()}:
            return {"content": [{"type": "text", "text": f"There is no tool '{name}'"}], "isError": True}
        begin, failed = time.monotonic(), False
        try:
            text = getattr(self, name)(**arguments)
        except (Problem, TypeError) as error:
            text, failed = str(error), True
        if len(text) > LIMIT:
            text = f"{text[: LIMIT // 2]}\n[... {len(text) - LIMIT} characters left out ...]\n{text[-LIMIT // 2 :]}"
        with open(Path(self.folder, "tools.log"), "a") as log:
            log.write(f"--- {self.mode}: {name} {json.dumps(arguments, ensure_ascii=False)} ({time.monotonic() - begin:.0f}s)\n{text}\n")
        return {"content": [{"type": "text", "text": text}], "isError": failed}

    def reply(self, message) -> dict | None:
        """The answer to one JSON-RPC message, or None for a notification."""
        if "id" not in message:
            return None
        parameters = message.get("params") or {}
        match message.get("method"):
            case "initialize":
                result = {
                    "protocolVersion": parameters.get("protocolVersion", "2025-06-18"),
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "lpic1", "version": "1"},
                }
            case "ping":
                result = {}
            case "tools/list":
                result = {"tools": self.tools()}
            case "tools/call":
                result = self.call(parameters.get("name"), parameters.get("arguments") or {})
            case method:
                return {"jsonrpc": "2.0", "id": message["id"], "error": {"code": -32601, "message": f"no method {method}"}}
        return {"jsonrpc": "2.0", "id": message["id"], "result": result}


def serve(folder, mode, lab="") -> None:
    hands = Hands(folder, mode, lab)
    for line in sys.stdin:
        if line.strip():
            answer = hands.reply(json.loads(line))
            if answer is not None:
                print(json.dumps(answer), flush=True)
