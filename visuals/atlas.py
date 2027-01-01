"""The world map data behind EARTH: finding, downloading, loading, sampling.

The layers live in one pre-baked .npz, fetched from GitHub Releases the first
time it is needed.
"""

import os
import shutil
import urllib.request
import zipfile
import numpy as np

# ── Atlas data search paths ──────────────────────────────────────────
_PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ATLAS_DIRS = [
    os.path.join(_PROJECT, 'assets', 'atlas'),
    os.path.join(_PROJECT, 'data', 'atlas'),
    '/Users/fields/Documents/flightSim',
]

# ── Auto-download from GitHub Releases ───────────────────────────────
# Module-level atlas cache — survives visual reset so data loads only once
_cached_atlas = None

_RELEASE_URL = 'https://github.com/thisElazar/ledarcade/releases/download/atlas-data'
_ATLAS_FILE = 'world_atlas_pi.npz'

# ── WorldCover colour LUTs ──────────────────────────────────────────
_WC_DAY = {
    0: (15, 40, 120), 10: (25, 65, 30), 20: (75, 90, 45),
    30: (110, 130, 60), 40: (150, 155, 60), 50: (140, 130, 125),
    60: (170, 155, 120), 70: (180, 185, 195), 80: (20, 50, 120),
    90: (40, 95, 70), 95: (30, 80, 55), 100: (90, 100, 75),
}
_WC_LUT_DAY = np.zeros((256, 3), dtype=np.uint8)
for _k, _v in _WC_DAY.items():
    _WC_LUT_DAY[_k] = _v
_ELEV_STOPS = [
    (-5000, (10, 30, 80)), (-2000, (20, 50, 120)), (-200, (30, 70, 140)),
    (0, (40, 90, 150)), (1, (40, 100, 50)), (200, (60, 120, 55)),
    (500, (90, 130, 60)), (1000, (130, 130, 70)), (2000, (170, 155, 110)),
    (3000, (200, 190, 170)), (4500, (230, 230, 235)), (7000, (255, 255, 255)),
]
_ELEV_LUT = np.zeros((12001, 3), dtype=np.uint8)
for _i in range(len(_ELEV_STOPS) - 1):
    _e0, _c0 = _ELEV_STOPS[_i]
    _e1, _c1 = _ELEV_STOPS[_i + 1]
    for _e in range(max(0, _e0 + 5000), min(12001, _e1 + 5000 + 1)):
        _t = (_e - (_e0 + 5000)) / max((_e1 - _e0), 1)
        _ELEV_LUT[_e] = [int(_c0[j] + (_c1[j] - _c0[j]) * _t) for j in range(3)]

# ── Grid sampling ────────────────────────────────────────────────────

def _sample_at(grid, bounds, lats, lons):
    """Sample a grid at arbitrary lat/lon arrays (any shape)."""
    min_lat, max_lat, min_lon, max_lon = bounds
    gh, gw = grid.shape[:2]
    res = (max_lat - min_lat) / gh
    lon_range = max_lon - min_lon
    if lon_range >= 359:
        lons = ((lons - min_lon) % lon_range) + min_lon
    rows = np.clip(((max_lat - lats) / res).astype(np.int32), 0, gh - 1)
    cols = np.clip(((lons - min_lon) / res).astype(np.int32), 0, gw - 1)
    return grid[rows, cols]


# ── File discovery ───────────────────────────────────────────────────

def _find_atlas():
    """Return (atlas_path, directory) or (None, None)."""
    for d in _ATLAS_DIRS:
        if not os.path.isdir(d):
            continue
        # Prefer world atlas (Pi-optimised, then full)
        for name in ('world_atlas_pi.npz', 'world_atlas.npz'):
            p = os.path.join(d, name)
            if os.path.exists(p):
                return p, d
        # Then regional fallbacks
        for name in ('atlas_norcal.npz', 'atlas_mideast.npz'):
            p = os.path.join(d, name)
            if os.path.exists(p):
                return p, d
        # Then any atlas_*.npz
        for f in sorted(os.listdir(d)):
            if f.startswith('atlas_') and f.endswith('.npz'):
                return os.path.join(d, f), d
    return None, None


