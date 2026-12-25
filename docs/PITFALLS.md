# Pitfalls
What was mended stands here, so that it happens only once: what one sees, in which file, why, and what keeps it away.

- **Two guards walk to one post, and a door stands without one** (`living.py`): the game finds the posts and rounds of somebody by the tag. The last of several had kept the one that the palette gives, and the next one from the palette has it, too. Each of several gets a tag of their own; `test_whoever_comes_later_gets_nobody_elses_post`.
- **"Its text was changed by hand", though only the reason was mended** (`kept.py`): the line "accepted" also holds a checksum of the result. It looks like the number of a commit and isn't one. Never write into a kept result: `kept.py accept NAME "why"` does it.
- **A test is red only while the computer is busy** (`test_window.py`): it gave the preview 0.7 seconds to appear. Wait for the thing itself, with a limit that is far too long, never for a time.
