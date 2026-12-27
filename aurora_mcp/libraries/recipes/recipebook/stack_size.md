# How many lie in one stack
example: arrows stack to 500 | make the stacks of potions twice as large | a quiver of bolts holds 250
say: stack*, pile*, bundle*, quiver*, on one square, in one slot, per slot
weak: hold*, fit*, together
of: item
table: baseitems
takes: number 1 to 50000
bounds: the game's own gold lies in stacks of 50000
set: Stacking = n
told: {n} in one stack
step: 100%
sure: as in the game's own tables
sources: baseitems.2da

## Know
- What lies in the module keeps its number, and a shop sells as many as the blueprint says.
- Arrows, bolts and bullets that somebody has already are put together to the new size when the player lays one stack on the other.

## Then
- Full quivers for a shop: edit_blueprint(name="Full Quiver", copy_of="nw_wamar001", values={"Stack Size": {n}}).

## See
Give yourself two full stacks in the game and lay one on the other.
