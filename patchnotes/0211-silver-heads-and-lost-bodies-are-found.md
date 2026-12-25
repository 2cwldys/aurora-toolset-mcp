# Update 211: Silver heads and lost bodies are found

2026-12-25 · follows [update 210](0210-peoples-with-a-body-of-their-own-lizardfolk-first.md)

## What changed

- **Bodies that vanish:** a row of phenotype.2da without a name makes the toolset turn everybody with that body into a human when it saves. `check_haks` names it, and a hak of your own gets a name there by itself.
- **A silver head, or the face of somebody else:** for a part of another body the toolset takes a `.dds` from the file of the usual body, such as `pmh0_head200.dds` for `pmh9_head200.mdl`. `check_haks` names such pictures.
- **A preview shows what your hak has already,** also if another module brought it in, such as a tail.

## What it does for you

Somebody turned into a human when you saved, or has a head of silver? The agent finds out why, and keeps it from happening in your own haks.

## Good to know

- A `.dds` whose sides are no powers of two, such as 224 x 208, gets such sides when it goes into a hak of your own. In other haks `check_haks` mentions it.
- Haks that somebody else made are only told about, never changed.
- Both faults are in the guide `pitfalls`.
- **Local agents** have all of it, too: it is the same `check_haks`.

## Commits in it

- Engine: silver heads and lost bodies can't come out of a hak any more: check_haks names both faults, own haks are mended
- Engine: check_haks finds why a head is silver, or has the face of somebody else, on another body
- Engine: a preview also shows what your hak has from another module, such as a tail
