===============================================================================
  FUNCTION & OUTPUT GUIDE — NeXAS Script Tool (run_gui.bat / gui.py)
  Game: D.C.4 ~Da Capo 4~ Fortunate Departures (Switch / Recomp / Emulator)
  [Indonesian: Read_Me_output.txt | English: Read_Me_output_en.txt]
===============================================================================

General Notes:
- Every input and output path field in each tab is PRE-FILLED with its default
  location, so you can run it right away without changing anything.
- You can freely edit paths manually or click "Folder...", "File...", "Dir",
  "CSV...", or "Out..." to point to custom folders/files.
- "Additional Output Folders (Extra Copy)" (available on Tabs 1, 2, 3, 4, 5):
  Leave empty if you only want outputs saved to the main/default path. If you
  specify one or more folders (separated by ';' or via Tambah... / '+'), every
  Extract / Export / Build / Apply run saves to the default destination AND
  automatically mirrors the generated files to those extra folders at once.
  (For romfs patch outputs, files are written under <extra_dir>/romfs/... or
  directly under <extra_dir>/... if the folder itself is already named "romfs".)


-------------------------------------------------------------------------------
TAB 1: Extract (.binu8 -> .json)
-------------------------------------------------------------------------------
Purpose: Extract dialogue/monologue lines from binary .binu8 scripts to .json.

Path Settings:
- Input Script Folder (.binu8) / File : defaults to romfs/Script (supports a
  single .binu8 file or an entire folder).
- Output Folder (.json)               : defaults to romfs/Json_New.
- Extra Output Folders (;)            : optional extra copy destinations.

Button & Output:
- Gas Extract! (.binu8 -> JSON)
  Output: one .json file per script (skipping __global.binu8) containing an
  array of {"message": "..."} or {"name": "...", "message": "..."}.


-------------------------------------------------------------------------------
TAB 2: Insert (.json -> .binu8)
-------------------------------------------------------------------------------
Purpose: Re-inject translated .json lines back into binary .binu8 scripts.

Path Settings:
- Base Original Folder (.binu8)       : defaults to romfs/Script (MUST be the
  original unmodified .binu8 scripts).
- Translated JSON Folder (Input)      : defaults to romfs/Json_New.
- Output Folder (.binu8 Mod)          : defaults to romfs/Script_Mod.
- Extra Output Folders (;)            : optional extra copy destinations.
- WordWrap Length                     : defaults to 56 (presets: 56 / 52 / 0).

Button & Output:
- Gas Insert! (JSON -> .binu8)
  Output:
  1. Modified .binu8 files in Output Folder (default: romfs/Script_Mod).
  2. Automatically copies romfs/Custom Config/system.datu8 (Latin font config)
     to <parent of Output Folder>/Config/system.datu8 when available.


-------------------------------------------------------------------------------
TAB 3: UI Translation
-------------------------------------------------------------------------------
Purpose: Extract and rebuild UI Config (.datu8), UI layout (.spm), UI text
textures (.png), and internal ExeFS (main) messages.

Path Settings (default -> customizable manually):
- Source romfs Folder          : defaults to romfs (reads /System & /Config).
- Target Patch Folder          : defaults to DC4FD_Indo_Patch.
- Extract/Audit Output Folder  : defaults to scratch.
- PNG Export Work Folder       : defaults to png_work (exports into /src).
- Config/SPM Translation CSV   : pick one or multiple .csv files.
- Edited PNG Folder            : defaults to png_work/edited.
- ExeFS Source main / Dump Dir : defaults to scratch/exefs_dump (Dir or File).
- ExeFS CSV                    : defaults to scratch/exefs_messages.csv.
- ExeFS Output Folder          : defaults to scratch/exefs_patch.
- Extra Output Folders (;)     : optional extra copies of outputs.

