"""
scenario_title_tool.py — Extract & build Judul Scenario (replaytitle.png + .spm)
dan Notifikasi Sistem .binu8 (notifikasi error merah & info hijau pojok kiri bawah).

Dirancang agar terjemahan dapat diekspor ke CSV, diedit manual oleh penerjemah,
lalu dibangun ulang menjadi aset patch utuh (LayeredFS / SwitchRECOMP / Eden).
"""
import csv
import hashlib
import os
import re
import shutil
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE))
import nexas_tool  # noqa: E402
import ui_translation_tool as uit  # noqa: E402

TID = '010081E0161B2000'
SPM_MAGIC = b'SPM VER-2.02\x00'

DEFAULT_SCENARIO_CSV = BASE / 'scratch' / 'scenario_titles.csv'
DEFAULT_BGM_CSV = BASE / 'scratch' / 'bgm_titles.csv'
DEFAULT_SYSNOTIF_CSV = BASE / 'scratch' / 'system_notifications.csv'
DEFAULT_SYS_SCRIPTS = (
    'replaymode.binu8',
    'eventmode.binu8',
    'title.binu8',
    'system.binu8',
    'k_system - kopi-.binu8',
)

FONT_CANDIDATES = (
    r'C:\Windows\Fonts\YuGothB.ttc',
    r'C:\Windows\Fonts\meiryob.ttc',
    r'C:\Windows\Fonts\segoeuib.ttf',
    r'C:\Windows\Fonts\arialbd.ttf',
)


def default_switchrecomp_indo() -> Path | None:
    appdata = Path(os.environ.get('APPDATA', ''))
    p = appdata / 'eden' / 'load' / TID / 'SwitchRECOMP' / 'DC4FDSwitch' / 'DC4FD_data' / 'languages' / 'indo'
    return p if p.is_dir() else None


def default_eden_romfs() -> Path:
    appdata = Path(os.environ.get('APPDATA', ''))
    return appdata / 'eden' / 'load' / TID / 'romfs' / 'romfs'


def default_eden_exefs() -> Path:
    appdata = Path(os.environ.get('APPDATA', ''))
    return appdata / 'eden' / 'exefs' / TID


def parse_extra_dirs(extra) -> list[Path]:
    """Parse daftar folder ekstra dari string berpemisah ';' atau list/tuple."""
    if not extra:
        return []
    items = extra.split(';') if isinstance(extra, str) else list(extra)
    out: list[Path] = []
    seen = set()
    for raw in items:
        s = str(raw).strip()
        if not s:
            continue
        p = Path(s)
        key = os.path.normcase(os.path.abspath(s))
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


def mirror_patch_file(src_file: Path, rel_inside_romfs: str | Path, extra_dirs, log=print) -> list[str]:
    """Salin file hasil patch (relatif terhadap folder romfs/) ke setiap folder ekstra."""
    copied = []
    rel = Path(rel_inside_romfs)
    for d in parse_extra_dirs(extra_dirs):
        base = d if d.name.lower() == 'romfs' else (d / 'romfs')
        dst = base / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_file, dst)
        copied.append(str(dst))
        log(f'     [Ekstra] -> {dst}')
    return copied


def mirror_plain_file(src_file: Path, rel_path: str | Path | None, extra_dirs, log=print) -> list[str]:
    """Salin file langsung (CSV/JSON/PNG/main) ke setiap folder ekstra."""
    copied = []
    rel = Path(rel_path) if rel_path else Path(src_file.name)
    for d in parse_extra_dirs(extra_dirs):
        dst = d / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_file, dst)
        copied.append(str(dst))
        log(f'     [Ekstra] -> {dst}')
    return copied


def find_font_path(custom_font: str | None = None) -> str:
    if custom_font and os.path.isfile(custom_font):
        return custom_font
    for cand in FONT_CANDIDATES:
        if os.path.isfile(cand):
            return cand
    raise FileNotFoundError('Tidak ditemukan file font TTF/TTC yang valid.')


# =====================================================================
# 1. SPM VER-2.02 Parser / Builder (khusus struktur replaytitle.spm)
# =====================================================================
def parse_spm_pages(data: bytes) -> dict:
    """Parse halaman & ekor biner SPM VER-2.02 secara generik & lossless."""
    if not data.startswith(SPM_MAGIC):
        raise ValueError('Format .spm tidak dikenali (bukan SPM VER-2.02).')
    num_pages, = struct.unpack_from('<i', data, len(SPM_MAGIC))
    off = len(SPM_MAGIC) + 4
    pages = []
    for _ in range(num_pages):
        nchips, pw, ph, l, t, r, b = struct.unpack_from('<7i', data, off)
        mid16 = data[off + 28:off + 44]
        flag = data[off + 44]
        off += 45
        chips = []
        for _c in range(nchips):
            pre28 = struct.unpack_from('<7i', data, off)
            sx1, sy1, sx2, sy2 = struct.unpack_from('<4i', data, off + 28)
            post13 = data[off + 44:off + 57]
            chips.append({
                'pre28': list(pre28),
                'sx1': sx1, 'sy1': sy1, 'sx2': sx2, 'sy2': sy2,
                'post13': post13,
            })
            off += 57
        pages.append({
            'nchips': nchips,
            'pw': pw, 'ph': ph,
            'l': l, 't': t, 'r': r, 'b': b,
            'mid16': mid16,
            'flag': flag,
            'chips': chips,
        })
    return {'pages': pages, 'tail_raw': data[off:]}


