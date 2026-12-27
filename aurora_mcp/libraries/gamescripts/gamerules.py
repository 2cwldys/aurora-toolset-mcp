"""What a script does in one plain line, read from its code by rules: which functions it calls, for whom, behind which question. nssreader.py takes the code apart. Also: where the script hangs, and what it needs
there. For the scripts nobody wrote a note about by hand (gamebook/)."""
import re
from typing import NamedTuple

import nssreader
from nssreader import SELF, calls_in, names_in, parts_in

# Who or what an expression stands for
WHO = {"GetLastUsedBy": "whoever uses it", "GetPCSpeaker": "the player", "GetEnteringObject": "whoever comes in", "GetExitingObject": "whoever leaves", "GetLastOpenedBy": "whoever opens it", "GetLastClosedBy": "whoever closes it",
       "GetClickingObject": "whoever clicks on it", "GetPlaceableLastClickedBy": "whoever clicks on it", "GetLastKiller": "the killer", "GetLastAttacker": "the attacker", "GetLastDamager": "whoever hurt it", "GetLastPerceived": "whoever it sees",
       "GetLastSpeaker": "whoever spoke", "GetSpellTargetObject": "the target of the spell", "GetItemActivator": "whoever uses the item", "GetItemActivatedTarget": "the target of the item", "GetItemActivated": "the item", "GetLastSpellCaster": "the caster",
       "GetLastPCRested": "the player who rests", "GetLastPlayerDied": "the player who died", "GetLastPlayerDying": "the dying player", "GetLastRespawnButtonPresser": "the dead player", "GetPCLevellingUp": "the player with a new level",
       "GetModuleItemAcquiredBy": "whoever got the item", "GetModuleItemAcquired": "the item", "GetModuleItemLost": "the item", "GetModuleItemLostBy": "whoever lost the item", "GetPCItemLastEquippedBy": "whoever puts on the item",
       "GetPCItemLastEquipped": "the item", "GetPCItemLastUnequippedBy": "whoever takes off the item", "GetPCItemLastUnequipped": "the item", "GetLastDisturbed": "whoever takes something", "GetInventoryDisturbItem": "the item",
       "GetFirstPC": "every player", "GetNextPC": "every player", "GetFirstFactionMember": "everyone in the party", "GetNextFactionMember": "everyone in the party", "GetFirstInPersistentObject": "everyone in it", "GetFirstObjectInArea": "everything in the area",
       "GetFirstObjectInShape": "everyone near it", "GetNextObjectInShape": "everyone near it", "GetHenchman": "the henchman", "GetModule": "the module", "GetArea": "the area", "GetNearestSeenEnemy": "the nearest enemy", "GetNearestEnemy": "the nearest enemy",
       "GetAttackTarget": "its enemy", "GetAttemptedAttackTarget": "its enemy", "GetMyMaster": "the master", "GetAreaOfEffectCreator": "whoever made it", "GetLastUnlocked": "whoever unlocked it", "GetLastDisarmed": "whoever disarmed it",
       "GetSittingCreature": "whoever sits on it", "GetTransitionTarget": "the other side", "GetBlockingDoor": "the door in its way", "GetLastTrapDetected": "the trap", "GetLastLocked": "whoever locked it", "GetNearestTrapToObject": "the nearest trap"}
# The function that asks for whoever set it off, and the event it belongs to: (where, event)
EVENTS = {"GetLastUsedBy": ("thing", "OnUsed"), "GetLastOpenedBy": ("thing", "OnOpen"), "GetLastClosedBy": ("thing", "OnClose"), "GetClickingObject": ("door", "OnAreaTransitionClick"), "GetPlaceableLastClickedBy": ("thing", "OnLeftClick"),
          "GetEnteringObject": ("trigger", "OnEnter"), "GetExitingObject": ("trigger", "OnExit"), "GetItemActivated": ("module", "OnActivateItem"), "GetItemActivator": ("module", "OnActivateItem"), "GetModuleItemAcquired": ("module", "OnAcquireItem"),
          "GetModuleItemAcquiredBy": ("module", "OnAcquireItem"), "GetModuleItemLost": ("module", "OnUnAcquireItem"), "GetPCItemLastEquipped": ("module", "OnPlayerEquipItem"), "GetPCItemLastEquippedBy": ("module", "OnPlayerEquipItem"),
          "GetPCItemLastUnequipped": ("module", "OnPlayerUnEquipItem"), "GetLastPCRested": ("module", "OnPlayerRest"), "GetLastPlayerDied": ("module", "OnPlayerDeath"), "GetLastPlayerDying": ("module", "OnPlayerDying"),
          "GetLastRespawnButtonPresser": ("module", "OnPlayerRespawn"), "GetPCLevellingUp": ("module", "OnPlayerLevelUp"), "GetLastDisturbed": ("thing", "OnInventoryDisturbed"), "GetInventoryDisturbItem": ("thing", "OnInventoryDisturbed"),
          "GetLastUnlocked": ("door", "OnUnlock"), "GetLastDisarmed": ("trigger", "OnDisarm"), "GetSpellTargetObject": ("spell", ""), "GetSpellTargetLocation": ("spell", ""), "GetSpellId": ("spell", ""), "GetLastSpellCaster": ("thing", "OnSpellCastAt"),
          "GetLastSpell": ("thing", "OnSpellCastAt"), "GetLastPerceived": ("creature", "OnPerception"), "GetListenPatternNumber": ("creature", "OnConversation"), "GetLastSpeaker": ("creature", "OnConversation"),
          "GetUserDefinedEventNumber": ("creature", "OnUserDefined"), "GetLastDamager": ("creature", "OnDamaged"), "GetLastAttacker": ("creature", "OnPhysicalAttacked"), "GetLastKiller": ("creature", "OnDeath"), "GetBlockingDoor": ("creature", "OnBlocked"),
          "GetPCSpeaker": ("talk", "do")}
