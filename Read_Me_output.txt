===============================================================================
  PANDUAN FUNGSI & OUTPUT — NeXAS Script Tool (run_gui.bat / gui.py)
  Game: D.C.4 ~Da Capo 4~ Fortunate Departures (Switch / Recomp / Emulator)
  [Bahasa Indonesia: Read_Me_output.txt | English: Read_Me_output_en.txt]
===============================================================================

Catatan Umum:
- Semua kolom lokasi (input & output) di setiap tab SUDAH terisi jalur default
  sehingga bisa langsung dipakai tanpa mengubah apa pun.
- Anda bebas mengetik langsung atau menekan tombol "Folder...", "File...", "Dir",
  "CSV...", atau "Out..." untuk mengarahkannya ke folder/file kustom.
- Fitur "Folder Output Tambahan (Salin Ekstra)" (di Tab 1, 2, 3, 4, 5):
  Kosongkan bila hanya ingin output di folder utama/default. Bila diisi satu
  atau beberapa folder (pisah dengan ';' atau klik Tambah... / '+'), setiap
  selesai Extract / Export / Build / Apply, file hasilnya tetap disimpan di
  default DAN otomatis disalin ke folder-folder tambahan tersebut sekaligus.
  (Untuk file patch romfs, akan diletakkan di <folder_ekstra>/romfs/... atau
  langsung <folder_ekstra>/... bila nama foldernya sudah "romfs".)


-------------------------------------------------------------------------------
TAB 1: Extract (.binu8 -> .json)
-------------------------------------------------------------------------------
Tujuan: Mengekstrak teks dialog/monolog dari skrip biner .binu8 ke file .json.

Pengaturan Lokasi:
- Folder Script (.binu8) / File Input : default romfs/Script (bisa file tunggal
  atau seluruh folder).
- Folder Output (.json)              : default romfs/Json_New.

Tombol & Output:
- Gas Extract! (.binu8 -> JSON)
  Output: file .json per skrip (melewati __global.binu8) berisi array
  {"message": "..."} atau {"name": "...", "message": "..."}.


-------------------------------------------------------------------------------
TAB 2: Insert (.json -> .binu8)
-------------------------------------------------------------------------------
Tujuan: Memasukkan kembali terjemahan .json ke skrip biner .binu8 baru.

Pengaturan Lokasi:
- Folder Asli (.binu8) Base           : default romfs/Script (WAJIB file asli).
- Folder JSON Terjemahan (Input)      : default romfs/Json_New.
- Folder Output (.binu8 Mod)          : default romfs/Script_Mod.
- Panjang WordWrap                    : default 56 (pilihan cepat: 56 / 52 / 0).

Tombol & Output:
- Gas Insert! (JSON -> .binu8)
  Output:
  1. File .binu8 termodifikasi di Folder Output (default: romfs/Script_Mod).
  2. Otomatis menyalin romfs/Custom Config/system.datu8 (font Latin) ke
     <parent Folder Output>/Config/system.datu8 bila file tersedia.


-------------------------------------------------------------------------------
TAB 3: UI Translation
-------------------------------------------------------------------------------
Tujuan: Ekstrak dan bangun ulang terjemahan UI Config (.datu8), layout (.spm),
gambar teks UI (.png), serta pesan ExeFS (main).

Pengaturan Lokasi (default -> bisa diubah manual):
- Folder romfs Sumber Asli     : default romfs (dibaca dari subfolder /System
                                 dan /Config).
- Folder Patch Tujuan          : default DC4FD_Indo_Patch.
- Folder Output Extract/Audit  : default scratch.
- Folder Export PNG (work)     : default png_work (file diekspor ke /src).
- CSV Terjemahan Config/SPM    : pilih satu atau beberapa file .csv.
- Folder PNG Hasil Edit        : default png_work/edited.
- ExeFS Sumber main / Dump     : default scratch/exefs_dump (bisa Dir atau File).
- ExeFS CSV                    : default scratch/exefs_messages.csv.
- ExeFS Output Folder          : default scratch/exefs_patch.