def parse_replaytitle_spm(data: bytes) -> dict:
    """Parse replaytitle.spm secara lossless (termasuk peta frame_pages)."""
    parsed = parse_spm_pages(data)
    tail_raw = parsed['tail_raw']
    tex_count, = struct.unpack_from('<i', tail_raw, 0)
    toff = 4
    for _ in range(tex_count):
        nul = tail_raw.index(b'\x00', toff)
        toff = nul + 1
    _num_anims, num_frames = struct.unpack_from('<2i', tail_raw, toff)
    foff = toff + 8
    parsed['frame_pages'] = [
        struct.unpack_from('<i', tail_raw, foff + fi * 21 + 17)[0]
        for fi in range(num_frames)
    ]
    return parsed


def build_replaytitle_spm(parsed: dict) -> bytes:
    """Bangun ulang bytes replaytitle.spm dari dict hasil parse."""
    out = [SPM_MAGIC, struct.pack('<i', len(parsed['pages']))]
    for pg in parsed['pages']:
        out.append(struct.pack(
            '<7i',
            pg['nchips'], pg['pw'], pg['ph'],
            pg['l'], pg['t'], pg['r'], pg['b'],
        ))
        out.append(pg['mid16'])
        out.append(bytes([pg['flag']]))
        for ch in pg['chips']:
            out.append(struct.pack('<7i', *ch['pre28']))
            out.append(struct.pack('<4i', ch['sx1'], ch['sy1'], ch['sx2'], ch['sy2']))
            out.append(ch['post13'])
    out.append(parsed['tail_raw'])
    return b''.join(out)