# The field of a blueprint in which the game's makers hung a script -> (where, event)
FIELDS = {"utc.ScriptSpawn": ("creature", "OnSpawn"), "utc.ScriptHeartbeat": ("creature", "OnHeartbeat"), "utc.ScriptOnNotice": ("creature", "OnPerception"), "utc.ScriptEndRound": ("creature", "OnCombatRoundEnd"), "utc.ScriptDialogue": ("creature", "OnConversation"),
          "utc.ScriptAttacked": ("creature", "OnPhysicalAttacked"), "utc.ScriptDamaged": ("creature", "OnDamaged"), "utc.ScriptDeath": ("creature", "OnDeath"), "utc.ScriptDisturbed": ("creature", "OnDisturbed"), "utc.ScriptRested": ("creature", "OnRested"),
          "utc.ScriptSpellAt": ("creature", "OnSpellCastAt"), "utc.ScriptOnBlocked": ("creature", "OnBlocked"), "utc.ScriptUserDefine": ("creature", "OnUserDefined"), "utp.OnUsed": ("thing", "OnUsed"), "utp.OnOpen": ("thing", "OnOpen"),
          "utp.OnClosed": ("thing", "OnClose"), "utp.OnDeath": ("thing", "OnDeath"), "utp.OnDamaged": ("thing", "OnDamaged"), "utp.OnHeartbeat": ("thing", "OnHeartbeat"), "utp.OnInvDisturbed": ("thing", "OnInventoryDisturbed"), "utp.OnClick": ("thing", "OnLeftClick"),
          "utp.OnUserDefined": ("thing", "OnUserDefined"), "utp.OnSpellCastAt": ("thing", "OnSpellCastAt"), "utp.OnLock": ("thing", "OnLock"), "utp.OnUnlock": ("thing", "OnUnlock"), "utp.OnMeleeAttacked": ("thing", "OnPhysicalAttacked"),
          "utd.OnClick": ("door", "OnAreaTransitionClick"), "utd.OnFailToOpen": ("door", "OnFailToOpen"), "utd.OnOpen": ("door", "OnOpen"), "utd.OnDeath": ("door", "OnDeath"), "utd.OnTrapTriggered": ("trigger", "OnTrapTriggered"),
          "utd.OnUserDefined": ("door", "OnUserDefined"), "utd.OnHeartbeat": ("door", "OnHeartbeat"), "utt.ScriptOnEnter": ("trigger", "OnEnter"), "utt.ScriptOnExit": ("trigger", "OnExit"), "utt.ScriptHeartbeat": ("trigger", "OnHeartbeat"),
          "utt.ScriptUserDefine": ("trigger", "OnUserDefined"), "utt.OnTrapTriggered": ("trigger", "OnTrapTriggered"), "utt.OnClick": ("trigger", "OnClick"), "utt.OnDisarm": ("trigger", "OnDisarm"), "ute.OnEntered": ("encounter", "OnEnter"),
          "ute.OnExhausted": ("encounter", "OnExhausted"), "ute.OnExit": ("encounter", "OnExit"), "ute.OnHeartbeat": ("encounter", "OnHeartbeat"), "ute.OnUserDefined": ("encounter", "OnUserDefined"), "utm.OnOpenStore": ("store", "OnOpenStore"),
          "utm.OnStoreClosed": ("store", "OnStoreClosed"), "dlg.Script": ("talk", "do"), "dlg.Active": ("talk", "if"), "dlg.EndConversation": ("talk", "end"), "dlg.EndConverAbort": ("talk", "end")}

