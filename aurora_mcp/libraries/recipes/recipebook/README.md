# How to add a recipe
A recipe tells what a sentence means for the game's tables: "arrows stack to 500" is the column `Stacking` in the row of the arrow in `baseitems.2da`. Each is a few lines of text in this folder. Whoever knows a table can add one, without a line
of code: write the file, then `runtime\python.exe -X utf8 aurora_mcp/libraries/recipes/test_recipecards.py`. It says what is missing, and tries every example. A change counts at once, also while the server runs.

```
# How many lie in one stack
example: arrows stack to 500 | make the stacks of potions twice as large
say: stack*, pile*, in one slot
weak: hold*, together
of: item
table: baseitems
takes: number 1 to 50000
set: Stacking = n
told: {n} in one stack
step: 100%
sure: as in the game's own tables
sources: baseitems.2da

## Know
- What lies in the module keeps its number.

## See
Lay one full stack on the other in the game.
```

Several recipes for one kind of change stand in one file, each from its `# title` on.

## What people say
| Line | What it holds |
|---|---|
| `example` | Sentences that mean this recipe, with a bar between them. The tests try all of them, and the first one is shown to people |
| `say` | Words by which one knows it, with commas between. `stack*`: any ending. `rest* ... enem*`: up to four words between. `(walk\|run) faster`: one of these. `level # spell`: a number. `*` alone: the name of the thing is enough |
| `not` | Words that say it is another recipe |
| `weak` | Words that go along and say nothing more. A word that nobody knows is told to the user, so name them here |
| `unit` | What stands behind the number and tells enough: `gold`, `pounds`, `%`. With `seconds`, rounds and minutes are counted, too |

## Whose rows
| Line | What it holds |
|---|---|
| `of` | The kinds of things that the sentence names, from `names.txt`: `item`, `class`, `race`, `skill`, `feat`, `spell`, `creature` ... Two of them: `class, feat` |
| `else` | Who is meant if nobody is named: `everybody`. Without this line it is asked for |
| `first` | `feat`: only the first step of a feat that has several |
| `table` | `baseitems`, or a table that a row names: `class.SkillsTable` |
| `rows` | Which rows, if they aren't those of the thing: `Label = REST_ENEMY_CHECK_DISTANCE`, `FeatIndex = feat`, `Level = levels`, `X = something`, `X = not 0`, joined by `and` |

`names.txt` says what else people call a thing. The names in the tables are known by themselves, also those of the user's own haks.

## What it takes, and what the cells get
| Line | What it holds |
|---|---|
| `takes` | `number 1 to 100`, `number -10 to 10 signed` (then "+2" is the value itself), `times 0.1 to 10`, `die 2 to 20`, `dice`, `one of, slow \| slowly = SLOW, fast = FAST`, `yes = 1, no = 0`, `everybody`, `level`, `like` (the row of another thing is the measure), `nothing`, or a kind such as `feat`. Behind a comma words for special values: `nothing = 0`, `unlimited = -1`, `unsaid = 1` (nobody said how much) |
| `set` | `COLUMN = n`, `n * 10`, `n / OTHER_COLUMN`, `n if filled` (only where something stands), a constant, `****`, `low`, `last`, `like.COLUMN`, a kind. Several with commas. `A B = n`: the parts of one value, such as dice |
| `also` | Another table or other rows that go along: `exptable where Level = upto: XP = game` |
| `new` | The cells of a new line, if a list doesn't have the thing yet |
| `told` | How the value reads: `0 = weighs nothing \| weighs {n} pounds` |
| `step` | How much "more" is: `25%`, or `1` |
| `bounds` | Why there are bounds, in words |
| `rising` | A column that has to rise from row to row |
| `called` | What a row is called, if it has no name: `Level {row}` |
| `none` | What is said if no row fits: `that class doesn't get the feat, so there is nothing to take away` |
| `show` | The column that is told, if several change |

## What one has to know
`sure` is one of: `as in the game's own tables` (other rows do it the same way), `tried in the game`, `only read` (then the answer says so). `sources` tells where you know it from, in your own words.
`## Know` holds what goes along and what goes wrong, `## See` how one sees it in the game. Both are needed. People read them on the page, so no calls of tools there: what an agent could do next
goes into `## Then`, with its call. `{n}` in it is what the first cell gets.

## If no table can do it
Then an honest answer is worth more than none: only `example`, `say`, perhaps `of`, and the parts `## Answer` (why not) and `## Then` (what does it instead, a line for each way, with the call of the tool).
