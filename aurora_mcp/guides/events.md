# Events: where they are set, what to call in them
Set on: module = Edit > Module Properties > Events (module.ifo); area = Area Properties (<area>.are); objects = the
Scripts tab of their properties (blueprint .ut? or the placed instance in <area>.git, same field names). Editing a
blueprint does not change instances already placed. "-" = no script by default. Scripts are resrefs, without .nss.

## Module (module.ifo). Who: functions valid there
| Event | GFF field | Default | Functions |
|---|---|---|---|
| OnModuleLoad | Mod_OnModLoad | x2_mod_def_load | GetModule (no players yet) |
| OnModuleStart | Mod_OnModStart | - | legacy, use OnModuleLoad (unconfirmed) |
| OnClientEnter | Mod_OnClientEntr | x3_mod_def_enter | GetEnteringObject |
| OnClientLeave | Mod_OnClientLeav | - | GetExitingObject |
| OnHeartbeat (6 s) | Mod_OnHeartbeat | - | none; loop GetFirstPC/GetNextPC |
| OnUserDefined | Mod_OnUsrDefined | - | GetUserDefinedEventNumber |
| OnActivateItem | Mod_OnActvtItem | x2_mod_def_act | GetItemActivated, GetItemActivator, GetItemActivatedTarget, GetItemActivatedTargetLocation |
| OnAcquireItem | Mod_OnAcquirItem | x2_mod_def_aqu | GetModuleItemAcquired, ...AcquiredBy, ...AcquiredFrom, ...AcquiredStackSize |
| OnUnAcquireItem | Mod_OnUnAqreItem | x2_mod_def_unaqu | GetModuleItemLost, GetModuleItemLostBy |
| OnPlayerEquipItem | Mod_OnPlrEqItm | x2_mod_def_equ | GetPCItemLastEquipped, GetPCItemLastEquippedBy |
| OnPlayerUnEquipItem | Mod_OnPlrUnEqItm | x2_mod_def_unequ | GetPCItemLastUnequipped, GetPCItemLastUnequippedBy |
| OnPlayerDeath | Mod_OnPlrDeath | nw_o0_death | GetLastPlayerDied, GetLastHostileActor |
| OnPlayerDying | Mod_OnPlrDying | nw_o0_dying | GetLastPlayerDying |
| OnPlayerRespawn | Mod_OnSpawnBtnDn | nw_o0_respawn | GetLastRespawnButtonPresser |
| OnPlayerRest | Mod_OnPlrRest | x2_mod_def_rest | GetLastPCRested, GetLastRestEventType |
| OnPlayerLevelUp | Mod_OnPlrLvlUp | - | GetPCLevellingUp |
| OnCutsceneAbort | Mod_OnCutsnAbort | - | GetLastPCToCancelCutscene |
| OnPlayerChat | Mod_OnPlrChat | - | GetPCChatSpeaker, GetPCChatMessage, GetPCChatVolume (no tells) |
| OnPlayerTarget | Mod_OnPlrTarget | - | GetLastPlayerToSelectTarget, GetTargetingModeSelectedObject/Position |
| OnPlayerGuiEvent | Mod_OnPlrGuiEvt | - | GetLastGuiEventPlayer, ...Type, ...Integer, ...Object, ...Vector |
| OnPlayerTileAction | Mod_OnPlrTileAct | - | GetLastPlayerToDoTileAction, GetLastTileActionId, GetLastTileActionPosition |
| OnNuiEvent | Mod_OnNuiEvent | - | NuiGetEventPlayer, ...Window, ...Type, ...Element, ...ArrayIndex, ...Payload |

