<!-- wiki: 🧔 | Hair, beards and faces | New heads from words: braids, a mohawk, a braided beard, scars, war paint, a crown | Who lives there -->
# Hair, beards and faces
`make_person("a dwarf with a braided red beard and a mohawk")`. No tool of its own is needed: the words stand in the sentence about somebody. `preview` shows them first.

If the game has a head that fits the words, somebody gets that one. What it lacks grows on a head of the game, for every race and both sexes, and moves along when they walk if it is long.
| | Forms |
|---|---|
| Hair | long, long and wavy, with bangs, bob cut, parted, combed back, tousled, cropped, ponytail, braid, two braids, bun, topknot, mohawk, dreadlocks |
| Beard | full, long, braided, forked in two braids, goatee, moustache, handlebar moustache |
| Scar | over the eye, on the cheek, across the nose, over the lips, on the chin, on the forehead, marks of claws; "left" or "right" |
| Ears | pointed, long, of a cat or wolf on top of the head |
| Teeth, nose, eyes | tusks, fangs; a broken, hooked or big nose; an eye patch, "over the right eye" |
| War paint | a band over the eyes, stripes on the cheeks, running down from the eyes, on the chin, a skull: "blue war paint in stripes" |
| A face of its own | gaunt, narrow, broad, round, long, heart-shaped, sharp-edged, delicate, weathered, wrinkled, friendly, grim, sad; a strong or narrow jaw, a pointed, strong or weak chin, high cheekbones, hollow cheeks, a high, low or sloping forehead, a heavy brow, thick or thin eyebrows; deep-set, big, small, narrow or slanted eyes; full or thin lips, a wide or small mouth; a big, hooked, small, broad or narrow nose; big ears, freckles, stubble |
| Crown | crown, spiked crown, circlet, tiara, diadem, in any metal: "a crowned king", "a queen with a silver tiara", "a crown of iron" |
| Wreath | of daisies, roses, violets, sunflowers, flowers of all colors, laurel: "a bride with a wreath of daisies", "a poet with a golden laurel wreath", "a wreath of white roses", "flowers in her hair", "a garland of violets" |

- **A face of its own:** `make_person("a guard with a gaunt face, a hooked nose and thin lips")`. As soon as the words describe a face, somebody gets one that nobody else has, for every race and both sexes; "with a face of his own" is
  enough. Two people with the same words are two people. `make_person("give Marta fuller lips")` changes only her lips, "another face" makes somebody else of her. Hair, beards, scars, tusks, horns and crowns grow on it as on any other head.
  If nothing is said about hair it gets some, and a dwarf a beard; "bald" and "clean-shaven" say otherwise. A mood alone, such as "a grim guard", keeps a head of the game.
- **How much:** `make_person("Marta with jaw +70% and nose -30%")`, from -120 to 120, with each word of the faces above. "face number 12" is always the same person. The sliders of our own toolset (*Shape the face*) say just that.
- **A painted skin:** with image help on (guide pictures) the painter of this computer paints the skin of each new face: pores, wrinkles, real eyes. It takes about 20 seconds, the answer says "painted" or why not, and the
  skin lies in the hak, so that it stays with other hair and on other computers. In fast mode the face has our own simple paint unless the words say "a realistic face". Without image help all else works the same.
- **Color:** hair and beard share the one hair color that a person has, war paint has the color of the tattoos. The toolset's own fields for skin, hair and tattoos change them later.
- **Light and dark:** new hair and new beards take over the strands of the hair on the same head, so that both look like one person's. On a bald head they get those of the game's own hair, and a full beard thins out into stubble before the ear. Whoever wants one bright even
  color says so: "a flat white beard", "a bright white beard", "a ponytail without shading".
- **Crowns and wreaths** leave the face free, which a helmet doesn't. Gold and stones are no colors of a person, so the picture of such a head holds its colors: change skin and hair with `make_person`, not with the toolset's
  fields. "without his crown" takes it off again. It is an emblem only if the words say where: "with a crown on the chest", "a tabard with a golden crown".
- **Size:** "a very long braid", "a short ponytail".
- **For somebody who is there:** `make_person("give the guard a long black ponytail and a scar over the left eye")`. They keep their face, and what grew on it before, if their old hair comes off. Else they get the nearest
  head on which it can grow, and the answer says so. "bald" or "clean-shaven" takes new hair or a new beard off again.
- A new head has a number from 200 on in the user's hak, and everybody with the same face and hair takes the same one. There is room for 55 for each race and sex. Horns (guide tails) sit on the same heads.
- A helmet or a hood hides the whole head in the game, new hair too.
- **What words can't do:** the face of a certain real person, and nobody is copied here. Heads of lizards come with a body of their own, see the guide races.
