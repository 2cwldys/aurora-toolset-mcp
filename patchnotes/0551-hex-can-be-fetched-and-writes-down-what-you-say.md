# Update 551: Hex can be fetched, and writes down what you say

2026-12-28 · follows [update 550](0550-you-choose-the-spells-of-a-mage-yourself.md)

## What changed

- **A new thing to fetch besides:** [Hex](https://github.com/anomalyco/hex) by anomalyco (MIT) writes down what you say, on your own computer. Double-click `tools\install_hex.cmd`, or `setup_hex.cmd` in the folder `local_agent`.
- **You read first what comes:** 35 MB from github.com, and at its first start its speech model, 731 MB for English. One yes, and its own setup opens.
- **It writes down a recording for you:** `install_hex.cmd --try D:\hello.wav`.

## What it does for you

Hex has a key of its own that works in every program. Hold it, speak, let go, and your words stand where the cursor is: also in the terminal in which you talk to Claude. The microphone beside our own boxes comes with the next update.

## Good to know

- It is the only one of these things that goes into Windows, because its key works everywhere. *Settings > Apps > Installed apps* takes it away again.
- Its setup is checked against the sum in `tools/extra_hex.json` before it opens, and is deleted afterwards. `--newer` looks for a newer one.
- On Linux you install Hex as its own page says, and it is found by itself.
- **Local agents** can't fetch it, and neither can Claude: only you do. `prefer("voice input", "on")` tells them what to say to you.
- **Pitfalls** two new ones: a program that was installed a moment ago isn't there for whoever runs already, and two questions about something that changes between them.
- **Wiki** none: the page about speaking comes with the microphone

## Commits in it

- Hex, which writes down what you say, can be fetched with one yes