Button Functions & Outputs:
1. Extract UI (SPM+Config -> CSV)
   Reads <Source romfs>/System/*.spm and <Source romfs>/Config/*.datu8.
   Output in <Extract/Audit Output Folder>:
   - ui_strings_spm.csv     (unique UI strings from .spm files)
   - ui_strings_config.csv  (strings from .datu8 per file/row/column)

2. Audit PNG (JP text candidates)
   Scans <Source romfs>/System/*.png using UI filename heuristics.
   Output in <Extract/Audit Output Folder>:
   - png_text_audit.csv
   - png_text_audit.html    (visual review gallery viewable in a browser)

3. Export PNG (to work/src)
   Copies candidate PNGs from <Source romfs>/System to <PNG Export Work>/src
   and generates BACA_SAYA.txt editing instructions for Photoshop/GIMP/Aseprite.

4. Apply Config (CSV -> .datu8)
   Applies the indonesian_translation column from selected CSVs onto original
   .datu8 files in <Source romfs>/Config.
   Output: <Target Patch Folder>/romfs/Config/*.datu8

5. Apply SPM (CSV -> .spm)
   Applies CSV translations onto original .spm files in <Source romfs>/System.
   Output: <Target Patch Folder>/romfs/System/*.spm

6. Pack PNG (edited -> patch)
   Validates dimensions & converts PNG color formats from <Edited PNG Folder>
   to match original IHDR headers automatically.
   Output: <Target Patch Folder>/romfs/System/*.png

7. Scan ExeFS (info messages)
   Decompresses NSO main (if compressed) and logs matching CSV offsets in the
   Execution Log without modifying the binary.

8. Discover ExeFS (auto-fill CSV)
   Scans the main dump for new Japanese message strings and appends them (with
   blank translation) to the ExeFS CSV, plus writes exefs_messages_BACA_SAYA.txt
   in the CSV folder.

9. ExeFS Apply (CSV -> main)
   Patches strings within safe byte limits (space-padded) into an uncompressed
   NSO main while preserving the original build_id.
   Output: <ExeFS Output Folder>/main + auto-copied to
   %APPDATA%\eden\exefs\010081E0161B2000\main if Eden is present.


-------------------------------------------------------------------------------
TAB 4: Scenario & Notifikasi (Scenario Titles & Notifications)
-------------------------------------------------------------------------------
Purpose: Manage 4 notification/title sources in one place:
  - Scenario Mode titles (System/replaytitle.png + replaytitle.spm)
  - Music / BGM Mode titles (System/bgmname + playbgmname + bgmtitle .png/.spm)
  - Red error notifications & green info toasts in system scripts (.binu8)
  - Bottom-left green toasts & system errors in ExeFS (main)

Path Settings (default -> customizable manually):
- Source romfs Folder          : defaults to romfs.
- Target Patch Folder          : defaults to DC4FD_Indo_Patch.
- Sync Checkboxes & Paths (editable for other languages or emulators):
  * SwitchRECOMP               : defaults to ...\SwitchRECOMP\...\languages\indo
                                 (can be pointed to eng/jap/others via Dir;
                                 ExeFS sync also updates main_sha256 in
                                 package.ini).
  * Eden RomFS                 : defaults to %APPDATA%\eden\load\
                                 010081E0161B2000\romfs\romfs
  * Eden ExeFS                 : defaults to %APPDATA%\eden\exefs\
                                 010081E0161B2000
  * Extra Copies (;)           : optional extra mirror folders.
- Scenario Titles CSV          : defaults to scratch/scenario_titles.csv.
- Music / BGM Titles CSV       : defaults to scratch/bgm_titles.csv.
- System Notifications CSV     : defaults to scratch/system_notifications.csv.
- Script_Mod Output Folder     : defaults to romfs/Script_Mod.
- ExeFS Source / CSV / Output  : defaults to scratch/exefs_dump,
                                 scratch/exefs_messages.csv,
                                 scratch/exefs_patch.

SwitchRECOMP Language Package Note:
- When storing editable CSVs inside a SwitchRECOMP language package
  (indo/eng/jap), place them in: languages\<code\>\translations\source\*.csv
  (do NOT place CSVs inside *\romfs\, because *\romfs\ is scanned as runtime).

Button Functions & Outputs:
1. Extract Judul -> CSV
   Extracts all 216 scenario titles from event.datu8 + replaytitle.spm
   (auto-filling existing event translations without overwriting prior manual
   CSV edits).
   Output: <Scenario Titles CSV>

2. Build PNG & SPM
   Re-renders all titles as solid black text with a 2px white outline (matching
   the original style) on a 1199x16097 RGBA canvas (auto-shrinking font size if
   needed to fit the pink banner) and updates sprite bounding boxes/UV rects in
   replaytitle.spm.
   Output:
   - png_work/edited/replaytitle.png
   - scratch/scenario_title_out/replaytitle.png & replaytitle.spm (staging)
   - <Target Patch Folder>/romfs/System/replaytitle.png & replaytitle.spm
   - (+ SwitchRECOMP / Eden / Extra Copies if enabled)

3. Extract BGM -> CSV & Build BGM PNG+SPM
   - Extract BGM -> CSV exports all 38 Music Mode tracks from bgm.datu8 +
     musicmode.datu8 into scratch/bgm_titles.csv (auto-filled when bgm.datu8
     translations already exist).
   - Build BGM PNG+SPM renders all 38 track titles using original game colors:
     * bgmname.png & playbgmname.png (+ .spm): solid WHITE text with a 2px
       BLUE outline (#548BFE) for the blue list bars and pink active bar.
     * bgmtitle.png (+ .spm): left-aligned DARK INDIGO text (#2519C0) for the
       bottom white player bar.
     Outputs: png_work/edited/, scratch/bgm_title_out/, <Patch>/romfs/System/,
     (+ SwitchRECOMP Pemutar Musik / Eden / Extra Copies if enabled).

4. Extract Notif -> CSV
   Extracts strings from the 5 non-story system scripts (replaymode.binu8,
   eventmode.binu8, title.binu8, system.binu8, k_system - kopi-.binu8) with
   category labels (Red Error / Green Bottom-Left Toast / System Menu).
   Output: <System Notifications CSV>

4. Apply -> .binu8
   Writes CSV edits back into those 5 system scripts without touching any story
   scenario scripts (4fd_*.binu8).
   Output:
   - <Script_Mod Output Folder>/<file>.binu8
   - <Target Patch Folder>/romfs/Script/<file>.binu8
   - (+ SwitchRECOMP / Eden / Extra Copies if enabled)

5. Extract/Scan ExeFS
   Discovers new info/error strings into <ExeFS CSV> and writes
   exefs_messages_BACA_SAYA.txt in the same folder.

6. Apply ExeFS -> main
   Patches main to <ExeFS Output Folder>/main (+ copies to Eden, SwitchRECOMP
   exefs/main with package.ini sha256 update, and Extra Copies if enabled).

7. Buka CSV
   Opens the chosen CSV directly with Windows' default application.

8. Gabungkan Semua -> Build Patch Utuh!
   Switches straight to the "Build Patch Lengkap" tab.


-------------------------------------------------------------------------------
TAB 5: Build Patch Lengkap (Full Patch Builder)
-------------------------------------------------------------------------------
Purpose: Combine all translated components into one unified LayeredFS patch
folder (+ optional release ZIP archives & emulator auto-install).

Path Settings (default -> customizable manually):
- Output Patch Folder          : defaults to DC4FD_Indo_Patch.
- Script Mod Folder (.binu8)   : defaults to romfs/Script_Mod.
- Component Checkboxes         : script, ui-config, ui-spm, ui-png, video, exefs.
- Config Translation CSV       : defaults to scratch/ui_strings_config_id.csv
                                 (or scratch/ui_strings_config.csv).
- SPM Translation CSV          : defaults to scratch/ui_strings_spm_id.csv
                                 (or scratch/ui_strings_spm.csv).
- Edited PNG Folder            : defaults to png_work/edited.
- OP Lyrics Video              : blank = auto-detects romfs_mod/Movie/4fd_op.mp4
                                 or romfs/Movie/4fd_op.mp4.
- ExeFS main / dump            : defaults to scratch/exefs_dump.
- ExeFS Messages CSV           : defaults to scratch/exefs_messages.csv.
- ExeFS Output main Folder     : defaults to scratch/exefs_patch.
- Custom Emulator Install Dir  : optional --install override (blank = default
                                 %APPDATA%\eden\load\010081E0161B2000\D.C.4
                                 Fortunate Departures Patch\romfs).
- Extra Output Folders (;)     : optional extra destinations to mirror romfs.

Post-Build Options:
- Create Release ZIPs          : runs build_release_packages.py & creates
                                 DC4FD_Translation_Patch.zip (romfs only; ExeFS
                                 main is NEVER bundled into release ZIPs).
- Auto-Install to Emulator     : copies romfs patch to Eden (or custom dir) and
                                 patched main to %APPDATA%\eden\exefs\...\main.

Button & Output:
- Gas Build Patch Lengkap!
  Main outputs in <Output Patch Folder>/romfs/:
  - Script/*.binu8          (story scripts & system notifications)
  - Config/system.datu8     (custom font) + translated *.datu8 configs
  - System/*.spm            (UI layouts) + replaytitle.spm (if staged)
  - System/*.png            (UI textures & edited replaytitle.png)
  - Movie/4fd_op.mp4        (subtitled OP video if present)
  - <ExeFS Output>/main     (patched NSO main executable)
===============================================================================