# ── Atlas loading ────────────────────────────────────────────────────
#
# The world atlas npz decompresses to ~1.3 GB (roads/rails alone are two
# 522 MB dense masks), which cannot live in a Pi's 906 MB of RAM and takes
# a long time to inflate every launch. So the npz members are streamed out
# to raw .npy files once, and loaded from there.
#
# Loading them purely as memmaps made the launch instant but the *panning*
# bad: the renderer samples a 64x64 window by fancy indexing, which touches
# 64 scattered rows, and on a cold region every one of those is a page fault
# against the SD card. Panning walks into cold regions continuously, so it
# hitches the whole time, and with nothing slow left at startup the loading
# screen flashed past unread.
#
# So: pay the cost once, up front, behind the progress bar, and hold the
# arrays the renderer actually samples in RAM. The two huge masks are
# bit-packed to fit (they are almost all zeros), and anything that still
# doesn't fit the budget stays memory-mapped rather than failing.

_BITPACK_KEYS = ('roads', 'rails')

# Sizing, from the real atlas: 1.29 GB unpacked, of which roads and rails are
# 1.04 GB. Packed one bit per pixel those two become ~130 MB, leaving ~246 MB
# of everything else — about 376 MB resident in total, which a 906 MB Pi can
# hold alongside Python, pygame and the framebuffer with room to spare.
# Entries are taken smallest-first, so if an atlas ever grows past this the
# thing that spills back to a memmap is the single largest grid, not the
# dozen small ones the renderer samples every frame.
_RESIDENT_BUDGET = 420 * 1024 * 1024


class _BitMask:
    """A 2-D 0/1 mask stored one bit per pixel.

    Exposes just enough of the ndarray surface for _sample / _sample_at:
    `.shape`, and fancy indexing with a pair of integer arrays. Sampling
    stays vectorised — the unpack is a shift and a mask over the 64x64
    window actually being drawn, not over the whole grid.
    """

    __slots__ = ('_packed', 'shape', 'dtype', 'nbytes')

    def __init__(self, packed, shape):
        self._packed = packed
        self.shape = shape
        self.dtype = np.uint8
        self.nbytes = packed.nbytes

    def __getitem__(self, idx):
        rows, cols = idx
        cols = np.asarray(cols)
        byte = self._packed[rows, cols >> 3]
        return ((byte >> (7 - (cols & 7))) & 1).astype(np.uint8)


def _bitmask_cache_path(unpack_dir, key):
    return os.path.join(unpack_dir, key + '.packed.npz')