# What a function does: how much it matters (3: that is what the script is for, 1: it goes along), and the words. {by}: who does it, {0}: what it is given first
DOES = {
    "ActionSit": (3, "{by} sits down on {0}"), "ActionStartConversation": (3, "{by} begins a talk with {0}"), "BeginConversation": (3, "{by} begins a talk"), "SpeakOneLinerConversation": (3, "{by} says a one-liner"), "SpeakString": (2, "{by} says a sentence"),
    "ActionSpeakString": (2, "{by} says a sentence"), "ActionSpeakStringByStrRef": (2, "{by} says a sentence"), "SpeakStringByStrRef": (2, "{by} says a sentence"), "FloatingTextStringOnCreature": (2, "a text floats over {1}"),
    "FloatingTextStrRefOnCreature": (2, "a text floats over {1}"), "SendMessageToPC": (1, "{0} gets a message"), "JumpToObject": (3, "{by} jumps to {0}"), "ActionJumpToObject": (3, "{by} jumps to {0}"), "JumpToLocation": (3, "{by} jumps to {0}"),
    "ActionJumpToLocation": (3, "{by} jumps to {0}"), "OpenStore": (3, "opens {0} for {1}"), "gplotAppraiseOpenStore": (3, "opens {0} for {1}"), "gplotAppraiseFavOpenStore": (3, "opens {0} for {1} with better prices"),
    "RewardGP": (3, "gives {1} {0} gold"), "GiveGoldToCreature": (3, "gives {0} {1} gold"), "TakeGold": (3, "takes {0} gold from {1}"), "TakeGoldFromCreature": (3, "takes {0} gold from {1}"), "RewardXP": (3, "gives {2} the experience of the journal entry {0}"),
    "GiveXPToCreature": (3, "gives {0} {1} experience"), "SetXP": (3, "sets the experience of {0}"), "CreateItemOnObject": (3, "gives {1} the item {0}"), "dbCreateItemOnObject": (3, "gives {1} treasure"), "CopyItem": (2, "gives {1} a copy of {0}"),
    "ActionGiveItem": (3, "{by} gives {1} {0}"), "ActionTakeItem": (3, "{by} takes {0} from {1}"), "ActionPickUpItem": (3, "{by} picks up {0}"), "ActionEquipItem": (2, "{by} puts on {0}"), "ActionUnequipItem": (2, "{by} takes off {0}"),
    "ActionOpenDoor": (3, "{by} opens {0}"), "ActionCloseDoor": (3, "{by} closes {0}"), "ActionLockObject": (3, "{by} locks {0}"), "ActionUnlockObject": (3, "{by} unlocks {0}"), "DoDoorAction": (3, "{by} opens or smashes {0}"),
    "DoPlaceableObjectAction": (3, "{by} uses {0}"), "ActionInteractObject": (3, "{by} uses {0}"), "ActionUseItemOnObject": (2, "{by} uses {0} on {2}"), "ActionRest": (3, "{by} sleeps"), "ForceRest": (3, "{0} is rested at once"),
    "AddHenchman": (3, "{1} joins {0} as a henchman"), "RemoveHenchman": (3, "{1} is no henchman of {0} any more"), "HireHenchman": (3, "{1} joins {0} as a henchman"), "FireHenchman": (3, "{1} is no henchman of {0} any more"),
    "LevelUpHenchman": (3, "{0} gains a level"), "SetMaxHenchmen": (2, "allows more henchmen"), "OpenInventory": (3, "opens the inventory of {0} for {1}"), "ActionRandomWalk": (3, "{by} wanders about"), "WalkWayPoints": (2, "walks along its waypoints"),
    "ActionMoveToObject": (3, "{by} walks to {0}"), "ActionForceMoveToObject": (3, "{by} walks to {0}"), "ActionMoveToLocation": (3, "{by} walks to {0}"), "ActionForceMoveToLocation": (3, "{by} walks to {0}"), "ActionMoveAwayFromObject": (3, "{by} runs away from {0}"),
    "ActionForceFollowObject": (3, "{by} follows {0}"), "ActionAttack": (3, "{by} attacks {0}"), "WrapperActionAttack": (2, "{by} attacks {0}"), "DetermineCombatRound": (2, "{by} fights"), "SurrenderToEnemies": (3, "{by} surrenders"),
    "SetIsTemporaryEnemy": (3, "{1} becomes an enemy of {0}"), "SetIsTemporaryFriend": (3, "{1} becomes a friend of {0}"), "SetIsTemporaryNeutral": (3, "{1} becomes neutral to {0}"), "AdjustReputation": (3, "{1} and his faction think {2} of {0}"),
    "ClearPersonalReputation": (2, "{1} forgets that {0} was an enemy"), "ChangeToStandardFaction": (3, "{0} changes to the faction {1}"), "ChangeFaction": (3, "{0} changes to the faction of {1}"),
    "ActionCastSpellAtObject": (3, "{by} casts the spell {0} at {1}"), "ActionCastSpellAtLocation": (3, "{by} casts the spell {0} at {1}"), "ActionCastFakeSpellAtObject": (1, "{by} looks as if he cast {0} at {1}"), "ActionCastFakeSpellAtLocation": (1, "{by} looks as if he cast {0}"),
    "ActionUseFeat": (2, "{by} uses the feat {0} on {1}"), "ActionUseSkill": (2, "{by} uses the skill {0} on {1}"), "PlayVoiceChat": (1, "{1} calls out: {0}"), "PlayAnimation": (1, "{by} makes the movement: {0}"), "ActionPlayAnimation": (1, "{by} makes the movement: {0}"),
    "PlaySound": (1, "a sound is heard"), "PlaySoundByStrRef": (1, "a sound is heard"), "MusicBackgroundPlay": (3, "music begins in the area"), "MusicBackgroundStop": (3, "the music stops"), "MusicBattlePlay": (3, "battle music begins"),
    "MusicBackgroundChangeDay": (3, "changes the music of the area"), "MusicBackgroundChangeNight": (3, "changes the music of the area at night"), "MusicBattleChange": (3, "changes the battle music"), "AddJournalQuestEntry": (3, "writes the journal entry {0} for {2}"),
    "RemoveJournalQuestEntry": (3, "takes the journal entry {0} from {1}"), "AdjustAlignment": (3, "shifts the alignment of {0} towards {1}"), "SetIdentified": (3, "identifies {0}"), "SetPlotFlag": (1, "changes whether {0} can be destroyed"),
    "SetImmortal": (2, "changes whether {0} can die"), "SetIsDestroyable": (1, "the dead body stays"), "SetEncounterActive": (3, "switches the encounter {1} on or off"), "ExecuteScript": (2, "runs the script {0} for {1}"), "SignalEvent": (1, "sends {0} an event"),
    "SetLocked": (3, "{1} {0}"), "SetTrapActive": (2, "arms or disarms the trap at {0}"), "SetTrapDisabled": (3, "disarms the trap at {0}"), "SetWeather": (3, "changes the weather"), "SetTime": (3, "sets the time of day"), "FadeToBlack": (3, "darkens the screen of {0}"),
    "FadeFromBlack": (3, "the screen of {0} becomes bright again"), "SetCutsceneMode": (3, "begins or ends a cutscene for {0}"), "SetCameraFacing": (2, "moves the camera"), "ExploreAreaForPlayer": (3, "shows {1} the map of {0}"), "EndGame": (3, "ends the game with a film"),
    "StartNewModule": (3, "starts the module {0}"), "PopUpDeathGUIPanel": (3, "shows {0} the window of death"), "PopUpGUIPanel": (3, "opens a window for {0}"), "ExportAllCharacters": (3, "saves all characters"), "BootPC": (3, "throws {0} out of the game"),
    "SetCampaignInt": (3, "remembers something in the database"), "SetCampaignString": (3, "remembers something in the database"), "StoreCampaignObject": (3, "keeps {2} in the database"), "RetrieveCampaignObject": (3, "brings back something from the database"),
    "DeleteCampaignVariable": (2, "forgets something in the database"), "SetCreatureAppearanceType": (3, "changes how {0} looks"), "SetPhenoType": (2, "changes the shape of {1}"), "SetCreatureTailType": (2, "changes the tail of {1}"), "SetPortraitId": (1, "changes the portrait of {0}"),
    "SetName": (2, "gives {0} another name"), "SetFogColor": (3, "changes the color of the fog"), "SetFogAmount": (3, "changes the fog"), "SetAreaLightColor": (3, "changes the light of the area"), "SetPlaceableIllumination": (2, "switches the light of {0}"),
    "SetActionMode": (3, "{0} changes to the mode {1}"), "SetCustomToken": (1, "fills in a word of the talk"), "SetItemCharges": (2, "changes the charges of {0}"), "AddItemProperty": (3, "enchants {1}"), "RemoveItemProperty": (3, "takes an enchantment off {0}"),
    "SetItemStackSize": (1, "changes how many of {0} there are"), "ActionUseTalentOnObject": (2, "{by} uses its best ability on {1}"), "ActionUseTalentAtLocation": (2, "{by} uses its best ability"), "DayToNight": (2, "it becomes night for {0}"), "NightToDay": (2, "it becomes day for {0}"),
    "SetLocalInt": (1, "remembers {1} at {0}"), "SetLocalString": (1, "remembers {1} at {0}"), "SetLocalFloat": (1, "remembers {1} at {0}"), "SetLocalObject": (1, "remembers {1} at {0}"), "SetLocalLocation": (1, "remembers the place {1} at {0}"),
    "DeleteLocalInt": (1, "forgets {1} at {0}"), "DeleteLocalString": (1, "forgets {1} at {0}"), "DeleteLocalObject": (1, "forgets {1} at {0}"), "ActionForceFollow": (3, "{by} follows {0}"), "SetFacing": (0, ""), "SetFacingPoint": (0, ""), "SetCommandable": (0, ""),
    "GenerateLowTreasure": (3, "puts little treasure into it for {0}"), "GenerateMediumTreasure": (3, "puts some treasure into it for {0}"), "GenerateHighTreasure": (3, "puts much treasure into it for {0}"), "GenerateBossTreasure": (3, "gives special treasure to everyone in the party"),
    "GenerateNPCTreasure": (1, "carries some treasure"), "CreateGenericClassItem": (3, "gives treasure that fits the class"), "CreateSpecificWeapon": (3, "gives a weapon that fits the class"), "CreateGold": (2, "gives gold"),
    "TransformObjectToCreature": (3, "{0} turns into the creature {1}"), "UseSecretTransport": (3, "{0} and his companions jump to another place"), "RevealSecretItem": (3, "a hidden thing appears"), "ResetSecretItem": (3, "a secret is hidden again"),
    "KillAndReplaceDecay": (3, "the dead body stays for a while"), "KillAndReplaceDecorative": (3, "the dead body stays"), "KillAndReplaceSelectable": (3, "the dead body stays with its name"), "KillAndReplaceRaiseable": (3, "the dead body stays and can be raised"),
    "KillAndReplaceLootable": (3, "the dead body stays and can be searched for loot"), "KillAndExplode": (3, "the dead body explodes"), "EscapeArea": (3, "{by} runs to the exit and is gone"), "ActionEscapeArea": (3, "{by} runs to the exit and is gone"),
    "TalentFlee": (3, "{by} runs away"), "SetListening": (0, ""), "SetListenPattern": (0, ""), "SetListeningPatterns": (0, ""), "SetAssociateListenPatterns": (0, ""), "ApplyDismemberment": (1, "blood"), "SetCreatureBodyPart": (2, "changes the body of {2}"),
    "ActionDismount": (3, "{by} gets off his horse"), "HorseDismount": (3, "{0} gets off his horse"), "HorseMount": (3, "{0} mounts his horse"), "HorseCreateHorse": (3, "a horse appears"), "ActionMount": (3, "{by} mounts his horse"),
    "SetTransitionTarget": (3, "the way through {0} leads somewhere else"), "SetSkyBox": (3, "changes the sky"), "CreateTrapAtLocation": (3, "sets a trap"), "CreateTrapOnObject": (3, "sets a trap at {1}"), "ActionBarter": (3, "{by} trades with {0}"),
}
# Effects: what ApplyEffectToObject and its like do, {0} is whom it is put on
EFFECTS = {
    "EffectHeal": (3, "heals {0}"), "EffectDamage": (3, "hurts {0}{harm}"), "EffectDeath": (3, "kills {0}"), "EffectResurrection": (3, "brings {0} back to life"), "EffectPolymorph": (3, "{0} changes into another shape"), "EffectVisualEffect": (1, "a light is seen at {0}"),
    "EffectPoison": (3, "poisons {0}"), "EffectDisease": (3, "makes {0} ill"), "EffectParalyze": (3, "paralyzes {0}"), "EffectSleep": (3, "puts {0} to sleep"), "EffectStunned": (3, "stuns {0}"), "EffectKnockdown": (3, "throws {0} to the ground"),
    "EffectInvisibility": (3, "makes {0} invisible"), "EffectAbilityIncrease": (3, "makes {0} stronger or more able"), "EffectAbilityDecrease": (3, "makes {0} weaker"), "EffectACIncrease": (3, "protects {0} with armor class"), "EffectACDecrease": (3, "takes armor class from {0}"),
    "EffectHaste": (3, "makes {0} faster"), "EffectSlow": (3, "slows {0} down"), "EffectBlindness": (3, "blinds {0}"), "EffectCharmed": (3, "charms {0}"), "EffectDominated": (3, "takes over {0}"), "EffectConfused": (3, "confuses {0}"), "EffectFrightened": (3, "frightens {0}"),
    "EffectSummonCreature": (3, "summons a creature"), "EffectCutsceneParalyze": (2, "holds {0} still"), "EffectCutsceneImmobilize": (2, "holds {0} still"), "EffectRegenerate": (3, "{0} heals bit by bit"), "EffectAreaOfEffect": (3, "a cloud or field spreads"),
    "EffectDamageShield": (3, "a shield hurts whoever attacks {0}"), "EffectConcealment": (3, "conceals {0}"), "EffectSpellResistanceIncrease": (3, "protects {0} from spells"), "EffectDamageResistance": (3, "protects {0} from damage"), "EffectDamageReduction": (3, "protects {0} from damage"),
    "EffectTemporaryHitpoints": (3, "gives {0} more hit points for a time"), "EffectAttackIncrease": (3, "{0} hits better"), "EffectAttackDecrease": (3, "{0} hits worse"), "EffectDamageIncrease": (3, "{0} hits harder"), "EffectSavingThrowIncrease": (3, "{0} saves better"),
    "EffectDisappear": (3, "{0} flies away"), "EffectDisappearAppear": (3, "{0} jumps to another place"), "EffectAppear": (1, "{0} comes down from above"), "EffectPetrify": (3, "turns {0} to stone"), "EffectSilence": (3, "silences {0}"), "EffectCurse": (3, "curses {0}"),
    "EffectNegativeLevel": (3, "takes levels from {0}"), "EffectTrueSeeing": (3, "{0} sees everything"), "EffectSeeInvisible": (3, "{0} sees what is invisible"), "EffectUltravision": (3, "{0} sees in the dark"), "EffectImmunity": (2, "makes {0} immune"),
    "EffectTurned": (3, "turns {0} away"), "EffectEntangle": (3, "entangles {0}"), "EffectMovementSpeedIncrease": (3, "makes {0} faster"), "EffectMovementSpeedDecrease": (3, "slows {0} down"), "EffectDazed": (3, "dazes {0}"), "EffectBeam": (1, "a beam is seen"),
    "EffectSwarm": (3, "summons creatures one after another"), "EffectDispelMagicAll": (3, "takes all magic off {0}"), "EffectDispelMagicBest": (3, "takes a magic off {0}"), "EffectCutsceneGhost": (2, "{0} can walk through others"), "EffectSkillIncrease": (3, "{0} gets better at a skill")}
