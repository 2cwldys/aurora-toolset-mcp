# How much room an item takes in the inventory
example: tower shields take 2x3 squares | potions are 1x1 in the inventory
say: inventory, squares, slots, room, space, take* up, icon size
weak: tak*, needs?, big, large, small, size, field*
of: item
table: baseitems
takes: size
set: InvSlotWidth = wide, InvSlotHeight = high
told: {wide} wide and {high} high in the inventory
sure: only read
sources: baseitems.2da

## Know
- The icon stays as large as it is drawn (32 dots for a square), so one of another size covers more than its squares, or less. Give it icons of the new size, or keep the shape.
- What lies in a full bag may not fit any more.

## See
Look at one in the inventory.

# How large a weapon is in the hand
example: bastard swords count as small weapons | great swords are medium weapons
say: small weapon*, tiny weapon*, medium weapon*, large weapon*, in one hand, with one hand, one-handed, one handed, two-handed, two handed, in both hands, off-hand, off hand
weak: count*, weapon*, hand*, held, hold*, size*
of: item
table: baseitems
takes: one of, tiny = 1, small = 2, medium | one hand | one-handed | one handed = 3, large | both hands | two-handed | two handed = 4
set: WeaponSize = n
told: 1 = a tiny weapon | 2 = a small weapon | 3 = a medium weapon | 4 = a large weapon | size {n}
sure: only read
sources: baseitems.2da

## Know
- People of medium size hold tiny, small and medium weapons in one hand and need both for large ones; small folk need both hands for medium ones and can't use large ones.
- How it is held while fighting (as a pole, as a double weapon) stands in another column, WeaponWield, and stays.

## See
Put it on together with a shield.