def _load_existing_csv_map(csv_path: Path, key_col: str, val_col: str) -> dict:
    existing = {}
    if csv_path.is_file():
        with open(csv_path, 'r', encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                k = (r.get(key_col) or '').strip()
                v = (r.get(val_col) or '').strip()
                if k and v:
                    existing[k] = v
    return existing


def _load_event_translations() -> dict[int, str]:
    """Ambil terjemahan judul scenario yang sudah ada dari event.datu8 patch / CSV terjemahan."""
    out: dict[int, str] = {}
    patch_ev = BASE / 'DC4FD_Indo_Patch' / 'romfs' / 'Config' / 'event.datu8'
    orig_ev = BASE / 'romfs' / 'Config' / 'event.datu8'
    if patch_ev.is_file() and orig_ev.is_file():
        _, orig_rows = uit.datu8_parse(orig_ev.read_bytes())
        _, mod_rows = uit.datu8_parse(patch_ev.read_bytes())
        for idx, (ro, rm) in enumerate(zip(orig_rows, mod_rows)):
            jp = uit.split_string_bytes(ro[1])[0].decode('utf-8', 'replace')
            tr = uit.split_string_bytes(rm[1])[0].decode('utf-8', 'replace')
            if tr and tr != jp:
                out[idx] = tr

    csv_fallback = BASE / 'scratch' / 'translated' / 'ui_strings_config.csv'
    if csv_fallback.is_file():
        with open(csv_fallback, 'r', encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                if (r.get('file') or '').strip() != 'event.datu8':
                    continue
                tr = (r.get('indonesian_translation') or '').strip()
                if tr:
                    ri = int(r['row_index'])
                    out.setdefault(ri, tr)
    return out


# =====================================================================
# 2. Extract & Build Judul Scenario (replaytitle.png + replaytitle.spm)
# =====================================================================
def extract_scenario_titles_csv(
    csv_out: str | Path = DEFAULT_SCENARIO_CSV,
    preserve_existing: bool = True,
    romfs_dir: str | Path | None = None,
    log=print,
) -> Path:
    """Ekstrak semua 216 slot judul scenario ke CSV agar siap diterjemahkan/diedit manual."""
    csv_path = Path(csv_out)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    src_romfs = Path(romfs_dir) if romfs_dir else (BASE / 'romfs')

    orig_ev = src_romfs / 'Config' / 'event.datu8'
    orig_spm = src_romfs / 'System' / 'replaytitle.spm'
    if not orig_ev.is_file() or not orig_spm.is_file():
        raise FileNotFoundError(f'{orig_ev} atau {orig_spm} tidak ditemukan.')

    _, erows = uit.datu8_parse(orig_ev.read_bytes())
    ev_nonempty = []
    for ev_idx, row in enumerate(erows):
        title = uit.split_string_bytes(row[1])[0].decode('utf-8', 'replace')
        script = uit.split_string_bytes(row[4])[0].decode('utf-8', 'replace')
        if title:
            ev_nonempty.append((ev_idx, title, script))

    spm = parse_replaytitle_spm(orig_spm.read_bytes())
    existing = _load_existing_csv_map(csv_path, 'slot_idx', 'indonesian_translation') if preserve_existing else {}
    known_tr = _load_event_translations()

    rows_out = []
    for slot_idx, (ev_idx, jp_title, script) in enumerate(ev_nonempty):
        pg_idx = spm['frame_pages'][slot_idx]
        pg = spm['pages'][pg_idx]
        tr = existing.get(str(slot_idx)) or known_tr.get(ev_idx, '')
        rows_out.append({
            'slot_idx': str(slot_idx),
            'spm_page': str(pg_idx),
            'event_row': str(ev_idx),
            'script': script,
            'spm_w': str(pg['pw']),
            'spm_h': str(pg['ph']),
            'japanese_title': jp_title,
            'indonesian_translation': tr,
        })

    fields = [
        'slot_idx', 'spm_page', 'event_row', 'script',
        'spm_w', 'spm_h', 'japanese_title', 'indonesian_translation',
    ]
    with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows_out)

    filled = sum(1 for r in rows_out if r['indonesian_translation'].strip())
    log(f'[OK] Extract Judul Scenario: {len(rows_out)} judul diekspor ({filled} sudah terisi) -> {csv_path}')
    return csv_path


def _measure_and_pick_font(draw: ImageDraw.ImageDraw, text: str, font_path: str, max_width: int, stroke_width: int = 2):
    """Cari ukuran font terbesar (34 -> 18) yang lebarnya <= max_width."""
    for size in range(34, 17, -1):
        font = ImageFont.truetype(font_path, size)
        bbox = draw.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        if w <= max_width or size == 18:
            return font, bbox, w, h
    raise RuntimeError('Unreachable')


def build_scenario_titles(
    csv_path: str | Path = DEFAULT_SCENARIO_CSV,
    out_patch: str | Path = BASE / 'DC4FD_Indo_Patch',
    romfs_dir: str | Path | None = None,
    font_path: str | None = None,
    max_width: int = 980,
    sync_switchrecomp: bool = False,
    switchrecomp_dir: str | Path | None = None,
    sync_eden: bool = False,
    eden_romfs_dir: str | Path | None = None,
    png_edited_dir: str | Path | None = None,
    extra_dirs=None,
    log=print,
) -> dict:
    """Render semua judul scenario dari CSV ke replaytitle.png & replaytitle.spm."""
    csv_p = Path(csv_path)
    if not csv_p.is_file():
        raise FileNotFoundError(f'CSV judul scenario tidak ditemukan: {csv_p}')
    src_romfs = Path(romfs_dir) if romfs_dir else (BASE / 'romfs')

    orig_png = src_romfs / 'System' / 'replaytitle.png'
    orig_spm = src_romfs / 'System' / 'replaytitle.spm'
    if not orig_png.is_file() or not orig_spm.is_file():
        raise FileNotFoundError(f'File asli {orig_png} atau {orig_spm} tidak ditemukan.')

    font_file = find_font_path(font_path)
    spm = parse_replaytitle_spm(orig_spm.read_bytes())

    with Image.open(orig_png) as src_im:
        canvas_w, canvas_h = src_im.size

    # Kanvas transparan baru, menjaga dimensi asli 1199 x 16097 px
    canvas = Image.new('RGBA', (canvas_w, canvas_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    with open(csv_p, 'r', encoding='utf-8-sig', newline='') as f:
        csv_rows = list(csv.DictReader(f))

    translated_count = 0
    for r in csv_rows:
        slot_idx = int(r['slot_idx'])
        pg_idx = spm['frame_pages'][slot_idx]
        pg = spm['pages'][pg_idx]
        if pg['nchips'] == 0 or not pg['chips']:
            continue

        jp = (r.get('japanese_title') or '').strip()
        tr = (r.get('indonesian_translation') or '').strip()
        text = tr if tr else jp
        if tr:
            translated_count += 1

        chip = pg['chips'][0]
        orig_sy1, orig_sy2 = chip['sy1'], chip['sy2']
        slot_cy = (orig_sy1 + orig_sy2) // 2
        orig_sx1 = chip['sx1']

        stroke_w = 2
        font, bbox, tw, th = _measure_and_pick_font(draw, text, font_file, max_width=max_width, stroke_width=stroke_w)
        # Render ke kanvas sementara ukuran longgar lalu crop alpha-bbox tepat seperti sprite asli
        tmp_w = min(canvas_w - 10, max(tw + 40, 64))
        tmp_h = 68
        tmp = Image.new('RGBA', (tmp_w, tmp_h), (0, 0, 0, 0))
        tdraw = ImageDraw.Draw(tmp)
        # Gaya asli replaytitle.png: teks hitam solid (0,0,0,255) dengan outline putih (255,255,255,255) 2px
        tdraw.text(
            (10 - bbox[0], 10 - bbox[1]),
            text,
            font=font,
            fill=(0, 0, 0, 255),
            stroke_width=stroke_w,
            stroke_fill=(255, 255, 255, 255),
        )
        tbbox = tmp.getbbox()
        if tbbox is None:
            continue
        glyph_im = tmp.crop(tbbox)
        pw, ph = glyph_im.size

        # Pastikan y tetap di dalam strip vertikal slot (-/+ aman dari tetangga yang berjarak 70 px)
        sx1 = min(orig_sx1, max(4, canvas_w - pw - 4))
        sy1 = max(0, slot_cy - (ph // 2))
        sx2 = sx1 + pw
        sy2 = sy1 + ph
        canvas.alpha_composite(glyph_im, (sx1, sy1))

        # Perbarui metrik rata tengah & UV di SPM VER-2.02
        left = -(pw // 2)
        right = left + pw
        top = -(ph // 2)
        bottom = top + ph
        pg['pw'], pg['ph'] = pw, ph
        pg['l'], pg['t'], pg['r'], pg['b'] = left, top, right, bottom
        chip['pre28'][1:7] = [left, top, right, bottom, pw, ph]
        chip['sx1'], chip['sy1'], chip['sx2'], chip['sy2'] = sx1, sy1, sx2, sy2

    spm_bytes = build_replaytitle_spm(spm)

    # Tulis ke png_edited_dir (default png_work/edited/replaytitle.png) + out_patch/romfs/System/
    png_edited = (Path(png_edited_dir) if png_edited_dir else (BASE / 'png_work' / 'edited')) / 'replaytitle.png'
    png_edited.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(png_edited, format='PNG')

    # Simpan juga copy staging replaytitle.spm di scratch/scenario_title_out agar build_full_patch bisa mengambilnya
    stage_dir = BASE / 'scratch' / 'scenario_title_out'
    stage_dir.mkdir(parents=True, exist_ok=True)
    canvas.save(stage_dir / 'replaytitle.png', format='PNG')
    (stage_dir / 'replaytitle.spm').write_bytes(spm_bytes)

    targets_copied = []
    patch_sys = Path(out_patch) / 'romfs' / 'System'
    patch_sys.mkdir(parents=True, exist_ok=True)
    shutil.copy2(stage_dir / 'replaytitle.png', patch_sys / 'replaytitle.png')
    (patch_sys / 'replaytitle.spm').write_bytes(spm_bytes)
    targets_copied.append(str(patch_sys))

    if sync_switchrecomp:
        sr_dir = Path(switchrecomp_dir) if (switchrecomp_dir and str(switchrecomp_dir).strip()) else default_switchrecomp_indo()
        if sr_dir and sr_dir.is_dir():
            ek_dir = sr_dir / 'assets' / 'romfs' / 'System' / 'Menu' / 'Ekstra dan Galeri'
            sr_sys = ek_dir if ek_dir.is_dir() else (sr_dir / 'assets' / 'romfs' / 'System')
            sr_sys.mkdir(parents=True, exist_ok=True)
            shutil.copy2(stage_dir / 'replaytitle.png', sr_sys / 'replaytitle.png')
            (sr_sys / 'replaytitle.spm').write_bytes(spm_bytes)
            targets_copied.append(str(sr_sys))

    if sync_eden:
        ed_root = Path(eden_romfs_dir) if (eden_romfs_dir and str(eden_romfs_dir).strip()) else default_eden_romfs()
        eden_sys = ed_root / 'System'
        if ed_root.parent.is_dir() or (eden_romfs_dir and str(eden_romfs_dir).strip()):
            eden_sys.mkdir(parents=True, exist_ok=True)
            shutil.copy2(stage_dir / 'replaytitle.png', eden_sys / 'replaytitle.png')
            (eden_sys / 'replaytitle.spm').write_bytes(spm_bytes)
            targets_copied.append(str(eden_sys))

    targets_copied.extend(mirror_patch_file(stage_dir / 'replaytitle.png', Path('System') / 'replaytitle.png', extra_dirs, log=lambda *a: None))
    targets_copied.extend(mirror_patch_file(stage_dir / 'replaytitle.spm', Path('System') / 'replaytitle.spm', extra_dirs, log=lambda *a: None))

    log(f'[OK] Build Judul Scenario: {translated_count}/{len(csv_rows)} judul di-render ({Path(font_file).name})')
    for t in targets_copied:
        log(f'     -> {t}')
    return {
        'png': str(patch_sys / 'replaytitle.png'),
        'spm': str(patch_sys / 'replaytitle.spm'),
        'translated': translated_count,
        'total': len(csv_rows),
        'targets': targets_copied,
    }


# =====================================================================
# 3. Extract & Apply Notifikasi Sistem .binu8 (Error Merah & Info Hijau)
# =====================================================================
def _classify_sys_string(jp: str) -> str:
    if any(k in jp for k in ('使用できません', 'セーブできません', 'エラー', '失敗')):
        return 'Notif Merah (Error)'
    if '最初に戻りました' in jp:
        return 'Notif Hijau (Pojok Kiri Bawah)'
    return 'Menu / Pesan Sistem'


def extract_system_notifications_csv(
    csv_out: str | Path = DEFAULT_SYSNOTIF_CSV,
    preserve_existing: bool = True,
    romfs_dir: str | Path | None = None,
    log=print,
) -> Path:
    """Ekstrak string notifikasi error merah, info hijau, & menu dari skrip sistem .binu8."""
    csv_path = Path(csv_out)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    src_romfs = Path(romfs_dir) if romfs_dir else (BASE / 'romfs')

    existing = {}
    if preserve_existing and csv_path.is_file():
        with open(csv_path, 'r', encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                k = ((r.get('file') or '').strip(), (r.get('str_idx') or '').strip())
                v = (r.get('indonesian_translation') or '').strip()
                if k[0] and k[1] and v:
                    existing[k] = v

    rows_out = []
    for fn in DEFAULT_SYS_SCRIPTS:
        orig_p = src_romfs / 'Script' / fn
        if not orig_p.is_file():
            continue
        parsed_orig = nexas_tool.parse_binu8(str(orig_p))
        mod_strings = None
        for cand in (src_romfs / 'Script_Mod' / fn, BASE / 'DC4FD_Indo_Patch' / 'romfs' / 'Script' / fn):
            if cand.is_file():
                mod_strings = nexas_tool.parse_binu8(str(cand))['strings']
                break

        for idx, s in enumerate(parsed_orig['strings']):
            if nexas_tool.is_asset_or_system_string(s):
                continue
            # Lewati identifier window internal (Win-xxx_...)
            if s.startswith('Win-') or not re.search(r'[\u3040-\u30ff\u4e00-\u9fff]', s):
                continue
            curr_mod = mod_strings[idx] if (mod_strings and idx < len(mod_strings)) else ''
            if curr_mod == s:
                curr_mod = ''
            tr = existing.get((fn, str(idx))) or curr_mod
            rows_out.append({
                'file': fn,
                'str_idx': str(idx),
                'category': _classify_sys_string(s),
                'japanese_text': s,
                'indonesian_translation': tr,
            })

    fields = ['file', 'str_idx', 'category', 'japanese_text', 'indonesian_translation']
    with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows_out)

    log(f'[OK] Extract Notif Sistem: {len(rows_out)} string dari {len(DEFAULT_SYS_SCRIPTS)} skrip -> {csv_path}')
    return csv_path


def apply_system_notifications_csv(
    csv_path: str | Path = DEFAULT_SYSNOTIF_CSV,
    out_patch: str | Path = BASE / 'DC4FD_Indo_Patch',
    romfs_dir: str | Path | None = None,
    script_mod_dir: str | Path | None = None,
    sync_switchrecomp: bool = False,
    switchrecomp_dir: str | Path | None = None,
    sync_eden: bool = False,
    eden_romfs_dir: str | Path | None = None,
    extra_dirs=None,
    log=print,
) -> dict:
    """Terapkan CSV notifikasi sistem langsung ke Script_Mod & folder patch tanpa menyentuh naskah cerita."""
    csv_p = Path(csv_path)
    if not csv_p.is_file():
        raise FileNotFoundError(f'CSV notifikasi sistem tidak ditemukan: {csv_p}')
    src_romfs = Path(romfs_dir) if romfs_dir else (BASE / 'romfs')
    dst_script_mod = Path(script_mod_dir) if script_mod_dir else (src_romfs / 'Script_Mod')

    edits_by_file: dict[str, dict[int, str]] = {}
    with open(csv_p, 'r', encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            fn = (r.get('file') or '').strip()
            tr = (r.get('indonesian_translation') or '').strip()
            if not fn or not tr:
                continue
            edits_by_file.setdefault(fn, {})[int(r['str_idx'])] = tr

    updated_files = []
    for fn, edits in sorted(edits_by_file.items()):
        orig_p = src_romfs / 'Script' / fn
        if not orig_p.is_file():
            log(f'[LEWATI] {fn} tidak ditemukan di {src_romfs / "Script"}')
            continue

        parsed = nexas_tool.parse_binu8(str(orig_p))
        new_strings = list(parsed['strings'])
        applied = 0
        for sidx, tr in edits.items():
            if 0 <= sidx < len(new_strings):
                new_strings[sidx] = tr
                applied += 1

        mod_p = dst_script_mod / fn
        mod_p.parent.mkdir(parents=True, exist_ok=True)
        with open(mod_p, 'wb') as out_f:
            out_f.write(parsed['header_prefix'])
            out_f.write(struct.pack('<L', len(new_strings)))
            for s in new_strings:
                sb = s.encode('utf-8')
                out_f.write(struct.pack('<L', len(sb) + 1))
                out_f.write(sb)
                out_f.write(b'\x00')
            out_f.write(parsed['footer_bytes'])

        patch_scr = Path(out_patch) / 'romfs' / 'Script' / fn
        patch_scr.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(mod_p, patch_scr)

        if sync_switchrecomp:
            sr_dir = Path(switchrecomp_dir) if (switchrecomp_dir and str(switchrecomp_dir).strip()) else default_switchrecomp_indo()
            if sr_dir and sr_dir.is_dir():
                sr_scr = sr_dir / 'translations' / 'romfs' / 'Script' / fn
                sr_scr.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(mod_p, sr_scr)

        if sync_eden:
            ed_root = Path(eden_romfs_dir) if (eden_romfs_dir and str(eden_romfs_dir).strip()) else default_eden_romfs()
            eden_scr = ed_root / 'Script' / fn
            if ed_root.parent.is_dir() or (eden_romfs_dir and str(eden_romfs_dir).strip()):
                eden_scr.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(mod_p, eden_scr)

        mirror_patch_file(mod_p, Path('Script') / fn, extra_dirs, log=log)

        updated_files.append((fn, applied))
        log(f'[OK] {fn}: {applied} string diterapkan -> Script_Mod & {Path(out_patch).name}')

    return {'files': updated_files, 'count': len(updated_files)}


# =====================================================================
# 4. Helper sinkronisasi ExeFS ke SwitchRECOMP & Eden
# =====================================================================
def sync_exefs_outputs(
    patched_main: str | Path,
    sync_switchrecomp: bool = False,
    switchrecomp_dir: str | Path | None = None,
    sync_eden: bool = False,
    eden_exefs_dir: str | Path | None = None,
    extra_dirs=None,
    log=print,
) -> list[str]:
    src = Path(patched_main)
    if not src.is_file():
        return []
    copied = []
    if sync_eden:
        appdata = Path(os.environ.get('APPDATA', ''))
        targets = []
        if eden_exefs_dir and str(eden_exefs_dir).strip():
            targets.append(Path(eden_exefs_dir) / 'main')
        elif (appdata / 'eden').is_dir():
            targets.append(appdata / 'eden' / 'exefs' / TID / 'main')
            targets.append(appdata / 'eden' / 'load' / TID / 'exefs' / 'exefs' / 'main')
        for dst in targets:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            copied.append(str(dst))
            log(f'[OK] ExeFS disalin ke Eden: {dst}')

    if sync_switchrecomp:
        sr_dir = Path(switchrecomp_dir) if (switchrecomp_dir and str(switchrecomp_dir).strip()) else default_switchrecomp_indo()
        if sr_dir and sr_dir.is_dir():
            sr_main = sr_dir / 'exefs' / 'main'
            sr_main.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, sr_main)
            sha = hashlib.sha256(src.read_bytes()).hexdigest()
            pkg_ini = sr_dir / 'package.ini'
            if pkg_ini.is_file():
                txt = pkg_ini.read_text(encoding='utf-8')
                if 'main_sha256=' in txt:
                    txt = re.sub(r'main_sha256=[0-9a-fA-F]+', f'main_sha256={sha}', txt)
                    pkg_ini.write_text(txt, encoding='utf-8')
            copied.append(str(sr_main))
            log(f'[OK] ExeFS disalin ke SwitchRECOMP ({sr_dir.name}, sha256={sha[:12]}...): {sr_main}')

    copied.extend(mirror_plain_file(src, 'main', extra_dirs, log=log))
    return copied


# =====================================================================
# 5. Extract & Build Judul Music Mode (bgmname + playbgmname + bgmtitle)
# =====================================================================
def _bgm_spm_slots(parsed_spm: dict, pitch: int, y_limit: int, skip_size: tuple[int, int]):
    """Ambil ke-38 slot aktif yang terurut menurut pita vertikal (sy1 // pitch)."""
    found = []
    for pi, pg in enumerate(parsed_spm['pages']):
        if pg['nchips'] == 0 or not pg['chips']:
            continue
        ch = pg['chips'][-1]
        tex_idx = ch['pre28'][0]
        if tex_idx != 0 or ch['sy1'] >= y_limit:
            continue
        if (pg['pw'], pg['ph']) == skip_size:
            continue
        found.append((ch['sy1'] // pitch, pi))
    found.sort()
    return found


def _load_bgm_translations() -> dict[int, str]:
    out: dict[int, str] = {}
    patch_bgm = BASE / 'DC4FD_Indo_Patch' / 'romfs' / 'Config' / 'bgm.datu8'
    orig_bgm = BASE / 'romfs' / 'Config' / 'bgm.datu8'
    if patch_bgm.is_file() and orig_bgm.is_file():
        _, orig_rows = uit.datu8_parse(orig_bgm.read_bytes())
        _, mod_rows = uit.datu8_parse(patch_bgm.read_bytes())
        for idx, (ro, rm) in enumerate(zip(orig_rows, mod_rows)):
            jp = uit.split_string_bytes(ro[1])[0].decode('utf-8', 'replace')
            tr = uit.split_string_bytes(rm[1])[0].decode('utf-8', 'replace')
            if tr and tr != jp:
                out[idx] = tr

    csv_fallback = BASE / 'scratch' / 'translated' / 'ui_strings_config.csv'
    if csv_fallback.is_file():
        with open(csv_fallback, 'r', encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                if (r.get('file') or '').strip() != 'bgm.datu8':
                    continue
                tr = (r.get('indonesian_translation') or '').strip()
                if tr:
                    out.setdefault(int(r['row_index']), tr)
    return out


def extract_bgm_titles_csv(
    csv_out: str | Path = DEFAULT_BGM_CSV,
    preserve_existing: bool = True,
    romfs_dir: str | Path | None = None,
    log=print,
) -> Path:
    """Ekstrak semua 38 judul lagu Music Mode ke CSV agar bisa diedit & ditest warnanya."""
    csv_path = Path(csv_out)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    src_romfs = Path(romfs_dir) if romfs_dir else (BASE / 'romfs')

    bgm_p = src_romfs / 'Config' / 'bgm.datu8'
    mm_p = src_romfs / 'Config' / 'musicmode.datu8'
    bn_spm_p = src_romfs / 'System' / 'bgmname.spm'
    pb_spm_p = src_romfs / 'System' / 'playbgmname.spm'
    bt_spm_p = src_romfs / 'System' / 'bgmtitle.spm'
    for p in (bgm_p, mm_p, bn_spm_p, pb_spm_p, bt_spm_p):
        if not p.is_file():
            raise FileNotFoundError(f'File Music Mode tidak ditemukan: {p}')

    _, brows = uit.datu8_parse(bgm_p.read_bytes())
    _, mrows = uit.datu8_parse(mm_p.read_bytes())
    mm_indices = [struct.unpack_from('<i', r[1])[0] for r in mrows]

    bn_slots = _bgm_spm_slots(parse_spm_pages(bn_spm_p.read_bytes()), 100, 3850, (600, 60))
    pb_slots = _bgm_spm_slots(parse_spm_pages(pb_spm_p.read_bytes()), 100, 3850, (600, 60))
    bt_slots = _bgm_spm_slots(parse_spm_pages(bt_spm_p.read_bytes()), 40, 1530, (375, 44))
    if not (len(mm_indices) == len(bn_slots) == len(pb_slots) == len(bt_slots)):
        raise ValueError(
            f'Jumlah slot Music Mode tidak cocok: mm={len(mm_indices)} '
            f'bn={len(bn_slots)} pb={len(pb_slots)} bt={len(bt_slots)}'
        )

    existing = _load_existing_csv_map(csv_path, 'slot_idx', 'indonesian_translation') if preserve_existing else {}
    known_tr = _load_bgm_translations()

    rows_out = []
    for slot_idx, bi in enumerate(mm_indices):
        bgm_id = uit.split_string_bytes(brows[bi][0])[0].decode('utf-8', 'replace')
        jp = uit.split_string_bytes(brows[bi][1])[0].decode('utf-8', 'replace')
        tr = existing.get(str(slot_idx)) or known_tr.get(bi) or jp
        rows_out.append({
            'slot_idx': str(slot_idx),
            'bgm_row': str(bi),
            'bgm_id': bgm_id,
            'bn_page': str(bn_slots[slot_idx][1]),
            'pb_page': str(pb_slots[slot_idx][1]),
            'bt_page': str(bt_slots[slot_idx][1]),
            'japanese_title': jp,
            'indonesian_translation': tr,
        })

    fields = [
        'slot_idx', 'bgm_row', 'bgm_id', 'bn_page', 'pb_page',
        'bt_page', 'japanese_title', 'indonesian_translation',
    ]
    with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows_out)

    log(f'[OK] Extract Judul BGM Mode: {len(rows_out)} lagu diekspor -> {csv_path}')
    return csv_path


def _render_glyph(text: str, font_file: str, start_size: int, min_size: int, max_width: int,
                  fill: tuple, stroke_width: int = 0, stroke_fill: tuple | None = None):
    dummy = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    ddraw = ImageDraw.Draw(dummy)
    chosen_font, chosen_bbox, chosen_w = None, None, 0
    for sz in range(start_size, min_size - 1, -1):
        font = ImageFont.truetype(font_file, sz)
        bbox = ddraw.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
        w = bbox[2] - bbox[0]
        chosen_font, chosen_bbox, chosen_w = font, bbox, w
        if w <= max_width or sz == min_size:
            break
    tmp = Image.new('RGBA', (max(chosen_w + 40, 64), 84), (0, 0, 0, 0))
    tdraw = ImageDraw.Draw(tmp)
    tdraw.text(
        (10 - chosen_bbox[0], 10 - chosen_bbox[1]),
        text,
        font=chosen_font,
        fill=fill,
        stroke_width=stroke_width,
        stroke_fill=stroke_fill,
    )
    tb = tmp.getbbox()
    return tmp.crop(tb) if tb else tmp.crop((0, 0, 1, 1))


def build_bgm_titles(
    csv_path: str | Path = DEFAULT_BGM_CSV,
    out_patch: str | Path = BASE / 'DC4FD_Indo_Patch',
    romfs_dir: str | Path | None = None,
    font_path: str | None = None,
    sync_switchrecomp: bool = False,
    switchrecomp_dir: str | Path | None = None,
    sync_eden: bool = False,
    eden_romfs_dir: str | Path | None = None,
    png_edited_dir: str | Path | None = None,
    extra_dirs=None,
    log=print,
) -> dict:
    """Render semua 38 judul lagu Music Mode sesuai warna font asli (kotak biru & kotak putih)."""
    csv_p = Path(csv_path)
    if not csv_p.is_file():
        raise FileNotFoundError(f'CSV judul BGM tidak ditemukan: {csv_p}')
    src_romfs = Path(romfs_dir) if romfs_dir else (BASE / 'romfs')
    sys_dir = src_romfs / 'System'
    font_file = find_font_path(font_path)

    bn_spm = parse_spm_pages((sys_dir / 'bgmname.spm').read_bytes())
    pb_spm = parse_spm_pages((sys_dir / 'playbgmname.spm').read_bytes())
    bt_spm = parse_spm_pages((sys_dir / 'bgmtitle.spm').read_bytes())

    bn_slots = _bgm_spm_slots(bn_spm, 100, 3850, (600, 60))
    pb_slots = _bgm_spm_slots(pb_spm, 100, 3850, (600, 60))
    bt_slots = _bgm_spm_slots(bt_spm, 40, 1530, (375, 44))

    # Mulai dari kanvas asli lalu bersihkan area 38 pita lagu (bar merah bawah di playbgmname.png tetap utuh!)
    with Image.open(sys_dir / 'bgmname.png') as im:
        bn_canvas = im.convert('RGBA')
    with Image.open(sys_dir / 'playbgmname.png') as im:
        pb_canvas = im.convert('RGBA')
    with Image.open(sys_dir / 'bgmtitle.png') as im:
        bt_canvas = im.convert('RGBA')

    clear_big = Image.new('RGBA', (1440, 3850), (0, 0, 0, 0))
    bn_canvas.paste(clear_big, (0, 0))
    pb_canvas.paste(clear_big, (0, 0))
    bt_canvas.paste(Image.new('RGBA', (375, 1530), (0, 0, 0, 0)), (0, 0))

    with open(csv_p, 'r', encoding='utf-8-sig', newline='') as f:
        csv_rows = list(csv.DictReader(f))

    count = 0
    for r in csv_rows:
        slot_idx = int(r['slot_idx'])
        band = bn_slots[slot_idx][0]
        bn_pg_i = bn_slots[slot_idx][1]
        pb_pg_i = pb_slots[slot_idx][1]
        bt_pg_i = bt_slots[slot_idx][1]

        jp = (r.get('japanese_title') or '').strip()
        tr = (r.get('indonesian_translation') or '').strip()
        text = tr if tr else jp
        if text:
            count += 1

        # 1) Kotak biru & bar aktif merah: teks PUTIH (255,255,255,255) + outline BIRU (84,139,254,255) 2px
        g_big = _render_glyph(
            text, font_file, start_size=34, min_size=18, max_width=1140,
            fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(84, 139, 254, 255),
        )
        bw, bh = g_big.size
        bx1 = max(20, (1440 - bw) // 2)
        by1 = max(0, band * 100 + 62 - (bh // 2))
        bx2, by2 = bx1 + bw, by1 + bh
        bn_canvas.alpha_composite(g_big, (bx1, by1))
        pb_canvas.alpha_composite(g_big, (bx1, by1))

        bl, bt_v = -(bw // 2), -(bh // 2)
        br, bb = bl + bw, bt_v + bh

        pg_bn = bn_spm['pages'][bn_pg_i]
        pg_bn['pw'], pg_bn['ph'] = bw, bh
        pg_bn['l'], pg_bn['t'], pg_bn['r'], pg_bn['b'] = bl, bt_v, br, bb
        pg_bn['chips'][0]['pre28'][1:7] = [bl, bt_v, br, bb, bw, bh]
        pg_bn['chips'][0]['sx1'], pg_bn['chips'][0]['sy1'], pg_bn['chips'][0]['sx2'], pg_bn['chips'][0]['sy2'] = bx1, by1, bx2, by2

        pg_pb = pb_spm['pages'][pb_pg_i]
        if len(pg_pb['chips']) >= 2:
            ch_txt = pg_pb['chips'][1]
            ch_txt['pre28'][1:7] = [bl, bt_v, br, bb, bw, bh]
            ch_txt['sx1'], ch_txt['sy1'], ch_txt['sx2'], ch_txt['sy2'] = bx1, by1, bx2, by2

        # 2) Kotak putih bawah (bgmtitle): teks BIRU TUA / INDIGO (37,25,192,255), rata KIRI di kotak putih
        g_sm = _render_glyph(
            text, font_file, start_size=19, min_size=11, max_width=345,
            fill=(37, 25, 192, 255), stroke_width=0,
        )
        sw, sh = g_sm.size
        sx1 = max(6, (375 - sw) // 2)
        sy1 = max(0, band * 40 + 27 - (sh // 2))
        sx2, sy2 = sx1 + sw, sy1 + sh
        bt_canvas.alpha_composite(g_sm, (sx1, sy1))

        st_v = -(sh // 2)
        sb_v = st_v + sh
        pg_bt = bt_spm['pages'][bt_pg_i]
        pg_bt['pw'], pg_bt['ph'] = sw, sh
        pg_bt['l'], pg_bt['t'], pg_bt['r'], pg_bt['b'] = 0, st_v, sw, sb_v
        pg_bt['chips'][0]['pre28'][1:7] = [0, st_v, sw, sb_v, sw, sh]
        pg_bt['chips'][0]['sx1'], pg_bt['chips'][0]['sy1'], pg_bt['chips'][0]['sx2'], pg_bt['chips'][0]['sy2'] = sx1, sy1, sx2, sy2

    bn_spm_b = build_replaytitle_spm(bn_spm)
    pb_spm_b = build_replaytitle_spm(pb_spm)
    bt_spm_b = build_replaytitle_spm(bt_spm)

    png_ed = Path(png_edited_dir) if png_edited_dir else (BASE / 'png_work' / 'edited')
    png_ed.mkdir(parents=True, exist_ok=True)
    bn_canvas.save(png_ed / 'bgmname.png', format='PNG')
    pb_canvas.save(png_ed / 'playbgmname.png', format='PNG')
    bt_canvas.save(png_ed / 'bgmtitle.png', format='PNG')

    stage = BASE / 'scratch' / 'bgm_title_out'
    stage.mkdir(parents=True, exist_ok=True)
    bn_canvas.save(stage / 'bgmname.png', format='PNG')
    pb_canvas.save(stage / 'playbgmname.png', format='PNG')
    bt_canvas.save(stage / 'bgmtitle.png', format='PNG')
    (stage / 'bgmname.spm').write_bytes(bn_spm_b)
    (stage / 'playbgmname.spm').write_bytes(pb_spm_b)
    (stage / 'bgmtitle.spm').write_bytes(bt_spm_b)

    out_files = [
        'bgmname.png', 'bgmname.spm',
        'playbgmname.png', 'playbgmname.spm',
        'bgmtitle.png', 'bgmtitle.spm',
    ]
    targets = []

    def _copy_all(dst_dir: Path):
        dst_dir.mkdir(parents=True, exist_ok=True)
        for fn in out_files:
            shutil.copy2(stage / fn, dst_dir / fn)
        targets.append(str(dst_dir))

    _copy_all(Path(out_patch) / 'romfs' / 'System')

    if sync_switchrecomp:
        sr_dir = Path(switchrecomp_dir) if (switchrecomp_dir and str(switchrecomp_dir).strip()) else default_switchrecomp_indo()
        if sr_dir and sr_dir.is_dir():
            pm_dir = sr_dir / 'assets' / 'romfs' / 'System' / 'Menu' / 'Pemutar Musik'
            _copy_all(pm_dir if pm_dir.is_dir() else (sr_dir / 'assets' / 'romfs' / 'System'))

    if sync_eden:
        ed_root = Path(eden_romfs_dir) if (eden_romfs_dir and str(eden_romfs_dir).strip()) else default_eden_romfs()
        if ed_root.parent.is_dir() or (eden_romfs_dir and str(eden_romfs_dir).strip()):
            _copy_all(ed_root / 'System')

    for fn in out_files:
        targets.extend(mirror_patch_file(stage / fn, Path('System') / fn, extra_dirs, log=lambda *a: None))

    log(f'[OK] Build Judul BGM Mode: {count}/{len(csv_rows)} lagu (bgmname + playbgmname + bgmtitle, {Path(font_file).name})')
    for t in targets:
        log(f'     -> {t}')
    return {'files': out_files, 'count': count, 'total': len(csv_rows), 'targets': targets}