HARMS = {"DAMAGE_TYPE_FIRE": "fire", "DAMAGE_TYPE_COLD": "cold", "DAMAGE_TYPE_ACID": "acid", "DAMAGE_TYPE_ELECTRICAL": "lightning", "DAMAGE_TYPE_SONIC": "noise", "DAMAGE_TYPE_NEGATIVE": "negative energy", "DAMAGE_TYPE_POSITIVE": "positive energy",
         "DAMAGE_TYPE_DIVINE": "holy power", "DAMAGE_TYPE_MAGICAL": "magic"}
LATE = 10  # seconds: what comes sooner only waits for a movement
STORY = re.compile(r"(?:x0_d[12]_(?:deek|dorna|xanos|.*story)|x2_(?:con_ban|hen_|iw_|inath|ival|nathromance|valromance|djinn|gate_|portal_|smith|ens_|d1_|d2_)|xp2_valstory|x0_portal_|x0_inf_|x[02]_evt_|act_|con_q|q2_|nw_ch_(?:check|action|hen)|nw_all_feedback|m\d_ud_|nw_m\d|x0_hen_|x0_i0_)")
TESTS = re.compile(r"cheat|x0_cheat|x[02]_dm_|x3_fix_|nw_test_|nw_nui_demo|\w+_(?:dbg|demo)$")
SPELL = re.compile(r"(?:nw|x0|x2|x3)_s\d_")
NEWER = {"nw": 0, "x0": 1, "x2": 1}  # of two scripts that do the same, the one of the first game is the plainest
WIZARD = re.compile(r"nw_(?:d[12]_)?j_")
HENCHMAN = re.compile(r"(?:nw_ch_|x0_ch_|x0_d[12]_(?:hen|cast|has|target)|x2_d[12]_(?:hen|target)|x2_hb_|x0_hb_)")


