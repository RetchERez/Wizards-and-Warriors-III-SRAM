# Wizards & Warriors III: SRAM Save v1.0 - Final Release Audit

By RetchERezzed | December 24, 2026

**Disposition: PASS for public emulator release.** The audited BPS patches and ZIP remain unchanged from CP05N v1.0. No GitHub publication performed during this audit.

## Identity and release integrity

- Base USA NES 2.0 CRC32 `3A3E350F`; USA iNES CRC32 `4F505449`
- Base PRG CRC32 `D2562072`
- Patched ROM CRC32 `0B128424`
- Patched SHA256 `801fa32b662e0e6a818df3e767598a9a770800ac0a51ad8d82d26f36963fb1b1`
- Release ZIP SHA256 `8b49041ab155b6a40994037433a960078d6aa09d2a38a7a6334ba01a9f51115e`
- ZIP size 75,548 bytes; 44 entries; all internal checksum entries verified; two BPS files; no ROM, save files, executable, screenshot or private local path
- Both archived BPS patches reapplied independently to their specified clean bases and rebuilt from the archived source. All outputs byte-identical. Mapper 7 and original 256 KiB PRG retained. NES 2.0 declares 8 KiB PRG-NVRAM.

## Fresh release-audit tests

| Test | Result |
|---|---|
| Independently reapplied and rebuilt BPS variants | 2/2 exact |
| Native 6502 save/load cases | 45/45 |
| Input and save-guard cases | 77/77 |
| Interrupted-write prefix simulations | 2,532/2,532 |
| Native door lookup inputs | 256/256 |
| Native trial-return auxiliary cases | 12/12 |
| Actual fresh Mesen 2.1.1 collection, save, quit and reload | PASS, 50 gold |
| Actual fresh BizHawk 2.8 NesHawk collection, save, quit and independent cold boot | PASS, 50 gold |
| Game Over (debugger-assisted death, native Game Over and START reload) | PASS, 50 gold restored |
| Emulator cold-launch recovery scenarios | 10/10 |
| New save following corruption recovery and new-game bypass, independent cold reload | 2/2 exact |
| Final gate guard (all four jewels installed) | PASS, refused unsafe save; previous record unchanged |
| Native gate passage and save, then independent cold load | PASS, exact 178-byte record |
| Original gameplay timing and screen hashes | 34/34 matching |
| Final build vs earlier qualification screen and frame samples | 54/54 matching |
| Full-frame buffers sampled against unmodified ROM | 2/2 pixel-identical |

## Recovery cases exercised on the re-applied release ROM

1. Intact two-slot journal selects newest committed checkpoint
2. Corrupted newest record recovers the older valid checkpoint
3. Invalid newest commit marker recovers the older valid checkpoint
4. Two corrupted records start a new game without modifying journal slots
5. SELECT + START starts fresh without modifying existing journal slots
6. Early interrupted write retains the previous committed checkpoint
7. Mid-write interruption retains the previous committed checkpoint
8. Interruption immediately before commit retains the previous committed checkpoint
9. Completed write selects newly committed checkpoint
10. Empty SRAM starts a new game

After recovering the older slot from a corrupted journal, a new native save committed at the next sequence and cold-loaded exactly. After choosing New Game, a fresh native save committed at the next sequence while preserving the previous valid slot, then cold-loaded exactly.

## Full qualification evidence reviewed

The prior exact-CRC build passed all 231 valid entrance loads, 225 actual committed saves, and all 225 separate cold loads (six dialogue-related refusals are intentional). All nine guild hand-in records and nine assisted native guild-reward records cold-loaded exactly. The complete four-jewel passage, seven native corridor saves, assisted Malkil defeat, original time portal, ending narrative, high-score screen and title return were verified. A post-defeat throne-room checkpoint renewed the native encounter on load instead of trapping the player. Entrance evidence contains 231 distinct door IDs; the 225 eligible saves and 225 exact cold-load results have identical door-ID sets.

## Qualification limits and intentional design

All defined emulator test gates passed. This does not establish mathematical absence of defects. The endgame and guild combat qualification used controlled state staging, not a continuous unassisted playthrough. Damage to SRAM and interruptions were simulated or injected in the emulator, not tested by physically disconnecting hardware. No original-cartridge or flashcart battery-RAM configuration is qualified. Saves restore progress at the last safe entrance, not exact pixel, enemy, or frame state; unstable transitions may refuse saves. Save pauses are deliberate; normal movement and sampled gameplay timing matched the original. Recommended supported emulators are Mesen 2.1.1 and BizHawk 2.8 NesHawk. The release contains only BPS patches, documentation, source and derived QA evidence.

**Release decision: GO for public v1.0 emulator release. No code changes required following the audit.**
