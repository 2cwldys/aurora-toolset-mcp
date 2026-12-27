# Step by step in the toolset's windows
Only with the Aurora toolset: the editor for files has no windows (guide module, "Without the Aurora toolset").
For what no quick tool does. Every action answers with a picture of what is new: the window that opened, or the parts that changed. Its x and y are those of the whole
window, which `look` shows; `look` with a region enlarges a part. "Nothing changed" often means that the click did nothing: read_form or look, and don't repeat it blindly.

Names are quicker and safer than positions:
- `choose_menu` for the main menu, such as "file save" or "module properties".
- `read_lists` shows the top of each tree; with under=[...] one branch. `choose_item` clicks a row by its full path, opens it
  with count=2, uses its right-click menu with right_click_command, or drags it with drag_onto. number picks among equal names.
- `read_form` lists tabs, fields, ticks, buttons and what a question says. `choose_tab`, `set_field`, `read_choices` and
  `press_button` use it. Fields are best named by label ("Tag") or by the unique
  name in brackets ("eTag"). Their numbers change whenever a window or tab opens.
- The palette's kinds are the small icons above it: terrain on top; then creatures, doors, encounters, items, merchants,
  placeables, sounds, triggers, waypoints. Standard and Custom are below them.
- `fit_view` shows the whole area from above and calibrates `click_world`. In crowded areas hide sounds first with
  `choose_menu` "filter sounds". Use `move_camera` to look closer or from the side.
- Pictures and videos for the user, only when asked: `save_preview`, `start_recording` and `stop_recording`. Give them the path, and
  say they are deleted after a day.

General keys: Ctrl+S save, F11 full screen, F10 switch between object and terrain selection. Don't use F5 in an area.
Double-click an area in the left list to open it. The palettes on the right show only while an area is open.
