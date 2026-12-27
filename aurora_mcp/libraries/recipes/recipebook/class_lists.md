# Class skills
example: rogues have concentration as a class skill | make discipline a class skill for rangers | all classes get tumble as a class skill | hide is no class skill for bards | wizards can learn tumble
say: class skill*, cross-class, cross class, learn*, can take, train*
weak: skill*, class*, learn*, take*
not: spell*, feat*, untrained, level*, everybody can*, everyone can*, all classes can*, any class can*, for all classes, for everybody
of: class, skill
table: class.SkillsTable
rows: SkillIndex = skill
takes: yes = 1, no = 0
set: ClassSkill = n
new: SkillLabel = skill.Label, SkillIndex = skill, ClassSkill = 1
none: that class doesn't have the skill at all, so there is nothing to take away
told: 1 = a class skill, one point for each rank | 0 = no class skill, two points for each rank | **** = not to be had
sure: as in the game's own tables
sources: cls_skill_fight.2da

## Know
- It counts from the next level-up on. Ranks that somebody has stay.
- No row is ever taken out of these lists: "no class skill" means that it costs twice as much.

## See
Level up: on the page of the skills it is in the upper part of the list.

# A feat that a class gets by itself
example: rogues get uncanny dodge at level 1 | wizards get toughness for free at level 3 | fighters get weapon specialization in longswords at level 2 | bards start with the feat dodge
say: get*, gain*, receive*, start* with, begin* with, for free, automatically, given, have, has
weak: feat*, free, automatically, start*, level*, begin*
not: need*, requir*, choos*, can take, bonus feat*, times a day, skill point*, no, not, never, without, lose*
of: class, feat
first: feat
table: class.FeatsTable
rows: FeatIndex = feat
takes: level, unsaid = 1
set: List = 3, GrantedOnLevel = low
show: GrantedOnLevel
new: FeatLabel = feat.LABEL, FeatIndex = feat, OnMenu = has feat.SPELLID
told: **** = doesn't get it | -1 = to be chosen | 99 = never | given at level {n} of the class
sure: as in the game's own tables
sources: cls_feat_fight.2da

## Know
- Whoever has passed that level already doesn't get it afterwards: it comes at the level-up.
- What the feat needs, such as an ability of 13, isn't asked for when a class gives it.

## See
Make a new character, or level one up: the feat is in the list of the new ones.

# A feat that a class can take as a bonus
example: fighters can choose toughness as a bonus feat | wizards can take extend spell as bonus feat | rogues can take weapon specialization
say: bonus feat*, can choose, can take, may take, may choose, able to take, able to choose, can pick, can learn
weak: feat*, bonus, choos*, take*, pick*, learn*
not: nobody, everybody, all classes, anybody, level*, no longer
of: class, feat
table: class.FeatsTable
rows: FeatIndex = feat
takes: yes = 1, no = 0
set: List = n
new: FeatLabel = feat.LABEL, FeatIndex = feat, GrantedOnLevel = -1, OnMenu = has feat.SPELLID
none: that class doesn't have the feat in its list, so there is nothing to take away
told: 0 = to be chosen like any other feat | 1 = to be chosen, also as a bonus feat of the class | 2 = to be chosen as a bonus feat of the class only | 3 = given by the class | **** = not to be had
sure: as in the game's own tables
sources: cls_feat_fight.2da

## Know
- What the feat itself needs is still asked for, such as another feat or an ability. "Weapon specialization needs no level" is another change.
- Only classes that get bonus feats have a use for the word "bonus".

## See
Level up: the feat is in the list, or isn't grey any more.

# A feat that a class loses
example: monks do not get evasion | barbarians get no uncanny dodge | rogues lose sneak attack | fighters no longer get heavy armor proficiency
say: (do|does) not get, get* no, no longer get*, lose*, without, not have, have no, not start with, take* away, remove*
weak: feat*, get*, level*, longer
not: spell*, item*
of: class, feat
table: class.FeatsTable
rows: FeatIndex = feat
takes: nothing
set: GrantedOnLevel = 99
none: that class doesn't get the feat, so there is nothing to take away
told: 99 = never | -1 = to be chosen | given at level {n} of the class
sure: as in the game's own tables
sources: cls_feat_fight.2da

## Know
- Characters that have it keep it. No row is taken out: the level 99 is how the game itself keeps feats away.
- It can still be chosen if other lists allow it.

## See
Make a new character of the class: the feat isn't there.

# The attack bonus that a prestige class needs
example: weapon masters need an attack bonus of 8 | arcane archers need no attack bonus
say: need* ... attack bonus, need* ... bab, requir* ... attack bonus, base attack*, attack bonus of
weak: attack*, bonus, need*, base, requir*
not: feat, weapon specialization
of: class
table: class.PreReqTable
rows: ReqType = BAB
takes: number 0 to 40
set: ReqParam1 = n
none: it doesn't ask for an attack bonus
called: {class}
told: 0 = needs no attack bonus | needs an attack bonus of {n}
sure: as in the game's own tables
sources: cls_pres_wm.2da

## Know
- Who has levels in it already is not asked again.

## See
Level up somebody with that attack bonus: the class isn't grey.

# The skill that a prestige class needs
example: shadowdancers need only 5 ranks of hide | assassins need 4 ranks in move silently | blackguards need no hide
say: rank*, need*, requir*, without
weak: rank*, need*, points, skill*, requir*
not: level*, attack bonus, use*, armor check
of: class, skill
table: class.PreReqTable
rows: ReqType = SKILL and ReqParam1 = skill
takes: number 0 to 43
set: ReqParam2 = n
none: it doesn't ask for that skill
told: 0 = not needed | needs {n} ranks
sure: as in the game's own tables
sources: cls_pres_shadow.2da

## Know
- Ranks count, without ability and items.

## See
Level up somebody with so many ranks: the class isn't grey.

# The feat that a prestige class needs
example: shadowdancers do not need dodge | arcane archers need no point blank shot | weapon masters need no whirlwind attack
say: not need*, need* no, without, no longer need*, not require*, require* no
weak: feat*, need*, requir*, longer
not: level*, attack bonus, rank*, use*
of: class, feat
table: class.PreReqTable
rows: ReqParam1 = feat and ReqType = not SKILL and ReqType = not RACE and ReqType = not BAB and ReqType = not VAR and ReqType = not CLASSOR and ReqType = not ARCSPELL
takes: nothing
set: ReqType = BAB, ReqParam1 = 0, ReqParam2 = ****
show: ReqType
none: it doesn't ask for that feat
told: BAB = not needed | needed
sure: only read
sources: cls_pres_shadow.2da

## Know
- The row stays, with a requirement that everybody meets: an attack bonus of 0.

## See
Level up somebody without the feat: the class isn't grey.

# A prestige class without requirements
example: shadowdancers have no requirements | no prerequisites for the arcane archer | everybody can become an assassin
say: requirement*, prerequisite*, everybody can become, anybody can become, everyone can take
weak: need*, any, class*, become*
of: class
table: class.PreReqTable
rows: ReqType = not VAR and ReqType = something
takes: nothing
set: ReqType = BAB, ReqParam1 = 0, ReqParam2 = ****
show: ReqType
called: {class}: {LABEL}
told: BAB = met by everybody | asked for
sure: only read
sources: cls_pres_shadow.2da

## Know
- The rows stay, with a requirement that everybody meets. The switch for scripts (ReqType VAR), with which a module can close the class, stays, too.
- The alignment is asked for by another table: "assassins can be of any alignment".

## See
Level up a character of the first level: the class isn't grey.
