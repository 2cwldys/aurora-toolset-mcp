# The local agent

Talk to a model that runs **on your own computer**, and it builds in the toolset with the same tools Claude uses. There is no
account and no usage limit. It is a smaller model than Claude, so give it smaller tasks and check its work.

> [!NOTE]
> The program is tested with a pretend model. How well each real model builds has not been tried yet.

## Install
1. Run `setup.cmd`, if you haven't.
2. Run `install_agent.cmd`. It installs [Ollama](https://ollama.com), the program that runs the model, looks at your graphics card and
   advises a size. It asks before each download.
3. Run `agent.cmd`.

| Graphics memory | Model | Download | Good for |
|---|---|---|---|
| 8 GB | `qwen3.5:4b` | 3.3 GB | Single, clear tasks |
| 12 to 16 GB | `qwen3.5:9b` | 6.6 GB | The usual choice |
| 24 GB or more | `qwen3.6:27b` | 18 GB | Longer tasks |

With less memory it still runs, but slowly. Change the size with `agent.cmd --setup`. Any other Ollama model works if it can use
tools: `install_agent.cmd NAME`. It should also be able to see pictures.

## Talk to it
Type what you want, as you would to Claude. It shows each step while it works.

```text
❯ Add a goblin camp north of the pond
● I'll open the module and look at the meadow first.
  › Opens the module test
  › Brings goblinmeadow into view
❯ make it three tents, not two
  Noted, for the next step.
```

**You can type at any time.** It reads that before its next step.

| | |
|---|---|
| `Esc` | Stops the current job |
| `Ctrl+Alt+End` | The same, from any program and in the middle of a step |
| `/new` | Starts a new talk |
| `/resume` | Goes on with the last one, also days later |
| `/forget` | Deletes all saved talks |
| `/model`, `/help`, `/quit` | |

After a stop, just type how to go on.

## What it remembers
- **Its talks** are saved in `aurora_mcp\agent_data\talks`, without pictures.
- **A long talk doesn't end.** When it gets too long for the model, the older half becomes a short summary.
- **Notes about the toolset** are shared with Claude.

It cleans up after itself: the last 10 talks are kept, for at most 30 days.

## Limits
- It asks you before it closes the toolset or installs custom content. It can never use your real mouse.
- The server and the model run on this computer, and nothing is sent elsewhere. Only the install needs the internet.
- Running a model and the game together may be too much for one graphics card.

Settings, as environment variables: `AURORA_MODEL` (another model) and `AURORA_OLLAMA` (where Ollama answers, normally
`http://127.0.0.1:11434`).