def said(name, *before):
    """SPELL_NEGATIVE_ENERGY_RAY -> negative energy ray"""
    for one in before:
        name = name.removeprefix(one)
    return name.replace("_", " ").lower()


def text_of(one):
    """A text of the script when it is one, or how it is put together: "DST_" + its tag, "WP_" + its variable Destination. "..." is what only the code knows"""
    if one[0] == "text":
        return one[1]
    if one[0] == "two" and one[1] == "+":
        parts = [text_of(part) or "..." * (part != ("text", "")) for part in one[2:4]]
        return " + ".join(filter(None, parts)) if {*parts} - {"...", ""} else ""
    if one == ("call", "GetTag", (SELF,)) or one == ("call", "GetTag", ()):
        return "its tag"
    if one[0] == "call" and one[1] == "IntToString" and one[2]:
        return text_of(one[2][0])
    if one[0] == "call" and one[1] in ("GetLocalString", "GetLocalInt") and len(one[2]) > 1 and one[2][0] == SELF and one[2][1][0] == "text":
        return f"its variable {one[2][1][1]}"
    return ""


def tagged(what, tag):
    """the thing with the tag GATE; the thing whose tag stands in its variable Gate"""
    return f"{what.removesuffix(' with the tag')} whose tag stands in {tag}" if tag.startswith("its variable ") and " + " not in tag else f"{what} {tag}"


def who(one, talk=False):
    """An expression as people would call it"""
    kind = one[0]
    if one == SELF:
        return "the speaker" if talk else "it"
    if kind == "word":
        return "" if one[1].startswith("OBJECT_INVALID") else said(one[1])
    if kind == "either":
        first, second = who(one[2], talk), who(one[3], talk)
        return second if first in ("", "something", "it") else first
    if kind == "call":
        name, given = one[1], one[2]
        if name in ("GetNearestObjectByTag", "GetObjectByTag", "GetWaypointByTag"):
            tag = text_of(given[0]) if given else ""
            return tagged("the waypoint" if name == "GetWaypointByTag" else "the nearest thing with the tag" if name.startswith("GetNearest") else "the thing with the tag", tag) if tag else "another thing"
        if name == "GetItemPossessedBy" and given:
            return f"the item {text_of(given[1]) or 'he needs'} of {who(given[0], talk)}" if len(given) > 1 else "an item"
        if name == "GetItemInSlot":
            return "what he wears or holds"
        if name in ("GetFirstItemInInventory", "GetNextItemInInventory"):
            return f"the items of {who(given[0], talk) if given else 'it'}"
        if name == "GetNearestCreature":
            return "the nearest player" if any(part == ("word", "PLAYER_CHAR_IS_PC") for part in given) else "the nearest creature"
        if name == "GetNearestObject":
            return "the nearest " + (said(given[0][1], "OBJECT_TYPE_") if given and given[0][0] == "word" else "thing")
        if name == "GetAssociate":
            return "the " + (said(given[0][1], "ASSOCIATE_TYPE_") if given and given[0][0] == "word" else "companion")
        if name == "GetMaster":
            return "the master"
        if name in ("GetLocation", "GetPosition", "GetPositionFromLocation"):
            return who(given[0], talk) if given else "it"
        if name in ("GetLocalObject", "GetLocalLocation"):
            return "what was remembered"
        if name == "CreateObject":
            return "the new one"
        if name == "CreateItemOnObject":
            return "the new item"
        if name in WHO:
            return WHO[name]
        inner = next((WHO[other] for other in names_in(one) if other in WHO), "")
        return inner or "something"
    if kind == "text":
        return one[1]
    if kind == "number":
        return f"{one[1]:g}"
    return "something"


def value(one, talk=False):
    """What a function is given, in words: a spell, a kind of alignment, a number, somebody"""
    if one[0] == "word" and "_" in one[1] and not one[1].startswith("OBJECT_"):
        return said(one[1], "SPELL_", "ALIGNMENT_", "ACTION_MODE_", "VOICE_CHAT_", "ANIMATION_LOOPING_", "ANIMATION_FIREFORGET_", "ANIMATION_PLACEABLE_", "ANIMATION_DOOR_", "SKILL_", "FEAT_", "STANDARD_FACTION_", "RACIAL_TYPE_", "CLASS_TYPE_")
    if one[0] in ("text", "number"):
        return who(one)
    if one[0] == "two" and one[1] == "+":
        return text_of(one) or "some"
    if one[0] == "call" and one[1] in ("GetLocalString", "GetLocalInt") and len(one[2]) > 1 and text_of(one[2][1]):
        return f"in the variable {text_of(one[2][1])}"
    return who(one, talk)


class Told(NamedTuple):
    """What the rules make of a script"""
    does: str
    where: str
    event: str
    needs: str
    asks: bool     # a condition of a conversation


def phrase(deed, talk):
    """(how much it matters, the words) of one deed, or None"""
    name, given = deed.what, deed.given
    by = who(deed.by, talk)
    if name in ("ApplyEffectToObject", "ApplyEffectAtLocation") and len(given) > 1:
        effect = next((EFFECTS[one] for one in names_in(given[1]) if one in EFFECTS), None)
        harm = next((f" with {HARMS[one[1]]}" for call in parts_in(given[1], "EffectDamage") for one in call[2] if one[0] == "word" and one[1] in HARMS), "")
        return effect and (effect[0], effect[1].format(who(given[2], talk) if len(given) > 2 else "it", harm=harm))
    if name == "DestroyObject" and given:
        item = next(parts_in(given[0], "GetItemPossessedBy"), None)
        if item:
            return 3, f"takes {who(item, talk).replace(' of ', ' from ', 1)}"
        return (1, "it is gone afterwards") if given[0] == SELF else (2, f"{who(given[0], talk)} disappears")
    if name == "CreateObject" and len(given) > 2:
        kind = said(given[0][1], "OBJECT_TYPE_") if given[0][0] == "word" else "thing"
        return 3, f"the {kind.replace('placeable', 'thing')} {value(given[1])} appears at {who(given[2], talk)}"
    if name == "SetLocked" and len(given) > 1:
        return 3, f"{'unlocks' if given[1] == nssreader.NO else 'locks'} {who(given[0], talk)}"
    if name == "AdjustReputation" and len(given) > 2:
        worse = given[2][0] == "number" and given[2][1] < 0 or given[2][0] == "two"
        return 3, f"{who(given[1], talk)} becomes an enemy of {who(given[0], talk)}" if worse else f"{who(given[1], talk)} thinks better of {who(given[0], talk)}"
    if name.startswith(("CTG_Create", "CreateGeneric", "GenerateTreasure")):
        return 3, "puts treasure into it"
    rule = DOES.get(name)
    if not rule or not rule[0]:
        return None
    words, form = [value(one, talk) for one in given], rule[1]
    if name in ("OpenStore", "gplotAppraiseOpenStore", "gplotAppraiseFavOpenStore") and words:
        words[0] = re.sub(r"\bthing\b", "store", words[0])
    if given and deed.by == given[0]:  # "the nearest door opens the nearest door"
        form = form.removeprefix("{by} ")
    if name in ("SetIsTemporaryEnemy", "SetIsTemporaryFriend", "SetIsTemporaryNeutral", "AddHenchman", "RemoveHenchman", "HireHenchman", "FireHenchman") and len(words) == 1:
        words.append("the speaker" if talk else "it")
    if name in ("AddHenchman",) and not words:
        return None
    return rule[0], form.format(*(words + ["it"] * 6), by=by).strip()