Fungsi Tiap Tombol & Outputnya:
1. Extract UI (SPM+Config -> CSV)
   Membaca <romfs Sumber>/System/*.spm dan <romfs Sumber>/Config/*.datu8.
   Output di <Folder Output Extract/Audit>:
   - ui_strings_spm.csv     (daftar teks UI dari .spm)
   - ui_strings_config.csv  (daftar teks dari .datu8 per file/baris/kolom)

2. Audit PNG (kandidat teks JP)
   Memindai <romfs Sumber>/System/*.png berdasarkan heuristik nama file UI.
   Output di <Folder Output Extract/Audit>:
   - png_text_audit.csv
   - png_text_audit.html    (galeri preview gambar untuk dicek di browser)

3. Export PNG (ke folder work/src)
   Menyalin kandidat PNG dari <romfs Sumber>/System ke <Folder Export PNG>/src
   dan membuat BACA_SAYA.txt sebagai panduan edit di Photoshop/GIMP/Aseprite.

4. Apply Config (CSV -> .datu8)
   Menerapkan kolom indonesian_translation dari CSV terpilih ke file .datu8 asli
   di <romfs Sumber>/Config.
   Output: <Folder Patch Tujuan>/romfs/Config/*.datu8

5. Apply SPM (CSV -> .spm)
   Menerapkan terjemahan teks di CSV terpilih ke file .spm asli di
   <romfs Sumber>/System.
   Output: <Folder Patch Tujuan>/romfs/System/*.spm

6. Pack PNG (edited -> patch)
   Memvalidasi dimensi & mengonversi format warna PNG dari <Folder PNG Hasil Edit>
   agar persis cocok dengan header IHDR aslinya.
   Output: <Folder Patch Tujuan>/romfs/System/*.png

7. Scan ExeFS (pesan info)
   Mendekompresi NSO main (bila terkompresi) dan mencari offset string dari
   ExeFS CSV di Execution Log (tanpa memodifikasi file main).

8. Discover ExeFS (isi CSV otomatis)
   Memindai string pesan Jepang baru di dump main lalu menambahkannya (dengan
   terjemahan kosong) ke ExeFS CSV, serta menulis panduan
   exefs_messages_BACA_SAYA.txt di folder CSV tersebut.

9. ExeFS Apply (CSV -> main)
   Mem-patch string dengan panjang byte aman (dipad spasi) ke NSO main tak
   terkompresi (build_id tetap dipertahankan).
   Output: <ExeFS Output Folder>/main + otomatis disalin ke
   %APPDATA%\eden\exefs\010081E0161B2000\main bila folder Eden ada.


-------------------------------------------------------------------------------
TAB 4: Scenario & Notifikasi
-------------------------------------------------------------------------------
Tujuan: Mengelola 4 bagian notifikasi & judul yang sebelumnya terpisah:
  - Judul Scenario di Scenario Mode (System/replaytitle.png + replaytitle.spm)
  - Judul Musik / BGM Mode (System/bgmname + playbgmname + bgmtitle .png/.spm)
  - Notifikasi error merah & info hijau dari skrip sistem (.binu8)
  - Notifikasi hijau pojok kiri bawah & error sistem dari ExeFS (main)

Pengaturan Lokasi (default -> bisa diubah manual):
- Folder romfs Sumber Asli     : default romfs.
- Folder Patch Tujuan          : default DC4FD_Indo_Patch.
- Checkbox & Path Sinkronisasi (bisa diubah manual ke bahasa/emulator lain):
  * SwitchRECOMP               : default ...\SwitchRECOMP\...\languages\indo
                                 (bisa diarahkan ke eng/jap/lainnya via Dir;
                                 untuk ExeFS main otomatis update main_sha256
                                 di package.ini).
  * Eden RomFS                 : default %APPDATA%\eden\load\010081E0161B2000\
                                 romfs\romfs
  * Eden ExeFS                 : default %APPDATA%\eden\exefs\010081E0161B2000
  * Salinan Ekstra (;)         : opsional, salin hasil ke folder tambahan lain.
- CSV Judul Scenario           : default scratch/scenario_titles.csv.
- CSV Judul BGM Mode           : default scratch/bgm_titles.csv.
- CSV Notif Sistem (.binu8)    : default scratch/system_notifications.csv.
- Output Folder Script_Mod     : default romfs/Script_Mod.
- ExeFS Sumber / CSV / Output  : default scratch/exefs_dump,
                                 scratch/exefs_messages.csv,
                                 scratch/exefs_patch.

Catatan Paket Bahasa SwitchRECOMP:
- Bila ingin menyimpan CSV editan di paket bahasa SwitchRECOMP (indo/eng/jap),
  taruh di subfolder: languages\<kode>\translations\source\*.csv
  (jangan ditaruh di dalam *\romfs\, karena *\romfs\ dipindai sebagai runtime).

Fungsi Tiap Tombol & Outputnya:
1. Extract Judul -> CSV
   Mengekstrak ke-216 judul scenario dari event.datu8 + replaytitle.spm (mengisi
   otomatis terjemahan yang sudah ada tanpa menimpa editan CSV sebelumnya).
   Output: <CSV Judul Scenario>

2. Build PNG & SPM
   Merender ulang semua teks judul (teks hitam solid dengan garis tepi putih 2px
   sesuai gaya asli) ke kanvas 1199x16097 RGBA dengan penyesuaian ukuran font
   otomatis + memperbarui koordinat & kotak tengah di replaytitle.spm.
   Output:
   - png_work/edited/replaytitle.png
   - scratch/scenario_title_out/replaytitle.png & replaytitle.spm (staging)
   - <Folder Patch Tujuan>/romfs/System/replaytitle.png & replaytitle.spm
   - (+ SwitchRECOMP / Eden bila dicentang)

3. Extract BGM -> CSV & Build BGM PNG+SPM
   - Extract BGM -> CSV mengekspor ke-38 lagu Music Mode dari bgm.datu8 +
     musicmode.datu8 ke scratch/bgm_titles.csv (terisi otomatis bila sudah
     ada di bgm.datu8 terjemahan).
   - Build BGM PNG+SPM merender ulang semua 38 judul lagu sesuai warna aslinya:
     * bgmname.png & playbgmname.png (+ .spm): teks PUTIH solid dengan garis
       tepi BIRU (#548BFE) 2px untuk bar biru & bar aktif merah muda.
     * bgmtitle.png (+ .spm): teks BIRU TUA / INDIGO (#2519C0) rata kiri untuk
       kotak putih pemutar musik di bagian bawah.
     Output: png_work/edited/, scratch/bgm_title_out/, <Patch>/romfs/System/,
     (+ SwitchRECOMP Pemutar Musik / Eden / Salinan Ekstra bila aktif).

4. Extract Notif -> CSV
   Mengekstrak string dari 5 skrip sistem non-cerita (replaymode.binu8,
   eventmode.binu8, title.binu8, system.binu8, k_system - kopi-.binu8) dengan
   label kategori (Notif Merah / Notif Hijau / Menu Sistem).
   Output: <CSV Notif Sistem>

4. Apply -> .binu8
   Mengembalikan editan CSV ke 5 file skrip sistem tanpa menyentuh naskah cerita
   (4fd_*.binu8).
   Output:
   - <Output Folder Script_Mod>/<file>.binu8
   - <Folder Patch Tujuan>/romfs/Script/<file>.binu8
   - (+ SwitchRECOMP / Eden bila dicentang)

5. Extract/Scan ExeFS
   Menjalankan discover pesan info/error baru ke <ExeFS CSV> + membuat panduan
   exefs_messages_BACA_SAYA.txt di folder yang sama.

6. Apply ExeFS -> main
   Mem-patch main ke <ExeFS Output Folder>/main (+ menyalin ke Eden dan
   SwitchRECOMP languages/indo/exefs/main bila dicentang).

7. Buka CSV
   Membuka langsung file CSV yang dipilih memakai aplikasi default Windows
   (Excel/Notepad/editor CSV).

8. Gabungkan Semua -> Build Patch Utuh!
   Memindahkan tampilan langsung ke Tab "Build Patch Lengkap".


-------------------------------------------------------------------------------
TAB 5: Build Patch Lengkap
-------------------------------------------------------------------------------
Tujuan: Menggabungkan seluruh komponen terjemahan menjadi satu folder patch utuh
(+ opsi ZIP distribusi & pasang otomatis ke emulator Eden).

Pengaturan Lokasi (default -> bisa diubah manual):
- Folder Patch Output          : default DC4FD_Indo_Patch.
- Folder Script Mod (.binu8)   : default romfs/Script_Mod.
- Checkbox Komponen            : script, ui-config, ui-spm, ui-png, video, exefs.
- CSV Config Terjemahan        : default scratch/ui_strings_config_id.csv (bila
                                 ada, selain itu scratch/ui_strings_config.csv).
- CSV SPM Terjemahan           : default scratch/ui_strings_spm_id.csv (bila
                                 ada, selain itu scratch/ui_strings_spm.csv).
- Folder PNG Hasil Edit        : default png_work/edited.
- Video Lirik OP               : kosong = auto-detect romfs_mod/Movie/4fd_op.mp4
                                 atau romfs/Movie/4fd_op.mp4.
- ExeFS file main / dump       : default scratch/exefs_dump.
- ExeFS CSV pesan info         : default scratch/exefs_messages.csv.
- ExeFS Output Folder main     : default scratch/exefs_patch.
- Folder Pasang Emulator Kustom: opsional override --install (kosong = default
                                 %APPDATA%\eden\load\010081E0161B2000\D.C.4
                                 Fortunate Departures Patch\romfs).
- Folder Output Tambahan (;)   : opsional, menyalin salinan lengkap romfs hasil
                                 build ke satu atau beberapa folder ekstra.

Opsi Pasca-Build:
- Buat paket ZIP rilis         : menjalankan build_release_packages.py &
                                 membuat DC4FD_Translation_Patch.zip (berisi
                                 romfs saja; file ExeFS main TIDAK ikut ZIP).
- Pasang otomatis ke Eden      : menyalin patch romfs ke
                                 %APPDATA%\eden\load\010081E0161B2000\D.C.4
                                 Fortunate Departures Patch\romfs dan main ke
                                 %APPDATA%\eden\exefs\010081E0161B2000\main.

Tombol & Output:
- Gas Build Patch Lengkap!
  Output utama di <Folder Patch Output>/romfs/:
  - Script/*.binu8          (naskah cerita & notifikasi sistem)
  - Config/system.datu8     (font kustom) + *.datu8 hasil UI Config
  - System/*.spm            (layout UI) + replaytitle.spm (bila ada di staging)
  - System/*.png            (tekstur UI & replaytitle.png hasil edit)
  - Movie/4fd_op.mp4        (video lirik OP bila tersedia)
  - <ExeFS Output>/main     (NSO main ter-patch)
===============================================================================