The defaults are what the toolset ships for new modules (names found in nwtoolset.exe; check the module's real values).
Replacing a default loses its work (tag-based item scripts, horse menu, respawn panel): ExecuteScript the old one first.

## Area (.are) - OBJECT_SELF is the area
| Event | GFF field | Default | Functions |
|---|---|---|---|
| OnEnter | OnEnter | - | GetEnteringObject (PCs AND creatures: test GetIsPC) |
| OnExit | OnExit | - | GetExitingObject |
| OnHeartbeat | OnHeartbeat | - | |
| OnUserDefined | OnUserDefined | - | GetUserDefinedEventNumber |

## Creature (.utc) - two shipped sets: nw_c2_default* and the XP2 x2_def_* (which calls on to the nw ones)
| Event | GFF field | Standard | XP2 | Functions |
|---|---|---|---|---|
| OnSpawn | ScriptSpawn | nw_c2_default9 | x2_def_spawn | OBJECT_SELF |
| OnHeartbeat | ScriptHeartbeat | nw_c2_default1 | x2_def_heartbeat | |
| OnPerception | ScriptOnNotice | nw_c2_default2 | x2_def_percept | GetLastPerceived, GetLastPerception{Seen,Heard,Vanished,Inaudible} |
| OnCombatRoundEnd | ScriptEndRound | nw_c2_default3 | x2_def_endcombat | GetAttackTarget |
| OnConversation | ScriptDialogue | nw_c2_default4 | x2_def_onconv | GetLastSpeaker, GetListenPatternNumber |
| OnPhysicalAttacked | ScriptAttacked | nw_c2_default5 | x2_def_attacked | GetLastAttacker |
| OnDamaged | ScriptDamaged | nw_c2_default6 | x2_def_ondamage | GetLastDamager, GetTotalDamageDealt |
| OnDeath | ScriptDeath | nw_c2_default7 | x2_def_ondeath | GetLastKiller |
| OnDisturbed | ScriptDisturbed | nw_c2_default8 | x2_def_ondisturb | GetLastDisturbed, GetInventoryDisturbType/Item |
| OnBlocked | ScriptOnBlocked | nw_c2_defaulte | x2_def_onblocked | GetBlockingDoor |
| OnRested | ScriptRested | nw_c2_defaulta | x2_def_rested | |
| OnSpellCastAt | ScriptSpellAt | nw_c2_defaultb | x2_def_spellcast | GetLastSpellCaster, GetLastSpell, GetLastSpellHarmful |
| OnUserDefined | ScriptUserDefine | nw_c2_defaultd | x2_def_userdef | GetUserDefinedEventNumber |
The default scripts ARE the creature AI. Never just replace one: call it with ExecuteScript(name, OBJECT_SELF).
The Conversation field holds the dialog file, not a script.

## Door (.utd) and placeable (.utp)
| Event (D door, P placeable) | GFF field | Functions |
|---|---|---|
| OnOpen D P | OnOpen | GetLastOpenedBy |
| OnClose(d) D P | OnClosed | GetLastClosedBy |
| OnUsed P | OnUsed | GetLastUsedBy (needs Useable) |
| OnInventoryDisturbed P | OnInvDisturbed | GetLastDisturbed, GetInventoryDisturbType, GetInventoryDisturbItem |
| OnAreaTransitionClick D | OnClick | GetClickingObject or GetEnteringObject; GetTransitionTarget(OBJECT_SELF) |
| OnLeftClick P | OnClick | GetPlaceableLastClickedBy |
| OnFailToOpen D | OnFailToOpen | GetClickingObject |
| OnLock / OnUnlock D P | OnLock / OnUnlock | GetLastLocked / GetLastUnlocked |
| OnDamaged D P | OnDamaged | GetLastDamager, GetTotalDamageDealt |
| OnDeath D P | OnDeath | GetLastKiller |
| OnPhysicalAttacked D P | OnMeleeAttacked | GetLastAttacker |
| OnSpellCastAt D P | OnSpellCastAt | GetLastSpellCaster, GetLastSpell |
| OnTrapTriggered D P | OnTrapTriggered | GetEnteringObject |
| OnDisarm D P | OnDisarm | GetLastDisarmed |
| OnHeartbeat / OnUserDefined D P | OnHeartbeat / OnUserDefined | GetUserDefinedEventNumber |
Defaults: usually "-". A door with a transition and empty OnClick runs nw_g0_transition. x2_door_death is used on some doors;
standard chests often have nw_o2_* treasure on OnOpen/OnDeath. Read the field before writing it.

## Trigger (.utt), encounter (.ute), store (.utm)
| Object, event | GFF field | Functions |
|---|---|---|
| Trigger OnEnter | ScriptOnEnter (palette may preset x3_tr_dismount etc.) | GetEnteringObject |
| Trigger OnExit | ScriptOnExit | GetExitingObject |
| Trigger OnHeartbeat / OnUserDefined | ScriptHeartbeat / ScriptUserDefine | GetUserDefinedEventNumber |
| Transition trigger OnClick | OnClick (empty: nw_g0_transition) | GetClickingObject, GetTransitionTarget |
| Trap OnTrapTriggered | OnTrapTriggered (nw_t1_* for standard types) | GetEnteringObject |
| Trap OnDisarm | OnDisarm | GetLastDisarmed |
| Encounter OnEnter | OnEntered | GetEnteringObject |
| Encounter OnExit | OnExit | GetExitingObject |
| Encounter OnExhausted / OnHeartbeat / OnUserDefined | OnExhausted / OnHeartbeat / OnUserDefined | |
| Store OnOpenStore | OnOpenStore | GetLastOpenedBy |
| Store OnStoreClosed | OnStoreClosed | GetLastClosedBy |

## Items have no script slots
They go through the module events. With x2_mod_def_load (it turns tag-based scripting on) and the x2 module defaults, the
script named like the item's TAG runs; test GetUserDefinedItemEventNumber() against X2_ITEM_EVENT_ACTIVATE, _EQUIP,
_UNEQUIP, _ACQUIRE, _UNACQUIRE, _ONHITCAST, _SPELLCAST_AT (include x2_inc_switches).

Also: SetEventScript(o, EVENT_SCRIPT_*, "name") changes a slot at run time.
Sources: field names read from GFF files of the game's blueprints and shipped modules; defaults from those, x2_mod_def_*
and strings in nwtoolset.exe; function rules from nwscript.nss comments. Event pairings not stated there are from
community knowledge and were not run in game.