# ---- questions ----------------------------------------------------------------------------------------------------------------
MODES = {"GetIsNight": "it is night", "GetIsDay": "it is day", "GetIsDusk": "it is dusk", "GetIsDawn": "it is dawn"}
STATES = {"GetIsPC": "{0} is a player", "GetIsDM": "{0} is a dungeon master", "GetIsEnemy": "{0} is an enemy", "GetIsFriend": "{0} is a friend", "GetIsInCombat": "{0} is in combat", "GetIsDead": "{0} is dead", "GetIsOpen": "{0} is open", "GetLocked": "{0} is locked",
          "GetIsTrapped": "{0} is trapped", "GetIsObjectValid": "there is {0}", "GetIsReactionTypeFriendly": "{0} is no enemy", "GetPlotFlag": "{0} can't be destroyed", "IsInConversation": "{0} is in a talk", "GetIsResting": "{0} rests", "GetHasInventory": "{0} has an inventory",
          "GetStealthMode": "{0} sneaks", "GetIsImmune": "{0} is immune", "GetIsPossessedFamiliar": "{0} is a familiar", "GetFactionEqual": "both are of one faction", "GetIsListening": "{0} listens", "GetCommandable": "{0} can be given orders"}
TRUTHS = STATES.keys() | {"GetHasSpell", "GetHasFeat", "GetHasSkill", "GetActionMode", "AutoDC", "HasGold", "GetIsSkillSuccessful"}  # what is asked as yes or no, also when a number comes back
DIFFICULTY = {0: "easy", 1: "medium", 2: "hard"}
SKILLS = {22: "appraise", 23: "bluff", 24: "intimidate"}
STUPID = {("<", 9): "stupid (Intelligence below 9)", ("<=", 8): "stupid (Intelligence below 9)", (">=", 9): "not stupid (Intelligence 9 or more)", (">", 8): "not stupid (Intelligence 9 or more)"}
SIGN = {">": "more than {}", ">=": "at least {}", "<": "less than {}", "<=": "at most {}", "==": "{}", "!=": "not {}"}


