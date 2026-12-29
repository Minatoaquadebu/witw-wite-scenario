# WITW+WITE · 1943 campaign for War in the East 2

[简体中文](README.md) · [Scenario-only download (v0.9.69.4)](https://github.com/Minatoaquadebu/witw-wite-scenario/releases/tag/v0.9.69.4) · [Runtime patch download (v0.9.67.6)](https://github.com/Minatoaquadebu/witw-wite-scenario/releases/tag/v0.9.67.6)

The campaign opens on 3 July 1943, with the German offensive at Kursk and the Allied landings in Sicily ahead. One player commands the Axis. The other commands the Soviet and Western Allied forces on the same map. The campaign runs for up to 106 turns into July 1945. Human control of both sides is recommended. Western Allied AI operations and full-campaign balance still need testing.

This is an unofficial continuation of **yyuegu’s WITW+WITE v0.9** for *Gary Grigsby’s War in the East 2*. Both editions were developed for WiTE2 **1.05.02**. [Original scenario discussion](https://forums.matrixgames.com/viewtopic.php?t=407304)

## Choose an edition

- **Scenario-only · v0.9.69.4.** Choose this for a campaign you can run directly from the game. Western Allied units use the scenario’s Soviet-side nationality settings. The Allies share their truck pool and receive trained pilot replacements at 250% of the base rate. [Installation](#install-the-scenario-only-edition)
- **Runtime patch · v0.9.67.6.** Choose this for Western units with their own nationalities and headquarters, separate Soviet and Western truck pools, and one additional Allied assault HQ slot. The Allied trained-pilot replacement rate is 100%. A controller runs alongside the game and keeps the truck records needed to resume a save. [Installation and play](#install-the-runtime-patch)

## Western Allied ground morale in v0.9.69.4

Western Allied ground units start with at least the morale recovery target of their counterparts in the runtime patch at standard difficulty in July 1943. Examples include 70 for US infantry, 80 for British infantry, 85 for Canadian infantry, 75 for US airborne units and 85 for British airborne units. Units already above their target keep their higher morale. Ground element experience is preserved.

The standard and Allied Symbols scenarios each raise morale for 671 records, including ground headquarters, engineers, railway units and scheduled reinforcements. This is a one-time adjustment for new campaigns. Subsequent morale changes follow the scenario-only rules, so morale can fall below these values after replacements. Existing saves retain their own morale values.

## Administrative points

The Axis receives 55 AP per turn. The Soviets and Western Allies share 45 AP per turn. The Axis starts with 50 AP and the Allies with 32.

## Shipping and earlier fixes

Lake Ladoga starts with **5 Soviet troop ships and 20 cargo ships** available, matching the stock 1943 campaign. The Mediterranean and Atlantic draw from each side’s **Baltic** shipping pool. A ship shown there counts once across those waters. The Ladoga update changes only the two opening stock figures in Soviet account 12. Start a new campaign to use the updated scenario data. An existing save carries its own fleet balances.

Both downloads include the earlier Eastern Front corrections to German and Soviet tables of organization and equipment (TOEs), maximum TOE settings, starting personnel, equipment and vehicles. The Soviet 21st and 23rd Rifle Corps each use the combined starting strength of their three corresponding stock divisions. Both editions also include the coastal sea-area corrections for the Operation Husky beaches and the change that returns US and British amphibious HQ ships to the fleet pool. The Ladoga adjustment was checked against the scenario files. The earlier in-game landing and shipping tests are recorded separately. [Coastal test records](data/v0.9.69/README.md)

## Install the scenario-only edition

1. Download **WITW-WITE-v0.9.69.4.zip** under **Assets** on the scenario-only release page and extract it.
2. Copy the `.scn` file **and its matching `.txt`** from `Dat/Scen/` in the ZIP to `Dat/Scen/` in your WiTE2 installation. The game displays the English text when you select the scenario.
3. Start WiTE2, open **Pick Scenario** and select **WITW+WITE v0.9.69**. The shorter version number is the name used in the game.

## Install the runtime patch

1. On Windows, install WiTE2 **1.05.02**, 64-bit Python and NumPy. The tested versions were Python 3.11.5 and NumPy 1.24.3. Capstone is included. Run Python and the game with the same Windows privileges. The controller checks the game executable’s SHA-256 against `b1a81ff9e195c15518d867dcec48c8c07b319af294966640b174b9569e00ba61`.
2. Download **WITW-WITE-v0.9.67.6-Patch.zip** under **Assets** on the patch release page. Extract it and merge its `Dat` and `Mods` folders into the game installation.
3. Start the game and leave it at the main menu. Run `Mods/WITW-WITE-v0.9.67/Runtime/Start.cmd` from the game installation. Choose **1** for a new campaign and keep the console open.
4. In **Pick Scenario**, select **000 WITW+WITE v0.9.67 Patch**. Keep the default campaign folder name. Before issuing orders or ending the air phase, save the opening as `a.sav`. Wait for **AP external city ledger ACTIVE** before playing. Seeing `effective: false` at the main menu is normal.
5. After each Allied logistics phase, wait for **External repair claims settled** and then **ACTIVE** for the next turn. To quit, save while the controller is idle and exit the game.

### Truck pools and shared supplies

Soviet units draw trucks from the Soviet pool. US, British and other Western Allied units share the Western pool. The controller tracks the issuing side through depot transfers and repairs, so a repaired vehicle can return to the side that supplied it. Older vehicles whose origin is unknown follow the game’s shared-pool rules. Allied shipping, central fuel, supplies, ammunition, training fuel and industrial raw materials are shared. Manpower, aircraft, pilots and ground equipment still follow the game’s nationality and compatibility rules. The Allied side has four assault HQ slots in 1943 and five in 1944–45.

### Resume or transfer a patch campaign

For a normal restart, open the game to the main menu, run the launcher, choose **2**, and enter a paired checkpoint filename such as `Settled AP 002.sav`. Then load that **same file** in the game and wait for **ACTIVE**. Prefer a `Settled AP NNN.sav` checkpoint. A manual save works only if the controller has already paired it with its truck records. To recover an untouched opening, choose **1** and load the existing `a.sav`. If the console closed unexpectedly during play, exit and restart the game before loading a paired checkpoint.

To move a campaign to another computer or send it to another player, finish saving, let the controller pair the checkpoint, exit the game and copy **both complete folders** from the game installation.

- `Dat/Save/000 WITW+WITE v0.9.67 Patch/` contains the campaign saves and their companion JSON files. For Allied Symbols, use the campaign folder ending in `Patch AS`.
- `Mods/WITW-WITE-v0.9.67/Runtime/results/` contains the external truck records. Include all subfolders.

The recipient needs the same game and patch versions. Back up any existing campaign and results folders first, then restore the matching pair under their original names. Mixing records from different campaigns can prevent the controller from accepting the save. Cross-computer handoffs and PBEM play still await an end-to-end game test.

## Optional Allied Symbols

Both downloads include an alternate scenario with green Western Allied unit symbols. Install the main edition first. Back up the 12 matching textures in `Dat/Art/Units/`, then merge `Optional/Allied-Symbols/Dat/` into the game’s `Dat/` folder. This installs the artwork and the scenario that uses it.

- **Scenario-only:** select **WITW+WITE v0.9.69 Allied Symbols**.
- **Runtime patch:** from the launcher’s `Runtime` folder, run `Start.cmd --symbols` for new and resumed games. Select **000 WITW+WITE v0.9.67 Patch AS** and keep that default campaign folder name.

The smallest map zoom omits these branch symbols. To return to the standard artwork, restore your backed-up textures and use the standard scenario.
