<!-- study: system | 🖱️ | How the toolset is driven | Window messages, a cursor of its own, an orange frame, and what it never does | windows, click, click_world, drag, scroll, press_button, press_key, type_text, look, wait, list_controls, read_form, set_field, choose_tab, choose_menu, choose_popup, read_lists, choose_item, read_table, choose_cell, read_choices, choose_file, move_camera, fit_view, calibrate_view, read_script, set_properties, set_parameters, do_steps, save_skill, run_skill, start_recording, stop_recording | flow_drive.svg -->
# How the toolset is driven

The Aurora toolset has no way in for other programs. So the server does what you would do, press buttons and pick from lists, but **without your mouse and keyboard**. You go on with your own work, and the toolset can lie behind your other windows.

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_drive_tall.svg">
  <img src="../../docs/images/flow_drive.svg" alt="A step of the agent goes through driver.py, which guards and notes it, then background.py sends window messages to the toolset, which gives back pictures of its own windows. Ctrl+Alt+End stops it" width="100%">
</picture>

## Why it is like that

A program that moves the real pointer takes the computer away from you, and one slip of your hand puts its click somewhere else. A message sent to one window goes to that window only.

The toolset is an old program that now and then moves the pointer to the middle of the screen or pulls itself to the front. In the running toolset those few calls of Windows are made to answer "done" without doing anything. This changes only its memory, never a file, and is gone when it closes.

## How it works

| What you see | What it is |
|---|---|
| An **orange frame** around the toolset's windows | The agent has it. It goes away with Ctrl+Alt+End and when the agent's session ends. Clicks go through it |
| A **second cursor** over the toolset | The agent's own. It is a picture: it can't be clicked and never takes the keys |
| Your pointer and clipboard, left alone | Clicks and letters are window messages. A script is pasted from a clipboard that only the toolset sees |
| **Ctrl+Alt+End** | Stops it, from any program, also in the middle of a step. A sound tells you that it was heard, and it stays stopped until you say how it goes on |

Before each step `driver.py` looks: is the toolset done with the last one, is it asking a question, is an Open or Save window in front? A question is read and passed to you, not clicked away. Each step is written to a log, so it can be repeated as a skill.

It reads the toolset in two ways: pictures of its own windows, and its list of controls, for labels and icons that Windows knows nothing about. From that list it only reads.

<details><summary><b>The tools that press and read, for when no whole tool fits</b></summary>

| To | Tools |
|---|---|
| See | `look`, `windows`, `list_controls`, `read_form`, `read_lists`, `read_table`, `read_choices`, `read_script` |
| Press | `click`, `drag`, `scroll`, `press_button`, `press_key`, `type_text`, `wait` |
| Choose | `choose_menu`, `choose_popup`, `choose_tab`, `choose_item`, `choose_cell`, `choose_file`, `set_field` |
| Work in the area | `fit_view`, `move_camera`, `calibrate_view`, `click_world` |
| Whole settings at once | `set_properties`, `set_parameters` |
| Several, or again | `do_steps`, `save_skill`, `run_skill` |
| Film it | `start_recording`, `stop_recording` |

</details>

**What it never does:** give its clicks to another program, take pictures of other windows, save your module under another name when the toolset asks for one, or open your original module. The last rules are in [Safety](../../docs/SAFETY.md).

There is one other way: `use_real_mouse` takes over your mouse and keyboard. It is only for when you agreed to it, and then pushing the mouse into a corner of the screen stops it too.

## Add to it

A step that takes many clicks and is wanted often becomes a whole tool in `jobs.py`: then no model has to think about what lies between. Its steps still go through `driver.py`, so the stop key, the log and the toolset's questions work as ever. For a job of your own, `save_skill` is enough.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| "The user stopped you" | Ctrl+Alt+End, or the corner with the real mouse | Answer the card on the preview page, or in the chat: go on, take the last step back, or something else. See [Stay in control](control.md) |
| "Nothing was done" and a question of the toolset | It waits for an answer | Answer what the agent asks you |
| The toolset asks for a file name when saving | It has lost track of its file | The agent cancels, closes the toolset and opens the module again |
| Your pointer jumps | A call that moves it got through | It is put back. Tell us what you did just before |

## For agents

- Take a whole tool if there is one: `new_area`, `place`, `make_person`, `set_properties`. The small ones are for what is left.
- `x` and `y` are pixels of the latest full picture, so `look` before you click.
- If a tool says that the user stopped you, stop. `resume` works only after the user has said how it goes on.

```python
read_form()
choose_tab(name="Advanced")
look()
```
