# Wizards & Warriors III: SRAM Save v1.0
By RetchERezzed

Native battery-backed progress checkpoint saves for the USA NES game. Original mapper 7 and 256 KiB PRG retained, with NES 2.0 metadata declaring 8 KiB PRG-NVRAM. The patch ZIP contains no ROM, original game assets, or save data.

![Save and cold-load demonstration](media/WW3_SRAM_v1.0_Demonstration.gif)

**[Download v1.0 patch ZIP](release/Wizards_and_Warriors_III_SRAM_v1.0.zip)** | [Final release audit](RELEASE_AUDIT.md)

## What players can now do

- Save their adventure during gameplay
- Save and quit
- Completely close the emulator
- Return days later and load their progress
- Recover their last saved progress after Game Over
- Retain their gold, inventory, class ranks and other progression

### How SRAM saving works

This is a genuine in-game, persistent battery save system, not an emulator save state. The patched game writes a progression checkpoint to battery-backed SRAM (8 KiB PRG-NVRAM). A compatible emulator persists this memory to its own battery-save file on disk, so no separate save-file menu or manual file creation is required. Mesen and BizHawk were verified with cold launches. After a successful **OK** save, close the game/emulator normally (or flush Save RAM in BizHawk) so the emulator writes the battery file. Keep that file alongside or in the configured save directory for your patched ROM. Open the same patched ROM and press START at the title screen to load your last valid save.

There is one logical save slot, with two journal records for corruption recovery. The save restores progress at the last safe entrance rather than the exact player position or enemy state. To start over, use SELECT + START on the title screen. Unsafe transitions or active trials may refuse a save; wait until stable gameplay and try again. There is no autosave.

## Screenshots

| Title | Town |
| --- | --- |
| ![Title](media/01_Title_Load_New.png) | ![Town](media/02_Town_Gameplay.png) |
| ![50 gold after cold load](media/04_Cold_Load_50_Gold.png) | ![Successful save](media/05_SRAM_Save_OK.png) |

[Additional late-game screenshots](media/)

## Installation
Use the BPS patch matching your unmodified, headered USA ROM CRC32. Both variants produce the same 262160-byte patched ROM.

| Base header | Base CRC32 | Patched CRC32 |
| --- | --- | --- |
| NES 2.0 | 3A3E350F | 0B128424 |
| iNES | 4F505449 | 0B128424 |

PRG CRC32 D2562072. Target SHA256 801fa32b662e0e6a818df3e767598a9a770800ac0a51ad8d82d26f36963fb1b1.

Use Mesen 2.1.1 or BizHawk 2.8 NesHawk with NES 2.0 battery RAM support. Back up the base ROM and battery file. Earlier C6 saves are incompatible with C7. Start with a fresh battery file if you tested a pre-release build, particularly the pre-gate-bug-fix candidates.

## Controls
- START on title: load the last valid checkpoint, or start a new game if none exists
- SELECT + START on title: start fresh, keeping the prior checkpoint until the next successful save
- START during gameplay: pause
- A while paused: save and stay paused
- B while paused: save and quit via original reset flow, or remain paused when saving is refused
- START while paused: resume
- SELECT + START in stable gameplay: quick save and enter pause
- Pause footer: A SAVE B QUIT, with OK for success and NO for refusal; full 240-line display recommended
- After Game Over: START at title restores the last committed checkpoint

## Save behavior
Preserves native progression, inventory, money, health, lives, class/rank, native object state, and guild statue hand-ins. Reload starts at the last validated original entrance, not the exact pixel or enemy state. No automatic saving. Temporary dialogue, unstable transitions, active guild trials, and invalid anchors refuse saves. At the four-jewel gate, save before the last jewel is placed or after passing through the opened gate. The fully assembled gate transition is blocked to prevent a permanent softlock. A throne-room checkpoint reloads the original boss encounter, even if saved after the boss was defeated. This is deliberate checkpoint behavior, not a full savestate. The game has no post-ending chapter.

## Verified QA
- 45 native save/load cases, 77 input and guards, 2,532 interrupted write prefix simulations, 256 door lookup inputs, 12 auxiliary native cases passed
- 231/231 native entrance anchors cold-loaded exact 178-byte checkpoint payloads; 225/231 committed, with six expected active-dialogue refusals
- 225/225 actual committed entrance files independently cold-loaded exact payloads
- All nine actual hand-in checkpoints from the immediately preceding compatible C7 build cold-loaded exactly in v1.0; six native retry re-entries verified, plus three separately controlled re-entry tests on the preceding build
- 9/9 native rank awards after controlled victory-state staging on v1.0, ordinary save, then 9/9 exact independent cold reloads
- All 16 jewel combinations in both relevant regions checked; actual partial-gate cold reloads entered the passage; complete gate transition save refused; passage exact cold load
- Seven sequential native corridor saves using assisted door staging; final throne room, controlled boss defeat, native death animation and time portal, native ending narrative, high score and return to title verified
- Post-defeat throne-room record exact cold reload, with original boss available again
- Actual 50-gold pickup/save/quit/reload in Mesen 2.1.1 and BizHawk 2.8 NesHawk, including separate BizHawk cold launch
- 54 deterministic samples against CP05M, identical gameplay screen, game-frame and progression values; 16 residual stack-byte differences during boot and zero nonstack RAM differences; two gameplay pixel buffers identical
- 34/34 gameplay samples compared directly against the unmodified ROM matched screen hashes and game-frame counters
- Both BPS patches reapplied to the matching source and compared byte-for-byte to final target

## Qualification limits
Emulator-qualified v1.0. Testing used controlled rank, inventory, entrance, door, dialogue, and combat staging to cover progression. It was not one uninterrupted, unassisted playthrough. The native ending was actually displayed. Original cartridge PCB has no battery-backed PRG RAM; physical hardware and flashcart compatibility are not qualified. Interruption tests simulate writes, not physical power removal. No claim of zero possible defects outside the verified test matrix.

## Rebuild
Requires Python 3 and py65. From extracted package, with your clean ROM:
```
python WW3_CP05/tools/build_patch_variants_final.py original.nes rebuilt_patches
python WW3_CP05/tools/test_axrom_n.py
python WW3_CP05/tools/test_axrom_n_hooks.py
```
The full emulator harness requires a locally owned ROM, emulator installations, and private seed/checkpoint files; these are not distributed. Verified metrics and scripts are supplied, but raw save files are excluded. Demonstration screenshots are separate from the patch ZIP.

References: https://www.nesdev.org/wiki/INES_Mapper_007 ; https://www.nesdev.org/wiki/NES_2.0 ; https://nescartdb.com/profile/view/1215/wizards-warriors-iii ; https://github.com/TASEmulators/BizHawk ; https://gamefaqs.gamespot.com/nes/587777-wizards-and-warriors-iii-kuros-visions-of-power/faqs/15870 ; https://www.speedrun.com/wizards_and_warriors_iii_kuros_visons_of_power/forums/lkkiw

---

Unofficial fan project. Ownership, reuse and warranty: [legal notice](LEGAL.md)