def asked(one, talk=True, deep=0):
    """A question in words, or "" if the rules don't understand it"""
    if deep > 6:
        return ""
    kind = one[0]
    if kind == "not":
        inner = asked(one[1], talk, deep + 1)
        return f"not: {inner}" if inner and not inner.startswith("not: ") else inner.removeprefix("not: ")
    if kind == "two" and one[1] in ("&&", "||", "&", "|") and not (one[1] == "&" and one[3][0] in ("number", "word")):
        parts = [part for part in (asked(one[2], talk, deep + 1), asked(one[3], talk, deep + 1)) if part]
        if len(parts) == 2 and one[1][0] == "|":  # "the player is a wizard or the player is a bard" -> a wizard or bard
            a, b = parts
            common = 0
            while common < min(len(a), len(b)) and a[common] == b[common]:
                common += 1
            common = a[:common].rfind(" ") + 1
            return f"{a} or {b[common:]}" if common > 8 else f"{a} or {b}"
        return (" and " if one[1][0] == "&" else " or ").join(dict.fromkeys(parts))
    if kind == "two" and one[1] == "+" and (classes := {said(call[2][0][1], "CLASS_TYPE_"): call for call in parts_in(one, "GetLevelByClass") if call[2] and call[2][0][0] == "word"}):
        return asked(("two", ">", one, ("number", 0)), talk, deep + 1) if classes else ""
    if kind == "two" and one[2][0] == "call" and one[2][1] in TRUTHS and one[3][0] in ("number", "word"):  # "GetHasSpell(...) > 0"
        sign, right = one[1], one[3]
        if sign == ">" and right == nssreader.NO or sign == ">=" and right == nssreader.YES or sign == "==" and right == nssreader.YES or sign == "!=" and right == nssreader.NO:
            return asked(one[2], talk, deep + 1)
        if sign == "==" and right == nssreader.NO or sign == "!=" and right == nssreader.YES or sign == "<" and right == nssreader.YES:
            return asked(("not", one[2]), talk, deep + 1)
    if kind == "two" and one[1] in SIGN:
        left, right, sign = one[2], one[3], one[1]
        whole = right[0] == "number" and isinstance(right[1], int) and sign in (">", "<=")  # "more than 14" is "at least 15", and so everybody says it
        amount = SIGN[{">": ">=", "<=": "<"}[sign] if whole else sign].format(right[1] + 1 if whole else value(right, talk)) if right[0] == "number" else ""
        calls = list(names_in(left))
        if "GetLevelByClass" in calls and right[0] == "number":
            classes = [said(call[2][0][1], "CLASS_TYPE_") for call in parts_in(left, "GetLevelByClass") if call[2] and call[2][0][0] == "word"]
            whom = next((who(call[2][1], talk) for call in parts_in(left, "GetLevelByClass") if len(call[2]) > 1), "the speaker")
            if classes and right[1] <= 1 and one[1] in (">", ">=", "!="):
                return f"{whom} is a {' or '.join(dict.fromkeys(classes))}"
            return f"{whom} is no {' or '.join(dict.fromkeys(classes))}" if classes and one[1] in ("<", "<=", "==") else ""
        for name, words in (("GetAbilityScore", "{who} has {what} {n}"), ("GetSkillRank", "{who} has {n} ranks in {what}"), ("GetHitDice", "{who} has {n} levels"), ("GetGold", "{who} has {n} gold"), ("GetCurrentHitPoints", "{who} has {n} hit points"),
                            ("GetItemStackSize", "there are {n} of them"), ("GetTimeHour", "the hour is {n}"), ("GetLocalInt", "the variable {what} of {who} is {n}"), ("GetCampaignInt", "the database says {n}"), ("GetNumItems", "{who} has {n} of the item {what}"),
                            ("GetListenPatternNumber", "it hears the word number {n}"), ("GetUserDefinedEventNumber", "the event is {n}"), ("GetDistanceBetween", "the distance is {n} meters"), ("GetDistanceToObject", "{who} is {n} meters away"), ("GetReputation", "{who} is thought {n} of")):
            if name in calls:
                if not amount and name == "GetCurrentHitPoints" and "GetMaxHitPoints" in names_in(right):
                    part = next((step[3][1] for step in [right] if step[0] == "two" and step[1] == "/" and step[3][0] == "number"), 1)
                    return f"{who(left[2][0], talk) if left[0] == 'call' and left[2] else 'the speaker' if talk else 'it'} has less than " + ({2: "half", 4: "a quarter", 3: "a third"}.get(part, "all") + " of the hit points")
                if not amount:
                    return ""
                if name == "GetAbilityScore" and ("word", "ABILITY_INTELLIGENCE") in next(parts_in(left, name))[2] and (one[1], right[1]) in STUPID:  # that is how talks tell who is too dumb for a line
                    return f"{who(next((part for part in next(parts_in(left, name))[2] if part[0] == 'call'), SELF), talk)} is {STUPID[one[1], right[1]]}"
                call = next(parts_in(left, name))
                people = [who(part, talk) for part in call[2] if part == SELF or part[0] == "call"]
                what = next((said(part[1], "ABILITY_", "SKILL_") if part[0] == "word" else text_of(part) for part in call[2] if part != SELF and part[0] in ("word", "text", "two")), "")
                return words.format(who=people[0] if people else "the speaker" if talk else "it", what=what, n=amount).replace("  ", " ")
        if right[0] == "word" and left[0] == "call":
            whom = who(left[2][0], talk) if left[2] else "the speaker" if talk else "it"
            no = "not " if one[1] == "!=" else ""
            for name, before, words in (("GetRacialType", "RACIAL_TYPE_", "{} is {}a {}"), ("GetGender", "GENDER_", "{} is {}{}"), ("GetAlignmentGoodEvil", "ALIGNMENT_", "{} is {}{}"), ("GetAlignmentLawChaos", "ALIGNMENT_", "{} is {}{}"),
                                        ("GetObjectType", "OBJECT_TYPE_", "{} is {}a {}"), ("GetEffectType", "EFFECT_TYPE_", "{} has {}the effect {}"), ("GetBaseItemType", "BASE_ITEM_", "{} is {}a {}"), ("GetAssociateType", "ASSOCIATE_TYPE_", "{} is {}a {} of somebody"),
                                        ("GetAppearanceType", "APPEARANCE_TYPE_", "{} looks {}like a {}")):
                if left[1] == name:
                    if name == "GetEffectType":
                        whom = who(next(iter(parts_in(left, "GetFirstEffect")), ("call", "", (SELF,)))[2][0], talk)
                    return words.format(whom, no, said(right[1], before))
        if right == ("word", "OBJECT_INVALID") and left[0] == "call":
            if left[1] == "GetItemPossessedBy":
                return asked(("not", valid) if one[1] == "==" else valid, talk, deep + 1) if (valid := ("call", "GetIsObjectValid", (left,))) else ""
            thing = who(left, talk)
            return f"there is {'no ' if one[1] == '==' else ''}{thing}" if thing and thing not in WHO.values() else ""
        if {"GetMaster"} & set(calls) or right[0] == "call" and right[1] == "GetMaster":
            return "the player is the master of the speaker" if one[1] == "==" else "the player is not the master of the speaker"
        if "GetGold" in calls and one[1] in (">", ">="):
            return f"{who(left[2][0], talk) if left[0] == 'call' and left[2] else 'the player'} has enough gold"
        if left[0] == "call" and left[1] in ("GetLocalString", "GetCampaignString") and len(left[2]) > 1 and right[0] == "text" and text_of(left[2][1]):
            return f"the variable {text_of(left[2][1])} of {who(left[2][0], talk)} is {'not ' if one[1] == '!=' else ''}{right[1] or 'empty'}"
        if "GetTag" in calls and right[0] == "text":
            return f"the tag of {who(next(parts_in(left, 'GetTag'))[2][0], talk) if next(parts_in(left, 'GetTag'))[2] else 'it'} is {'not ' if one[1] == '!=' else ''}{right[1]}"
        if left[0] == "call" and left[1] in ("GetRacialType", "GetGender", "GetClassByPosition") and right[0] == "call" and right[1] == left[1]:
            return f"player and speaker have {'the same' if one[1] == '==' else 'another'} {'race' if left[1] == 'GetRacialType' else 'sex' if left[1] == 'GetGender' else 'class'}"
        if {"d100", "Random", "d20", "d10", "d6", "d4", "d2", "d3", "d8", "d12"} & set(calls) and right[0] == "number":
            return "by chance"
        return ""
    if kind == "call":
        name, given = one[1], one[2]
        if name in MODES:
            return MODES[name]
        if name == "AutoDC" and len(given) > 2:
            skill = said(given[1][1], "SKILL_") if given[1][0] == "word" else SKILLS.get(given[1][1], "skill") if given[1][0] == "number" else "skill"
            return f"{DIFFICULTY.get(given[0][1], 'a')} {skill} roll of {who(given[2], talk)} succeeds"
        if name == "GetIsSkillSuccessful" and len(given) > 1:
            return f"{who(given[0], talk)} makes a {value(given[1])} roll"
        if name == "HasGold" and given:
            return f"{who(given[1], talk) if len(given) > 1 else 'the player'} has at least {value(given[0])} gold"
        if name == "GetHasSpell" and given:
            return f"{who(given[1], talk) if len(given) > 1 else 'the speaker' if talk else 'it'} has the spell {value(given[0])} ready"
        if name == "GetHasFeat" and given:
            return f"{who(given[1], talk) if len(given) > 1 else 'the speaker' if talk else 'it'} has the feat {value(given[0])}"
        if name == "GetActionMode" and len(given) > 1:
            mode = said(given[1][1], "ACTION_MODE_") if given[1][0] == "word" else ""
            return f"{who(given[0], talk)} {'sneaks' if mode == 'stealth' else 'searches' if mode == 'detect' else 'is in the mode ' + mode}" if mode else ""
        if name == "GetLocalInt" and len(given) > 1 and text_of(given[1]):
            return f"the variable {text_of(given[1])} of {who(given[0], talk)} is set"
        if name == "GetIsObjectValid" and given:
            if given[0][0] == "call" and given[0][1] == "GetItemPossessedBy" and len(given[0][2]) > 1:
                return f"{who(given[0][2][0], talk)} has the item {text_of(given[0][2][1]) or 'he needs'}"
            thing = who(given[0], talk)
            return "" if thing in ("it", "the player", "the speaker", "", "something") or thing in WHO.values() else f"there is {thing}"
        if name in STATES:
            return STATES[name].format(who(given[0], talk) if given else "the speaker" if talk else "it")
        if name in ("CheckIntelligenceLow", "CheckIntelligenceNormal", "CheckIntelligenceHigh", "CheckCharismaLow", "CheckCharismaMiddle", "CheckCharismaHigh", "CheckWisdomHigh"):
            return "the player has " + " ".join(re.findall(r"[A-Z][a-z]+", name)[1:]).lower()
        return ""
    return ""


