# On which page of a shop it lies
example: torches are on the weapons page of a shop | show gems on the magic page of the store
say: page of, page in, tab of, tab in, shop page, store page, shop tab
weak: shop*, store*, page*, tab*, lie*, show*
of: item
table: baseitems
takes: one of, armor | clothes = 0, weapon | weapons = 1, potion | potions | scroll | scrolls = 2, magic = 3, miscellaneous | misc | other = 4
set: StorePanel = n
told: 0 = on the page Armor | 1 = on the page Weapons | 2 = on the page Potions and Scrolls | 3 = on the page Magic Items | 4 = on the page Miscellaneous | page {n}
sure: as in the game's own tables
sources: baseitems.2da

## Know
- A shop that is there already keeps its goods on the page where the toolset put them: take them out and put them in again.

## See
Open a shop that sells one.