def _load_bitmask(unpack_dir, key, fpath, progress=None):
    """Load a sparse mask as a _BitMask, packing and caching it once.

    Packing is done in row blocks so the peak extra allocation is a few MB
    rather than a second copy of a 522 MB array — the exact thing a Pi
    cannot afford.
    """
    cache = _bitmask_cache_path(unpack_dir, key)
    if os.path.exists(cache):
        try:
            with np.load(cache) as z:
                return _BitMask(z['packed'], tuple(int(v) for v in z['shape']))
        except Exception:
            pass    # corrupt or truncated cache: rebuild it below

    src = np.load(fpath, mmap_mode='r')
    if src.ndim != 2:
        return np.array(src)

    h, w = src.shape
    packed = np.empty((h, (w + 7) // 8), dtype=np.uint8)
    block = max(1, 4_000_000 // max(1, w))
    for y0 in range(0, h, block):
        y1 = min(h, y0 + block)
        packed[y0:y1] = np.packbits(np.asarray(src[y0:y1]) != 0, axis=-1)
        if progress:
            progress(y1 / h, f"PACK {key.upper()}")

    try:
        tmp = cache + '.tmp'
        # Write through a file object: np.savez would otherwise append its
        # own .npz to the temp name and the rename would miss.
        with open(tmp, 'wb') as f:
            np.savez(f, packed=packed, shape=np.array([h, w]))
        os.replace(tmp, cache)
    except OSError:
        pass        # read-only or full disk: just don't cache it

    return _BitMask(packed, (h, w))


def _make_resident(atlas, unpack_dir, names, progress=None):
    """Pull the atlas arrays into RAM, within budget.

    Smallest first, so the many small per-frame grids all win the budget
    before any single large one can eat it.
    """
    entries = []
    for fname in names:
        key = fname[:-4] if fname.endswith('.npy') else fname
        fpath = os.path.join(unpack_dir, fname)
        try:
            size = os.path.getsize(fpath)
        except OSError:
            size = 0
        entries.append((size, key, fpath))
    entries.sort()

    budget = _RESIDENT_BUDGET
    total = len(entries) or 1
    for i, (size, key, fpath) in enumerate(entries):
        base = i / total
        span = 1.0 / total

        if key in _BITPACK_KEYS:
            def _sub(frac, label, _b=base, _s=span):
                if progress:
                    progress(_b + _s * frac, label)
            mask = _load_bitmask(unpack_dir, key, fpath, _sub)
            atlas[key] = mask
            budget -= getattr(mask, 'nbytes', 0)
            continue

        if progress:
            progress(base, "LOADING")
        try:
            arr = np.load(fpath, mmap_mode='r')
        except Exception:
            # Object arrays (place/airport names) can't be memory-mapped.
            atlas[key] = np.load(fpath, allow_pickle=True)
            continue

        if arr.nbytes <= budget:
            atlas[key] = np.array(arr)      # real copy: resident, no faults
            budget -= arr.nbytes
        else:
            atlas[key] = arr                # over budget: leave it mapped
    return atlas


def _unpack_dir_for(path):
    return path[:-len('.npz')] + '_unpacked'


def _member_unpacked(unpack_dir, info):
    """True if this npz member is already fully extracted (size matches)."""
    dest = os.path.join(unpack_dir, info.filename)
    return os.path.exists(dest) and os.path.getsize(dest) == info.file_size


def _unpack_atlas(path, unpack_dir, progress=None):
    """Stream npz members to raw .npy files. Returns True when complete.

    Resumable: members whose size already matches are skipped, and each
    member lands via a .tmp + os.replace so a power cut mid-unpack never
    leaves a truncated file that passes the size check.
    """
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        need = sum(i.file_size for i in infos
                   if not _member_unpacked(unpack_dir, i))
        if need == 0:
            return True
        # Refuse if the disk can't hold the remaining data plus headroom
        free = shutil.disk_usage(os.path.dirname(path)).free
        if free < need + 200 * 1024 * 1024:
            return False
        os.makedirs(unpack_dir, exist_ok=True)
        total = sum(i.file_size for i in infos) or 1
        done = sum(i.file_size for i in infos
                   if _member_unpacked(unpack_dir, i))
        for info in infos:
            if _member_unpacked(unpack_dir, info):
                continue
            dest = os.path.join(unpack_dir, info.filename)
            tmp = dest + '.tmp'
            with z.open(info) as src, open(tmp, 'wb') as out:
                while True:
                    chunk = src.read(1024 * 1024)
                    if not chunk:
                        break
                    out.write(chunk)
                    done += len(chunk)
                    if progress:
                        progress(done / total, f"UNPACK {done // 1000000}MB")
            os.replace(tmp, dest)
    return True


def _load_atlas_arrays(path, progress=None):
    """Load an atlas .npz as a dict of arrays, resident where they fit.

    Falls back to the old eager decompress when unpacking isn't possible
    (read-only or full disk) — that path needs enough RAM for the whole
    atlas and is what the unpacking exists to avoid.
    """
    try:
        unpacked = _unpack_atlas(path, _unpack_dir_for(path), progress)
    except OSError:
        unpacked = False

    atlas = {}
    if unpacked:
        unpack_dir = _unpack_dir_for(path)
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
        return _make_resident(atlas, unpack_dir, names, progress)

    d = np.load(path, allow_pickle=True)
    for key in d.files:
        atlas[key] = d[key]
    return atlas


# ── Smaller copies ───────────────────────────────────────────────────

SMALLER = (4, 16)       # each side, in cells of the full picture
SMOOTHED = ('blue_marble', 'elevation', 'bathymetry')


def _shrink(grid, n):
    """Average every n x n cells into one, a few rows at a time so the working
    copy stays small."""
    h, w = grid.shape[0] // n, grid.shape[1] // n
    out = np.empty((h, w) + grid.shape[2:], dtype=grid.dtype)
    for y0 in range(0, h, 32):
        y1 = min(h, y0 + 32)
        rows = grid[y0 * n:y1 * n, :w * n]
        rows = rows.reshape((y1 - y0, n, w, n) + grid.shape[2:])
        out[y0:y1] = rows.sum(axis=(1, 3), dtype=np.int32) // (n * n)
    return out


def _add_smaller(atlas, directory, progress):
    """Averaged copies of the picture and the heights. From far away one pixel
    spans dozens of cells, and picking just one of them shimmers as the globe
    moves. Kept on disk, since making them is slow on a Pi."""
    jobs = [(name, i, n) for name in SMOOTHED if name in atlas
            for i, n in enumerate(SMALLER)]
    for done, (name, i, n) in enumerate(jobs):
        grid = atlas[name]
        key = f'{name}_{n}'
        cache = os.path.join(directory, f'{key}.npy')
        try:
            small = np.load(cache)
            if small.shape[:2] == (grid.shape[0] // n, grid.shape[1] // n):
                atlas[key] = small
                continue
        except Exception:
            pass    # missing or damaged: make it again
        progress(done / len(jobs), "SMOOTHING")
        before = SMALLER[i - 1] if i else 1
        atlas[key] = _shrink(atlas[f'{name}_{before}'] if i else grid, n // before)
        try:
            with open(cache + '.tmp', 'wb') as f:
                np.save(f, atlas[key])
            os.replace(cache + '.tmp', cache)
        except OSError:
            pass    # read-only or full disk: just don't keep it


# ── Getting hold of it ───────────────────────────────────────────────

def _download(url, dest, progress):
    """Fetch url to dest, landing only when complete."""
    tmp = dest + '.tmp'
    try:
        resp = urllib.request.urlopen(url, timeout=30)
        total = int(resp.headers.get('Content-Length', 0))
        done = 0
        with open(tmp, 'wb') as f:
            while True:
                chunk = resp.read(64 * 1024)
                if not chunk:
                    break
                f.write(chunk)
                done += len(chunk)
                if total > 0:
                    progress(done / total, f"DOWNLOAD {done // 1000000}MB")
        if total and done < total:
            raise OSError("download cut short")
        os.replace(tmp, dest)
        return True
    except Exception:
        if os.path.exists(tmp):
            os.remove(tmp)
        return False


def load_world(progress):
    """The world's layers as a dict of arrays, or None if they can't be had.

    Slow the first time and instant after: the arrays are kept for as long as
    the program runs. `progress(fraction, label)` draws the wait.
    """
    global _cached_atlas
    if _cached_atlas is not None:
        return _cached_atlas
    progress(0.0, "THE WORLD")
    path, _ = _find_atlas()
    if path is None:
        directory = _ATLAS_DIRS[0]
        os.makedirs(directory, exist_ok=True)
        path = os.path.join(directory, _ATLAS_FILE)
        if not _download(f"{_RELEASE_URL}/{_ATLAS_FILE}", path, progress):
            return None
    atlas = _load_atlas_arrays(path, progress)
    _add_smaller(atlas, _unpack_dir_for(path), progress)
    _cached_atlas = atlas
    return atlas