# ---- the whole script ---------------------------------------------------------------------------------------------------------
CLOSED = frozenset(DOES) | {"AutoDC", "HasGold", "DetectSecretItem", "GetNumItems", "bkEvaluationSanityCheck", "TalentHealingSelf", "TalentAdvancedBuff", "SetSpawnInCondition", "GetSpawnInCondition", "MyPrintString", "BanterReady", "X2PreSpellCastCode", "X2GetSpellCastItem"}


def walked(source, find):
    """(the walk through a script, what it gives back) or None: an include has nothing to run"""
    entry = "StartingConditional" if "StartingConditional" in source.functions else "main" if "main" in source.functions else ""
    if not entry:
        return None
    walk = nssreader.Walk(source, find, CLOSED.__contains__)
    backs = walk.run(entry)
    return walk, nssreader.come_to(backs) if entry != "main" else None


def later(seconds):
    much, what = (seconds / 3600, "hour") if seconds >= 3600 else (seconds / 60, "minute") if seconds >= 60 else (seconds, "second")
    return f" after {much:g} {what}{'s' * (much != 1)}" if seconds >= LATE else ""


def done(one):
    """[(who, name)] of the variables that a question wants to be empty: "if (!GetLocalInt(OBJECT_SELF, ..))" """
    if one[0] == "two" and one[1] == "&&":
        return done(one[2]) + done(one[3])
    call = one[1] if one[0] == "not" else one[2] if one[0] == "two" and (one[1], one[3]) in (("==", nssreader.NO), ("!=", nssreader.YES)) else ("",)
    return [call[2][:2]] if call[0] == "call" and call[1] == "GetLocalInt" and len(call[2]) > 1 else []


def without(one, some):
    """A question without the parts that ask for these variables"""
    if one[0] == "two" and one[1] == "&&":
        first, second = without(one[2], some), without(one[3], some)
        return ("two", "&&", first, second) if ("unknown",) not in (first, second) else first if second == ("unknown",) else second
    return ("unknown",) if any(spot in some for spot in done(one)) else one


def told(walk, back, hung=()):
    """What the rules make of it. hung: [(where, event)] the makers hung it at, the most usual first"""
    asks = back is not None
    calls = calls_in([part for deed in walk.deeds for part in (*deed.given, deed.by, *deed.when)] + [*walk.asked, *((back,) if asks else ())])
    called = calls.keys() | {deed.what for deed in walk.deeds}
    where, event = ("talk", "if") if asks else hung[0] if hung else next((EVENTS[name] for name in EVENTS if name in called), ("", ""))
    talk, found = where == "talk", {}
    for deed in walk.deeds:
        if (words := phrase(deed, talk)) and (text := words[1] + later(deed.late)) not in found:
            found[text] = words[0], deed.when
    most = max((much for much, _ in found.values()), default=0)
    if asks:
        does = "" if not (out := asked(back)) else f"true unless {out[5:]}" if out.startswith("not: ") and " and " not in out and " or " not in out else f"true when {out}"
        does = "; ".join(part for part in (does, *[words for words, (much, _) in found.items() if much == 3][:1]) if part)
    else:
        chosen = [(words, when) for words, (much, when) in found.items() if much == most][:3]
        does, kept = "; ".join(words for words, _ in chosen), {deed.given[:2] for deed in walk.deeds if deed.what == "SetLocalInt" and len(deed.given) > 2 and deed.given[2] != nssreader.NO}
        often = [spot for _, when in chosen for one in when for spot in done(one) if spot in kept]
        if question := next((said_ for _, when in chosen for one in when[-2:] if (said_ := asked(without(one, often), talk)) and len(said_) < 90), ""):
            does += f", when {question}"
        if often:
            does += ", only once" if often[0][0] == SELF or (whom := who(often[0][0], talk)) not in WHO.values() else f", only once for {whom}"
    return Told(does[:260], where, event, needs(calls, {text_of(deed.given[1]) for deed in walk.deeds if deed.what.startswith("SetLocal") and len(deed.given) > 1}), asks)


def needs(calls, own):
    """The variables it reads, the tags it looks for, its parameters. own: the variables that it sets itself"""
    out = []
    for name, kind in (("GetLocalInt", "number"), ("GetLocalString", "text"), ("GetLocalFloat", "number")):
        for call in calls.get(name, ()):
            if len(call[2]) > 1 and call[2][0] == SELF and (key := text_of(call[2][1])) and key not in own and " + " not in key:
                out.append(f"the variable {key} ({kind}) on it")
    for name, at, words in (("GetWaypointByTag", 0, "a waypoint with the tag"), ("GetNearestObjectByTag", 0, "something near with the tag"), ("GetObjectByTag", 0, "something with the tag"), ("GetItemPossessedBy", 1, "the item with the tag"),
                            ("GetScriptParam", 0, "the parameter")):
        for call in calls.get(name, ()):
            if len(call[2]) > at and (key := text_of(call[2][at])) and key != "its tag":
                out.append(tagged(words, key))
    return "; ".join(list(dict.fromkeys(out))[:4])


def era(name):
    """For which part of the game it was made"""
    return "Shadows of Undrentide" if name.startswith(("x0_", "x1_", "xp1_")) else "Hordes of the Underdark" if name.startswith(("x2_", "xp2_")) else "patch 1.69 or later" if name.startswith("x3_") else "the first game"


# How the makers called the scripts of a creature by where they hang: nw_c2_bat9 is what a bat does at first
SLOTS = {**dict(zip("123456789", ("OnHeartbeat", "OnPerception", "OnCombatRoundEnd", "OnConversation", "OnPhysicalAttacked", "OnDamaged", "OnDeath", "OnDisturbed", "OnSpawn"))),
         "hbt": "OnHeartbeat", "per": "OnPerception", "cmb": "OnCombatRoundEnd", "cnv": "OnConversation", "att": "OnPhysicalAttacked", "dam": "OnDamaged", "dth": "OnDeath", "dis": "OnDisturbed", "spwn": "OnSpawn", "rst": "OnRested", "spl": "OnSpellCastAt",
         "blk": "OnBlocked", "ud": "OnUserDefined"}


def by_name(name):
    """(where, event) that the name of a script tells, or ("", "")"""
    slot = re.fullmatch(r"nw_[ce]\d_[a-z_]+([1-9])", name) or re.match(r"x0_c2_([a-z]+)_", name) or re.fullmatch(r"\w+_(ud|hbt)", name)
    return ("creature", SLOTS[slot[1]]) if slot and slot[1] in SLOTS else ("", "")


def owner(name):
    """For what it was made: "" if it is good for everybody"""
    return "test" if TESTS.match(name) else "henchman" if HENCHMAN.match(name) else "wizard" if WIZARD.match(name) else "story" if STORY.match(name) else ""
