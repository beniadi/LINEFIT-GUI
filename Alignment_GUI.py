# -*- coding: utf-8 -*-
"""Alignment GUI - one frame, six degrees of freedom and five MTFs.

The sibling of MAPS_6DOF_GUI-1.0.py: same window, same stylesheet, same frame
sources, the same six numbers from the same call - with a slanted-edge MTF
measured at five places in the field beside them, and a target builder that
makes a frame carrying both.

    python Alignment_GUI.py
    python Alignment_GUI.py --selftest      # build, measure and check, no screen

WHAT THIS ADDS TO MAPS_6DOF_GUI-1.0.py
--------------------------------------
1. File -> Build Artificial Frame stamps the Batugem slanted star into a real
   MAPS scale frame (images/img01_Full_0.bmp by default) at five places:

       C    the centre of the frame
       12   between ROI 1 and ROI 2   (top)
       13   between ROI 1 and ROI 3   (left)
       24   between ROI 2 and ROI 4   (right)
       34   between ROI 3 and ROI 4   (bottom)

   so one frame gives the 6-DOF pose AND the MTF at centre plus four field
   positions.  The four edge stars sit on the midpoints of the corner-ROI
   centres, pulled in just far enough that the whole patch fits in the frame.

   Two limits bound the pattern span, and the Settings dialog reports both
   before they bite.  The patches stop being disjoint once one is wider than a
   third of the frame - about a 285 px span on 1280x960 - and the ROI half
   width has to fit on a bar, which is span/18 wide, or the eight offset edges
   have no clean step and drop out.  270 px and a 12 px half width, the
   tester's own numbers, sit inside both.

2. An MTF tab with the per-ROI table and the field summary.

2. An MTF tab: the per-ROI table, the field summary, and the five measured
   MTF curves, which File -> Save MTF Plot writes at publication size as PNG,
   SVG or PDF.

WHERE THE SETTINGS ARE
----------------------
In the menu whose work they affect, and in exactly one place each:

    Camera     the device - a Basler camera through pypylon (default) or an
               OpenCV device index - with its serial, exposure and gain, and
               the artificial frame that stands in for it: base frame,
               contrast, supersample, centre star, and the defocus and noise
               the camera applies to the whole field
    MAPS Algo  ROI size, scale bit, flip, the shipped-bug workarounds, whether
               to skip the magnification, and which profile extractor runs
    MTF Algo   pattern span and rotation, ROI half width and lengths, pixel
               pitch, read frequency, whether each star is located, and the
               transform's own two parameters - the ESF bin width and the
               zero-pad factor

The window itself carries only the frame, the preview, and the button that
measures it - no Frame Source box duplicating what the menus do - so the
preview gets the width it needs to keep the frame's aspect ratio.

DEFOCUS IS APPLIED TO THE WHOLE FIELD
-------------------------------------
The target is drawn sharp.  Defocus and noise are what the camera does to it,
not properties of it, and they reach the MAPS scale as much as the five stars -
a lens does not defocus one and leave the other alone.

Defocus sigma is the one parameter that gets swept rather than set, so it is
the one control on the window itself, beside the Measure button; turning it
rebuilds the frame.  It is not also in the Camera dialog - the noise is there,
because you set that once.  Both are enabled only for a frame this window
built: a photograph from disk or a camera has already been sampled, and
blurring it afterwards is a different optical system from defocusing before
the sensor.

The two are blurred at different resolutions and deliberately: the stars are
blurred at `supersample` and only then sampled, which is the order the study
script's MTF theory is written for, while the scale - already a photograph - is
blurred at sensor resolution.  Blurring the finished composite instead would be
simpler and wrong; see build_alignment_frame.

One consequence worth knowing: past about sigma 2 px the blurred scale stops
decoding and the pose comes back error 6, while the MTF keeps measuring well
beyond that.  The two measurements have different working ranges on one frame.

NEITHER MEASUREMENT IS REIMPLEMENTED HERE
-----------------------------------------
The pose is MAPS_calc.extract_pose.pose_from_image(), exactly as the sibling
GUI calls it.  The pattern and the whole ISO 12233 e-SFR chain - render,
capture, locate, ROI, ESF, LSF, Hann, FFT - are loaded from the study script
that already owns them, Slanted-star_simulation_260910.py in the parent folder,
the same way Pattern_MTF_comparison_260915.py loads it.  This file only places
the pattern, normalises the levels of a real patch, and lays the answers out.

The one exception is fast_esf_from_roi, and it is an exception in the same
sense extract_pose.fast_getprofile is: a drop-in twin of the study script's
esf_from_roi that reaches the same numbers by a shorter route, checked
bit-for-bit by --selftest on every edge of every site.  See its docstring.

WHAT THE CENTRE STAR COSTS
--------------------------
The six DOF numbers come from the four CORNER ROIs alone, so stamping stars in
the middle of the field does not touch them - the pose off a built frame is
bit-identical to the pose off the untouched original.

The centre star is the one exception, and it costs exactly one number:
CalcPosition.GetPositionMagnification takes `magnification` from
CalcRotationAngle_FFT(roi_center), which FFTs the top-left 128x128 of the
215 px centre ROI - rows 373-501, columns 533-661 of a 1280x960 frame.  A star
at the frame centre covers that window.  Nothing else moves: X, Y, Z, Tx, Ty,
Tz and the error code are untouched.

So the magnification is not measured on a frame whose centre is covered.  With
"Skip magnification when the centre is covered" on - the default - the centre
FFT is skipped outright (pose_from_image(magnification=False), which installs
extract_pose._center_angle_off around the measurement) and the panel reads
"off" with the reason.  The alternative is what the rig does unprompted: FFT
the star, find a peak on it, and report 1.30 where the same frame without the
star reads 1.00.  A number that wrong is worse than no number, so the default
is no number.

The switch is automatic, on two kinds of evidence: this window knows when it
stamped the star itself, and for a frame from anywhere else the MTF pass
reports whether it located a star over the centre.  With the MTF switched off,
centre_star_probe looks at that one patch.  Saving a built frame drops a
`<name>_build.json` beside it, and reopening that frame picks it up, so a saved
target still knows what it is.  Unticking the box measures the magnification
always, exactly as the rig does.

MTF CONVENTIONS
---------------
The headline number is the MTF at the read frequency (default 104 lp/mm), as
Pattern_MTF_comparison_260915.py reads it; MTF50 is measured too and goes into
every saved result, but the panels report one quantity so the five sites can be
compared at a glance.  Each site reports the median over its sixteen edges -
eight radial (through the centre of the star) and eight offset (one bar width
out) - and the Diagnostics tab splits the two families, because a split between
them is a sign the pattern was located badly rather than that the lens is soft.
The plotted curve is that same median, edge by edge, across the frequency grid.

The transform stage takes exactly two parameters and they are both in MTF Algo
-> MTF Settings -> Fourier transform.  `bin_px` is the ESF bin width AND the
sample spacing the FFT is told about, so it is handed to esf_from_roi and
mtf_from_esf together - a mismatch would silently rescale the frequency axis.
0.25 px is ISO 12233:2023's 4x oversampling.  `zero_pad` only interpolates the
frequency grid; it adds no information, but without it MTF50 is read off a
1/(2*half width) cy/px step and comes out a few tenths of a percent high on a
ROI this short.  MTF50 is a physical quantity and does not move with either:
across bin widths 0.125 to 0.5 it holds to 0.5 %.

The Hann apodisation and the 0.2 floor on the sinc(f*bin)*sinc(2f*bin)
correction are written into the study script's body rather than its signature,
so the dialog reports them as fixed instead of offering controls this window
cannot honestly provide.

"Max (Centre - Edge)" is the centre's number minus each of the four edge sites'
in turn, reported as whichever of the four differs MOST, with its sign and the
site it came from.  The mean of the four is kept in every saved result, but a
single soft corner is the thing an alignment is judged by and a mean hides it.

The Hann apodisation of the ISO chain biases the MTF upward slightly on a ROI
this short.  It is the same bias at all five sites, so the DIFFERENCES in the
field summary are cleaner than the absolute numbers.

Requires numpy, opencv-python, matplotlib (pulled in by the study script) and
PyQt5.
"""

import os, sys, json, csv, math, time, importlib.util
from datetime import datetime

import numpy as np
import cv2

# The study script imports matplotlib.pyplot at module level.  Fix the backend
# before it is loaded so it cannot try to start a second GUI toolkit inside a
# PyQt5 process.
import matplotlib
matplotlib.use("Agg")

from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel,
    QPushButton, QLineEdit, QFileDialog, QGridLayout, QMenuBar, QAction, QMessageBox, QSpinBox, QComboBox,
    QCheckBox, QSizePolicy, QTabWidget, QTextEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QDialog, QDialogButtonBox, QFormLayout, QActionGroup, QDoubleSpinBox)
from PyQt5.QtCore import Qt, QThread, QTimer, pyqtSignal, QRectF
from PyQt5.QtGui import QFont, QPixmap, QImage, QPainter, QPen, QColor

# extract_pose lives next to this file but imports CalcPosition as a package
# member, so the PARENT folder is what has to be importable.
HERE = os.path.dirname(os.path.abspath(__file__))
_PARENT = os.path.dirname(HERE)
if _PARENT not in sys.path:
    sys.path.insert(0, _PARENT)
from MAPS_calc.extract_pose import pose_from_image, load_frame   # noqa: E402

APP_TITLE = "Alignment 1.0"
WIN_W, WIN_H = 1440, 940
DEFAULT_ROI_SIZE = 215
SCALE_BITS = (8, 10, 11, 12, 14, 15)         # the widths DataProcessing2 accepts

# X, Y, Z from xyz_mm (4-corner mean, homography t_z); Tx, Ty, Tz from euler_deg.  Order matters - it is the
# order of both the badge grid and the saved CSV.
DOF_FIELDS = (("X", "mm"), ("Y", "mm"), ("Z", "mm"),
              ("Tx", "deg"), ("Ty", "deg"), ("Tz", "deg"))

ERROR_HINTS = {
    0: "clean",
    6: "ROI separation failed the 0.69-1.87 plausibility check - a corner "
       "probably failed to decode (blur, glare, or the frame is off the scale)",
}

# ---- MTF defaults ---------------------------------------------------------
# The Batugem pattern as the tester draws it: 0.01 mm of target = 1 sensor px,
# so the 2.70 mm span is 270 px and the 0.15 mm bars are 15 px wide.  The ROI
# numbers are the 0.24 mm boxes on the pattern sheet, as
# Pattern_MTF_comparison_260915.py uses them.
DEFAULT_SPAN_PX = 270.0
DEFAULT_ROT_DEG = -5.0
DEFAULT_HALF_WIDTH = 12.0                    # 0.24 mm box at 100 px/mm
DEFAULT_ROI_LEN = {"radial": 116.0, "offset": 79.0}
DEFAULT_PITCH_UM = 2.2                       # sensor pixel pitch
DEFAULT_READ_LPMM = 104.0
# The two parameters the e-SFR transform stage actually takes.  0.25 px is
# ISO 12233's 4x oversampled ESF binning; it is both the bin width and the
# sample spacing the FFT is told about, so it has to be the same in
# esf_from_roi and mtf_from_esf or the frequency axis is wrong.  The zero pad
# only interpolates the frequency grid - without it the step is 1/(2*half
# width) cy/px, which on a short ROI costs several percent of MTF50.
DEFAULT_ESF_BIN_PX = 0.25
DEFAULT_ZERO_PAD = 8
DEFAULT_SUPERSAMPLE = 4
DEFAULT_SIGMA_PX = 0.8
DEFAULT_SNR_DB = 0.0                         # 0 = noise free
DEFAULT_CONTRAST = 4.0                       # 4:1, as the paper uses

# The five stamp sites, in the order the panels list them.
SITES = (("C",  "Centre",            "centre of the frame"),
         ("12", "Top (1-2)",         "between ROI 1 and ROI 2"),
         ("13", "Left (1-3)",        "between ROI 1 and ROI 3"),
         ("24", "Right (2-4)",       "between ROI 2 and ROI 4"),
         ("34", "Bottom (3-4)",      "between ROI 3 and ROI 4"))
SITE_LABEL = {k: lab for k, lab, _ in SITES}

STAR_SIM_FILE = "Slanted-star_simulation_260910.py"

# The tight-bbox ESF.  Off only to reproduce the study script exactly, which
# --selftest does on every edge of every site.
FAST_ESF = True


def ensure_dir(p): os.makedirs(p, exist_ok=True); return p
def config_dir():  return ensure_dir(os.path.join(HERE, "Config"))
def results_dir(): return ensure_dir(os.path.join(HERE, "Results"))
def settings_path(): return os.path.join(config_dir(), "alignment_settings.json")


def default_base_image():
    """The frame the target builder starts from, wherever it is on this box."""
    for p in (os.path.join(HERE, "images", "img01_Full_0.bmp"),
              os.path.join(_PARENT, "img01_Full_0.bmp")):
        if os.path.isfile(p):
            return p
    return os.path.join(HERE, "images", "img01_Full_0.bmp")


DEFAULTS = {
    # where things were last
    "last_image_dir": None, "last_save_dir": None,
    # 6-DOF
    "roi_size": DEFAULT_ROI_SIZE, "scale_bit": 10, "flip": True, "patch_bugs": True,
    "auto_mag_off": True, "fast_method": False,
    # MTF
    "measure_mtf": True, "span_px": DEFAULT_SPAN_PX, "rot_deg": DEFAULT_ROT_DEG,
    "half_width": DEFAULT_HALF_WIDTH,
    "roi_len_radial": DEFAULT_ROI_LEN["radial"],
    "roi_len_offset": DEFAULT_ROI_LEN["offset"],
    "pitch_um": DEFAULT_PITCH_UM, "read_lpmm": DEFAULT_READ_LPMM, "locate": True,
    "esf_bin_px": DEFAULT_ESF_BIN_PX, "zero_pad": DEFAULT_ZERO_PAD,
    # target builder
    "base_image": None, "sigma_px": DEFAULT_SIGMA_PX, "snr_db": DEFAULT_SNR_DB,
    "contrast": DEFAULT_CONTRAST, "supersample": DEFAULT_SUPERSAMPLE,
    "place_centre": True,
    # camera
    "camera_backend": "basler",          # "basler" (pypylon) or "opencv" (VideoCapture placeholder)
    "basler_serial": "",                 # empty = first camera found
    "basler_exposure_auto": False, "basler_exposure_us": 5000.0, "basler_gain_auto": False,
    "basler_gain_db": 0.0,
    "camera_index": 0,
}
CAMERA_BACKENDS = (("basler", "Basler (pypylon)"), ("opencv", "OpenCV VideoCapture"))


def load_settings():
    try:
        s = json.load(open(settings_path(), "r", encoding="utf-8")) if os.path.isfile(settings_path()) else {}
        if not isinstance(s, dict): s = {}
    except Exception:
        s = {}
    for k, v in DEFAULTS.items():
        s.setdefault(k, v)
    if not s["last_image_dir"]: s["last_image_dir"] = os.path.join(HERE, "images")
    if not s["last_save_dir"]:  s["last_save_dir"] = results_dir()
    if not s["base_image"]:     s["base_image"] = default_base_image()
    return s


def save_settings(s):
    p = settings_path(); tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(s, f, indent=2)
    os.replace(tmp, p)


# =============================================================================
# The pattern and the e-SFR chain, borrowed rather than rewritten
# =============================================================================
_SIM = None


def sim():
    """Slanted-star_simulation_260910.py, loaded once, by path.

    It is a study script, not a package, so it is loaded the way
    Pattern_MTF_comparison_260915.py loads it.  Everything this file needs from
    it - render_batugem_ideal, capture, batugem_edges, batugem_locate,
    scan_roi, refine_offset_edge, esf_from_roi, mtf_from_esf, mtf50 - already
    exists there and is not copied down here, so the pattern geometry and the
    measurement chain have exactly one definition in this repository.
    """
    global _SIM
    if _SIM is None:
        for folder in (_PARENT, HERE):
            path = os.path.join(folder, STAR_SIM_FILE)
            if os.path.isfile(path):
                break
        else:
            raise IOError("cannot find %s next to this file or in %s"
                          % (STAR_SIM_FILE, _PARENT))
        spec = importlib.util.spec_from_file_location("starsim", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.SHOW_PLOTS = False
        _SIM = mod
    return _SIM


def fast_esf_from_roi(img, origin, direction, r_in, r_out, half_width,
                      bin_px=None, taper=0.0):
    """Tight-bounding-box twin of the study script's esf_from_roi.

    Same arithmetic, same bins, same numbers - it only looks at fewer pixels to
    reach them.  The original scans the square that circumscribes the whole
    edge ray, (2*r_out + 2*pad) on a side, and then masks a thin slanted
    rectangle out of it: for the default ROI that is 83,000 points evaluated to
    select 2,784.  This walks the rectangle's own four corners instead, so the
    box is about 118x34 rather than 288x288.

    The masked set is identical by construction - every pixel the mask can
    select lies inside the rectangle, and the box contains the rectangle with a
    pixel to spare - so this is a drop-in twin and not an approximation, the
    same relationship extract_pose.fast_getprofile has with profile_fft's
    GetProfile.  --selftest checks it on every edge of every site; it comes out
    at 0.000e+00 on the ESF, the pixel count and the normal angle.

    About 4x faster, which is a third of a measurement: 287 ms -> 153 ms for
    the five sites.
    """
    S = sim()
    if bin_px is None:
        bin_px = S.BIN_WIDTH_PX
    u = np.asarray(direction, dtype=np.float64)
    nvec = np.array([-u[1], u[0]])
    ox, oy = float(origin[0]), float(origin[1])

    # the rectangle's four corners; taper only narrows it, so the untapered
    # half width is the safe bound either way
    corners_x = [ox + t * u[0] + e * nvec[0] for t in (r_in, r_out)
                 for e in (-half_width, half_width)]
    corners_y = [oy + t * u[1] + e * nvec[1] for t in (r_in, r_out)
                 for e in (-half_width, half_width)]
    x0 = max(0, int(np.floor(min(corners_x))) - 1)
    x1 = min(img.shape[1], int(np.ceil(max(corners_x))) + 2)
    y0 = max(0, int(np.floor(min(corners_y))) - 1)
    y1 = min(img.shape[0], int(np.ceil(max(corners_y))) + 2)
    xs, ys = np.arange(x0, x1), np.arange(y0, y1)
    if len(xs) < 4 or len(ys) < 4:
        return None

    X, Y = np.meshgrid(xs.astype(np.float64), ys.astype(np.float64))
    dxp, dyp = X - ox, Y - oy
    s = dxp * u[0] + dyp * u[1]
    d = dxp * nvec[0] + dyp * nvec[1]

    hw = np.minimum(half_width, taper * s) if taper > 0.0 else half_width
    m = (s >= r_in) & (s <= r_out) & (np.abs(d) <= hw)
    if m.sum() < 200:
        return None
    vals = img[np.ix_(ys, xs)][m].astype(np.float64)
    dd = d[m]

    neg, pos = dd < 0, dd > 0
    if not neg.any() or not pos.any():
        return None
    if vals[neg].mean() > vals[pos].mean():          # keep the bright side positive
        dd = -dd
        nvec = -nvec

    nb = int(2 * half_width / bin_px)
    edges = np.linspace(-half_width, half_width, nb + 1)
    centers = 0.5 * (edges[:-1] + edges[1:])
    idx = np.clip(np.digitize(dd, edges) - 1, 0, nb - 1)
    sums = np.bincount(idx, weights=vals, minlength=nb)
    cnts = np.bincount(idx, minlength=nb)
    good = cnts > 0
    if good.sum() < 0.6 * nb:
        return None
    esf = np.interp(centers, centers[good], (sums[good] / cnts[good]))

    return centers, esf, float(m.sum()), float(np.arctan2(nvec[1], nvec[0]))


def esf_from_roi(*a, **k):
    """Whichever of the two is selected.  FAST_ESF is on by default."""
    return (fast_esf_from_roi if FAST_ESF else sim().esf_from_roi)(*a, **k)


# =============================================================================
# Geometry: where the patterns go, and what they must not touch
# =============================================================================
def canvas_for(span_px):
    """Side of the square patch one star is stamped into.

    The same rule measure_batugem uses for its own canvas, so a stamped patch
    and a simulated one have the same margin around the tips.
    """
    hs = float(span_px) / 2.0
    return int(2 * (hs + max(12, int(0.12 * hs))))


def site_centres(w, h, roi, canvas):
    """Where each star goes, in frame pixels.

    The four edge sites are the midpoints of the corner-ROI CENTRES - which is
    what "between ROI 1 and ROI 2" means - pulled in far enough that the whole
    canvas fits inside the frame.  On 1280x960 with a 215 px ROI and a 270 px
    span that moves the top site from y=107 to y=151 and leaves every corner
    ROI untouched, which is why the pose is unaffected.
    """
    c1 = (roi / 2.0, roi / 2.0)
    c2 = (w - roi / 2.0, roi / 2.0)
    c3 = (roi / 2.0, h - roi / 2.0)
    c4 = (w - roi / 2.0, h - roi / 2.0)
    out = {"C":  (w / 2.0, h / 2.0),
           "12": ((c1[0] + c2[0]) / 2.0, (c1[1] + c2[1]) / 2.0),
           "13": ((c1[0] + c3[0]) / 2.0, (c1[1] + c3[1]) / 2.0),
           "24": ((c2[0] + c4[0]) / 2.0, (c2[1] + c4[1]) / 2.0),
           "34": ((c3[0] + c4[0]) / 2.0, (c3[1] + c4[1]) / 2.0)}
    half = canvas / 2.0
    for k, (x, y) in out.items():
        out[k] = (min(max(x, half), w - half), min(max(y, half), h - half))
    return out


def site_rect(centre, canvas):
    """Top-left corner of the patch, so that the star centre lands on the
    canvas centre - (canvas-1)/2, the same convention render_batugem_ideal
    and capture() put it on."""
    x0 = int(round(centre[0] - (canvas - 1) / 2.0))
    y0 = int(round(centre[1] - (canvas - 1) / 2.0))
    return x0, y0, canvas, canvas


def bar_width_px(span_px):
    """Width of one arm at this span, in px.

    0.15 mm of a 2.70 mm pattern, with both numbers taken from the study
    script so they cannot drift away from the target it renders.  It matters
    because the ROI half width has to FIT on the bar: the offset edge of an
    arm is one bar width from its radial edge, so a half width at or beyond
    that leaves no clean step for scan_roi to find and all eight offset edges
    drop out of the measurement.
    """
    S = sim()
    return float(span_px) * S.BATUGEM_BAR_W_MM / S.BATUGEM_SPAN_MM


def rects_overlap(a, b):
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def site_collisions(w, h, roi, canvas, keys=None):
    """Pairs of sites whose patches overlap.

    Empty is what you want.  The patches are stamped in order, so a collision
    is not a warning about crowding - it is one star painted half over the top
    of another, and the one underneath stops measuring.  On a 1280x960 frame
    the sites stay clear of each other up to a patch of h/3 = 320 px, i.e. a
    span of about 285 px.
    """
    if keys is None:
        keys = [k for k, _, _ in SITES]
    centres = site_centres(w, h, roi, canvas)
    rects = [(k, site_rect(centres[k], canvas)) for k in keys if k in centres]
    out = []
    for i, (ka, ra) in enumerate(rects):
        for kb, rb in rects[i + 1:]:
            if rects_overlap(ra, rb):
                out.append((ka, kb))
    return out


def overlaps_corner_rois(rect, w, h, roi):
    """Does this patch touch any of the four ROIs the pose is built from?"""
    x0, y0, cw, ch = rect
    for rx, ry in ((0, 0), (w - roi, 0), (0, h - roi), (w - roi, h - roi)):
        if x0 < rx + roi and rx < x0 + cw and y0 < ry + roi and ry < y0 + ch:
            return True
    return False


def touches_centre_fft_window(rect, w, h, roi):
    """Does this patch touch the 128x128 window CalcRotationAngle_FFT reads?

    That window is the TOP-LEFT 128x128 of the centre ROI (CalcPosition.py:91,
    `crop_Image = img[:ROI, :ROI]` with ROI = 128), and it is the only thing
    the magnification is built from.
    """
    sy, sx = h // 2 - roi // 2, w // 2 - roi // 2
    x0, y0, cw, ch = rect
    return (x0 < sx + 128 and sx < x0 + cw and y0 < sy + 128 and sy < y0 + ch)


def load_build_sidecar(image_path):
    """The `<stem>_build.json` written beside a saved artificial frame.

    Save Artificial Frame drops the build parameters next to the image.  Read
    back here, a saved target reopens knowing what it is - which sites carry a
    star, and so whether the magnification can be measured - instead of having
    to be rebuilt to find out.  Anything wrong with the file is not an error:
    it just means this frame is treated as one from elsewhere.
    """
    side = os.path.splitext(image_path)[0] + "_build.json"
    if not os.path.isfile(side):
        return None
    try:
        meta = json.load(open(side, "r", encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(meta, dict) or "sites" not in meta or "span_px" not in meta:
        return None
    meta.setdefault("magnification_valid", True)
    meta.setdefault("collisions", [])
    return meta


def centre_star_probe(frame, span_px=DEFAULT_SPAN_PX, rot_deg=DEFAULT_ROT_DEG,
                      roi=DEFAULT_ROI_SIZE, **_ignored):
    """Is there a star over the centre ROI's FFT window?  One patch, ~15 ms.

    The same question the full MTF pass answers as a side effect, asked on its
    own, for when the MTF is switched off and the magnification decision would
    otherwise have nothing to go on.  It is batugem_locate on the centre patch
    - the same tool, on the same crop - not a cheaper guess at the answer: a
    heuristic that quietly switched a measurement off would be worse than the
    wrong number it was trying to avoid.

    False when the patch would not reach the FFT window anyway, so a small
    pattern that leaves the window clear does not cost the magnification.
    """
    h, w = frame.shape[:2]
    canvas = canvas_for(span_px)
    if canvas > min(h, w):
        return False
    rect = site_rect(site_centres(w, h, roi, canvas)["C"], canvas)
    if not touches_centre_fft_window(rect, w, h, roi):
        return False
    x0, y0, cw, ch = rect
    img, _dark, _light = normalise_levels(frame[y0:y0 + ch, x0:x0 + cw])
    if img is None:
        return False
    centre, _rot, _diag = sim().batugem_locate(img, float(span_px) / 2.0)
    return centre is not None


def centre_star_blocks_magnification(mtf=None, build_meta=None):
    """Is something drawn over the window the magnification is measured in?

    Returns (blocked, why).  Two sources of evidence, in order of how much they
    are worth:

      the build   this window stamped the star itself, so it knows
      the MTF     a star was LOCATED at the centre site and its patch overlaps
                  the 128x128 FFT window - evidence from the frame, which is
                  what a frame loaded from disk or grabbed off the camera has

    With neither - MTF switched off, frame from elsewhere - it returns False,
    and the caller is expected to fall back on centre_star_probe.  Guessing
    from a frame nothing has looked at would be guessing.
    """
    if build_meta is not None and not build_meta.get("magnification_valid", True):
        return True, "this frame was built with a star over the centre"
    if mtf is not None:
        w, h = mtf["params"]["frame"]
        roi = mtf["params"]["roi"]
        for r in mtf["locations"]:
            if (r["key"] == "C" and r["n_edges"]
                    and touches_centre_fft_window(r["rect"], w, h, roi)):
                return True, "a star was located over the frame centre"
    return False, ""


# =============================================================================
# Building the artificial frame
# =============================================================================
def build_alignment_frame(base, span_px=DEFAULT_SPAN_PX, rot_deg=DEFAULT_ROT_DEG,
                          roi=DEFAULT_ROI_SIZE, sigma_px=DEFAULT_SIGMA_PX,
                          snr_db=None, contrast=DEFAULT_CONTRAST,
                          supersample=DEFAULT_SUPERSAMPLE, sites=None,
                          progress=None):
    """Stamp the Batugem star into a MAPS scale frame at the requested sites.

    `base` is a 2-D uint8 frame (the MAPS scale).  Returns (frame, meta).

    The TARGET is drawn sharp.  `sigma_px` and `snr_db` are not properties of
    it - they are what the camera does to it - and they are applied to the
    WHOLE field, the MAPS scale as much as the five stars, because a lens does
    not defocus one and leave the other alone.  Blur the stars only and the
    frame is a photograph of two different optical systems.

    The two are blurred at different resolutions, and deliberately:

      the stars       rendered at `supersample`, blurred there, and only then
                      box-sampled by capture() - optics first, pixel aperture
                      second, which is the order the study script's MTF theory
                      is written for, and the order that makes the measured
                      MTF match it
      the MAPS scale  already a photograph, so it is blurred at sensor
                      resolution; there is no finer version of it to blur

    Blurring the finished 8-bit composite instead would be simpler and wrong:
    a sharp render carries aliasing that a later blur cannot undo, and at
    sigma 0.4 px that reads MTF50 0.52 against a true 0.38.  Past about
    sigma 0.8 the two agree to under 1 %, but the small-sigma end is exactly
    where a focus sweep spends its time.

    The star is then mapped onto the LOCAL brightness of the frame: the light
    level of the patch is the median of the base under it, and the bars sit a
    factor `contrast` below that.  The patch carries the frame's vignetting
    instead of fighting it, and the five stars look like part of the same
    photograph rather than five pasted rectangles.

    The whole square is replaced, not just the bars.  A slanted-edge MTF needs
    a clean uniform field on both sides of every edge; leaving the scale
    grating around the arms would put a periodic signal straight into the ESF.

    Note for a focus sweep: past about sigma 2 px the blurred scale stops
    decoding and the pose comes back error 6.  The MTF keeps measuring well
    past that, so the two have different working ranges on the same frame.
    """
    S = sim()
    if base.ndim != 2:
        raise ValueError("expected a single-channel frame, got shape %s" % (base.shape,))
    if sites is None:
        sites = [k for k, _, _ in SITES]
    h, w = base.shape[:2]
    hs = float(span_px) / 2.0
    canvas = canvas_for(span_px)
    if canvas > min(h, w):
        raise ValueError("a %.0f px span needs a %d px patch, which does not fit in a %dx%d frame"
                         % (span_px, canvas, w, h))

    ideal = S.render_batugem_ideal(canvas, hs, float(rot_deg), int(supersample))
    # noise is added once, to the whole frame, after both parts are in place
    patch = S.capture(ideal, float(sigma_px), int(supersample), snr_db=None, seed=0)
    lo, hi = S.LEVEL_DARK, S.LEVEL_LIGHT

    sigma_px = float(sigma_px)
    frame = (cv2.GaussianBlur(base, (0, 0), sigma_px) if sigma_px > 0
             else np.array(base, copy=True))
    centres = site_centres(w, h, roi, canvas)
    placed = []
    for i, key in enumerate(sites):
        if key not in centres:
            continue
        cx, cy = centres[key]
        x0, y0, cw, ch = site_rect((cx, cy), canvas)
        under = frame[y0:y0 + ch, x0:x0 + cw]
        light = float(np.median(under))
        dark = light / float(contrast)
        vals = dark + (patch - lo) * (light - dark) / (hi - lo)
        frame[y0:y0 + ch, x0:x0 + cw] = np.clip(np.rint(vals), 0, 255).astype(np.uint8)
        placed.append({"key": key, "label": SITE_LABEL.get(key, key),
                       "centre": (x0 + (cw - 1) / 2.0, y0 + (ch - 1) / 2.0),
                       "rect": (x0, y0, cw, ch),
                       "light": light, "dark": dark,
                       "hits_corner_roi": overlaps_corner_rois((x0, y0, cw, ch), w, h, roi),
                       "hits_centre_fft": touches_centre_fft_window((x0, y0, cw, ch), w, h, roi)})
        if progress is not None:
            progress(i + 1, len(sites))

    # Sensor noise, on everything: it is added after sampling, which is where a
    # sensor adds it, and the scale gets its share as much as the stars do.
    # The amplitude follows capture()'s definition - a fraction of the
    # target's own light-to-dark swing - carried over to 8-bit.
    if snr_db is not None and float(snr_db) > 0:
        light_ref = float(np.median(frame))
        swing = light_ref - light_ref / float(contrast)
        sd = swing / (10.0 ** (float(snr_db) / 20.0))
        rng = np.random.default_rng(0)
        frame = np.clip(np.rint(frame.astype(np.float64)
                                + rng.normal(0.0, sd, frame.shape)),
                        0, 255).astype(np.uint8)

    meta = {"span_px": float(span_px), "rot_deg": float(rot_deg), "canvas": canvas,
            "roi": int(roi), "sigma_px": float(sigma_px),
            "snr_db": None if snr_db is None else float(snr_db),
            "contrast": float(contrast), "supersample": int(supersample),
            "sites": placed,
            "bar_width_px": bar_width_px(span_px),
            "collisions": site_collisions(w, h, roi, canvas, sites),
            "magnification_valid": not any(p["hits_centre_fft"] for p in placed),
            "pose_valid": not any(p["hits_corner_roi"] for p in placed)}
    return frame, meta


# =============================================================================
# Measuring the MTF of a stamped star
# =============================================================================
def normalise_levels(patch):
    """Map a real patch onto the simulator's LEVEL_DARK..LEVEL_LIGHT scale.

    batugem_locate, refine_offset_edge and esf_from_roi all test against those
    two module constants as ABSOLUTE levels, because in the simulator that is
    what the target is.  A frame off a camera has whatever levels the exposure
    and the vignetting gave it, so the two populations are split by Otsu, their
    means taken as the dark and light levels, and the patch rescaled so those
    land on LEVEL_DARK and LEVEL_LIGHT.

    Only the two anchors move; the transform is affine, so nothing about the
    edge shape - and therefore nothing about the MTF - is changed by it.
    Returns (None, ...) if the patch has no usable bimodal split, which is what
    a patch with no star in it looks like.
    """
    S = sim()
    u8 = patch if patch.dtype == np.uint8 else np.clip(patch, 0, 255).astype(np.uint8)
    thr, _ = cv2.threshold(u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    v = patch.astype(np.float64)
    dark_m, light_m = v <= thr, v > thr
    if dark_m.sum() < 50 or light_m.sum() < 50:
        return None, float("nan"), float("nan")
    dark, light = float(v[dark_m].mean()), float(v[light_m].mean())
    if light - dark < 1.0:
        return None, dark, light
    out = S.LEVEL_DARK + (v - dark) * (S.LEVEL_LIGHT - S.LEVEL_DARK) / (light - dark)
    return out.astype(np.float32), dark, light


_EXTENT_CACHE = {}


def roi_extents(span_px, rot_deg, half_width, roi_length, supersample):
    """(r_in, r_out) along every one of the sixteen edges, once.

    scan_roi decides how far along an edge the ROI may run by walking the IDEAL
    target and asking where the cross-section is still a clean step.  That is a
    property of the pattern's geometry - bar width, span, ROI half width - not
    of where the star sits in the frame or how bright it is, so it is computed
    once on one rendered ideal and shared by all five sites instead of being
    redone (and re-rendered) five times.

    Returns {(arm_deg, kind): (r_in, r_out)}; edges scan_roi rejects are absent.
    """
    key = (round(float(span_px), 3), round(float(rot_deg), 3),
           round(float(half_width), 3),
           round(float(roi_length.get("radial", 0.0)), 3),
           round(float(roi_length.get("offset", 0.0)), 3), int(supersample))
    hit = _EXTENT_CACHE.get(key)
    if hit is not None:
        return hit

    S = sim()
    hs = float(span_px) / 2.0
    canvas = canvas_for(span_px)
    ideal = S.render_batugem_ideal(canvas, hs, float(rot_deg), int(supersample))
    centre = ((canvas - 1) / 2.0, (canvas - 1) / 2.0)
    _feats, edges = S.batugem_edges(hs)

    out = {}
    for e in edges:
        arm_img = (e["arm"] + float(rot_deg)) % 360.0
        got = S.scan_roi(ideal, int(supersample), centre, arm_img, e["offset"],
                         float(half_width), e["t_lo"], e["t_hi"])
        if got is None:
            continue
        r_in, r_out = got
        cap = roi_length.get(e["kind"])
        if cap:
            r_in = max(r_in, r_out - float(cap))
        out[(e["arm"], e["kind"])] = (float(r_in), float(r_out))

    if len(_EXTENT_CACHE) > 8:
        _EXTENT_CACHE.pop(next(iter(_EXTENT_CACHE)))
    _EXTENT_CACHE[key] = out
    return out


def measure_patch(patch, span_px, rot_deg, half_width, roi_length, supersample,
                  read_cy_px, locate=True, nominal_centre=None,
                  bin_px=DEFAULT_ESF_BIN_PX, zero_pad=DEFAULT_ZERO_PAD):
    """The e-SFR chain over one stamped star.  Returns a result dict.

    The steps are the study script's, in its order: normalise the levels,
    locate the star (centre and rotation from the image alone), then for every
    edge refine the line, bin the ESF, and transform.  What this function adds
    is only that the image is a crop of a real frame rather than a render, and
    that the ROI extents come in precomputed.
    """
    S = sim()
    hs = float(span_px) / 2.0
    truth = ((patch.shape[1] - 1) / 2.0, (patch.shape[0] - 1) / 2.0)
    if nominal_centre is None:
        nominal_centre = truth

    res = {"found": False, "status": "?", "n_edges": 0, "n_expected": 0,
           "centre_px": None, "centre_err_px": float("nan"),
           "rot_deg": float("nan"), "levels": (float("nan"), float("nan")),
           "contrast": float("nan"),
           "mtf50_cy_px": float("nan"), "mtf_at_read": float("nan"),
           "by_kind": {}, "edges": [], "f_cy_px": None, "mtf_curve": None}

    img, dark, light = normalise_levels(patch)
    res["levels"] = (dark, light)
    if img is None:
        res["status"] = "no pattern (levels not bimodal)"
        return res
    res["contrast"] = float((light - dark) / (light + dark)) if light + dark > 0 else float("nan")

    centre, rot = nominal_centre, float(rot_deg)
    if locate:
        got, rot_est, _diag = S.batugem_locate(img, hs)
        if got is None:
            res["status"] = "locate failed"
            return res
        centre, rot = got, rot_est
    res["found"] = True
    res["centre_px"] = (float(centre[0]), float(centre[1]))
    res["centre_err_px"] = float(np.hypot(centre[0] - truth[0], centre[1] - truth[1]))
    res["rot_deg"] = float(rot)

    extents = roi_extents(span_px, rot_deg, half_width, roi_length, supersample)
    _feats, edges = S.batugem_edges(hs)
    res["n_expected"] = len(edges)

    recs, curves = [], []
    for e in edges:
        got = extents.get((e["arm"], e["kind"]))
        if got is None:
            continue
        r_in, r_out = got
        arm_img = (e["arm"] + rot) % 360.0
        u, origin = S.refine_offset_edge(img, centre, arm_img, e["offset"],
                                         r_in, r_out, float(half_width))
        # one bin width, handed to both halves: esf_from_roi bins the ESF at
        # it and mtf_from_esf takes it as the FFT's sample spacing, so a
        # mismatch would silently rescale the whole frequency axis
        got = esf_from_roi(img, origin, u, r_in, r_out, float(half_width),
                           bin_px=float(bin_px))
        if got is None:
            continue
        centers, esf, npix, normal_angle = got
        out = S.mtf_from_esf(centers, esf, bin_px=float(bin_px),
                             zero_pad=int(zero_pad))
        if out is None:
            continue
        f, mtf, _lsf, _win = out
        clean = np.nan_to_num(mtf)
        # every edge shares one frequency grid - it is set by the ESF bin count,
        # which is 2*half_width/bin_px for all of them - so the sixteen curves
        # stack and the site's curve is their median, the same statistic the
        # site's MTF50 and MTF-at-read already are
        curves.append(mtf)
        recs.append({"arm_deg": float(arm_img), "kind": e["kind"],
                     "normal_deg": float(np.degrees(normal_angle) % 180.0),
                     "roi": (r_in, r_out, float(half_width)),
                     "n_pixels": float(npix),
                     "mtf50_cy_px": float(S.mtf50(f, mtf)),
                     "mtf_at_read": float(np.interp(read_cy_px, f, clean))})

    res["edges"] = recs
    res["n_edges"] = len(recs)
    if not recs:
        res["status"] = "no usable edge"
        return res

    res["mtf50_cy_px"] = float(np.nanmedian([r["mtf50_cy_px"] for r in recs]))
    res["mtf_at_read"] = float(np.nanmedian([r["mtf_at_read"] for r in recs]))
    res["f_cy_px"] = np.asarray(f, dtype=np.float64)
    # mtf_from_esf NaNs the bins where the binning/central-difference
    # correction is too small to divide by, and it is the same bins for every
    # edge - so those columns are all-NaN and are left NaN here rather than
    # handed to nanmedian, which would only warn and return the same thing.
    stack = np.vstack(curves)
    curve = np.full(stack.shape[1], np.nan)
    usable = np.isfinite(stack).any(axis=0)
    if usable.any():
        curve[usable] = np.nanmedian(stack[:, usable], axis=0)
    res["mtf_curve"] = curve
    for kind in ("radial", "offset"):
        sub = [r for r in recs if r["kind"] == kind]
        if sub:
            res["by_kind"][kind] = {
                "n": len(sub),
                "mtf50_cy_px": float(np.nanmedian([r["mtf50_cy_px"] for r in sub])),
                "mtf_at_read": float(np.nanmedian([r["mtf_at_read"] for r in sub])),
                "roi": (float(np.median([r["roi"][0] for r in sub])),
                        float(np.median([r["roi"][1] for r in sub])))}
    res["status"] = ("ok" if res["n_edges"] == res["n_expected"]
                     else "partial (%d/%d edges)" % (res["n_edges"], res["n_expected"]))
    return res


def measure_field_mtf(frame, span_px=DEFAULT_SPAN_PX, rot_deg=DEFAULT_ROT_DEG,
                      roi=DEFAULT_ROI_SIZE, half_width=DEFAULT_HALF_WIDTH,
                      roi_length=None, pitch_mm=DEFAULT_PITCH_UM / 1000.0,
                      read_lpmm=DEFAULT_READ_LPMM,
                      supersample=DEFAULT_SUPERSAMPLE, locate=True, sites=None,
                      bin_px=DEFAULT_ESF_BIN_PX, zero_pad=DEFAULT_ZERO_PAD):
    """MTF at all five sites of one frame, plus the field summary.

    The sites are recomputed from the frame's own size with the same rule the
    builder used, so a frame built here and a frame off the rig are cut at the
    same places without either of them carrying metadata.
    """
    if roi_length is None:
        roi_length = dict(DEFAULT_ROI_LEN)
    if sites is None:
        sites = [k for k, _, _ in SITES]
    h, w = frame.shape[:2]
    canvas = canvas_for(span_px)
    if canvas > min(h, w):
        raise ValueError("a %.0f px span needs a %d px patch, which does not fit in a %dx%d frame"
                         % (span_px, canvas, w, h))
    read_cy_px = float(read_lpmm) * float(pitch_mm)
    centres = site_centres(w, h, roi, canvas)

    out = []
    for key in sites:
        cx, cy = centres[key]
        x0, y0, cw, ch = site_rect((cx, cy), canvas)
        patch = frame[y0:y0 + ch, x0:x0 + cw]
        t0 = time.perf_counter()
        r = measure_patch(patch, span_px, rot_deg, half_width, roi_length,
                          supersample, read_cy_px, locate=locate,
                          bin_px=bin_px, zero_pad=zero_pad)
        r["key"] = key
        r["label"] = SITE_LABEL.get(key, key)
        r["rect"] = (x0, y0, cw, ch)
        r["site_centre"] = (x0 + (cw - 1) / 2.0, y0 + (ch - 1) / 2.0)
        if r["centre_px"] is not None:
            r["frame_centre"] = (x0 + r["centre_px"][0], y0 + r["centre_px"][1])
        else:
            r["frame_centre"] = None
        r["mtf50_lpmm"] = (r["mtf50_cy_px"] / pitch_mm
                           if np.isfinite(r["mtf50_cy_px"]) else float("nan"))
        r["ms"] = (time.perf_counter() - t0) * 1000.0
        out.append(r)

    return {"locations": out,
            "summary": field_summary(out),
            "params": {"span_px": float(span_px), "rot_deg": float(rot_deg),
                       "roi": int(roi), "half_width": float(half_width),
                       "roi_length": dict(roi_length), "pitch_mm": float(pitch_mm),
                       "read_lpmm": float(read_lpmm), "read_cy_px": read_cy_px,
                       "supersample": int(supersample), "locate": bool(locate),
                       "bin_px": float(bin_px), "zero_pad": int(zero_pad),
                       "canvas": canvas, "frame": (w, h)}}


def _spread(locations, key):
    """How one quantity varies across the field.

    The Hann bias of the ISO chain is the same at all five sites, so it cancels
    out of every difference here even though it survives in the absolute value.
    A left-right or top-bottom split is a tilt of the sensor about the vertical
    or the horizontal axis - the same thing Ty and Tx report from the scale, by
    a completely independent route, which is the cross-check worth making.
    """
    by = {r["key"]: r for r in locations}

    def v(k):
        r = by.get(k)
        return float(r[key]) if r else float("nan")

    vals = [v(k) for k, _, _ in SITES if np.isfinite(v(k))]
    med = float(np.median(vals)) if vals else float("nan")
    edge_keys = [k for k in ("12", "13", "24", "34") if np.isfinite(v(k))]
    edge_mean = float(np.mean([v(k) for k in edge_keys])) if edge_keys else float("nan")

    # Centre minus each of the four edge sites, and the one that differs most.
    # The mean says how the field falls off on average; the worst single site is
    # what an alignment is actually judged by, and it names the direction.
    per_edge = {k: v("C") - v(k) for k in edge_keys}
    worst = max(per_edge, key=lambda k: abs(per_edge[k])) if per_edge else None
    return {
        "n": len(vals),
        "median": med,
        "min": float(np.min(vals)) if vals else float("nan"),
        "max": float(np.max(vals)) if vals else float("nan"),
        "spread_pct": (100.0 * (max(vals) - min(vals)) / med
                       if vals and med else float("nan")),
        "left_minus_right": v("13") - v("24"),
        "top_minus_bottom": v("12") - v("34"),
        "centre_minus_edge": v("C") - edge_mean,
        "centre_minus_edge_per_site": per_edge,
        "centre_minus_edge_max": per_edge[worst] if worst else float("nan"),
        "centre_minus_edge_worst": worst,
    }


def field_summary(locations):
    """Both quantities: the panels report at_read, the saved result keeps both."""
    return {"at_read": _spread(locations, "mtf_at_read"),
            "mtf50": _spread(locations, "mtf50_cy_px")}


# =============================================================================
# Frame sources - the seam between "load a file" and "read the camera"
# =============================================================================
class FrameSource:
    """One frame, however it is obtained."""
    name = "base"
    is_live = False

    def open(self):  pass
    def read(self):  raise NotImplementedError
    def close(self): pass
    def describe(self): return self.name


class FileFrameSource(FrameSource):
    """A still on disk, decoded once and held."""
    name = "file"

    def __init__(self, path):
        self.path = path
        self._img = None

    def open(self):
        self._img = load_frame(self.path)
        return self._img

    def read(self):
        if self._img is None: self.open()
        return self._img

    def describe(self):
        return os.path.basename(self.path) if self.path else "(no file)"


class SyntheticFrameSource(FrameSource):
    """A frame built by build_alignment_frame, held in memory.

    It is a FrameSource rather than a special case in the window so that a
    built frame reaches the measurement, the preview and the saved result by
    exactly the same path as a file or a camera grab.
    """
    name = "synthetic"

    def __init__(self, frame, meta, base_name=""):
        self.frame, self.meta, self.base_name = frame, meta, base_name

    def open(self):  return self.frame
    def read(self):  return self.frame

    def describe(self):
        return "built from %s (span %.0f px, sigma %.2f)" % (
            self.base_name or "?", self.meta["span_px"], self.meta["sigma_px"])


class CameraFrameSource(FrameSource):
    """cv2.VideoCapture, by device index or URL - the placeholder for the
    rig's camera, unchanged from MAPS_6DOF_GUI-1.0.py."""
    name = "camera"
    is_live = True

    def __init__(self, index=0, width=1280, height=960):
        self.index, self.width, self.height = index, width, height
        self._cap = None

    def open(self):
        backend = cv2.CAP_DSHOW if sys.platform == "win32" else 0
        cap = cv2.VideoCapture(self.index, backend) if backend else cv2.VideoCapture(self.index)
        if not cap.isOpened():
            raise IOError("cannot open camera %s" % (self.index,))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, float(self.width))
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, float(self.height))
        self._cap = cap
        return cap

    def read(self):
        if self._cap is None: self.open()
        ok, frame = self._cap.read()
        if not ok or frame is None: return None
        if frame.ndim == 3: frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return np.ascontiguousarray(frame)

    def close(self):
        if self._cap is not None:
            try: self._cap.release()
            except Exception: pass
            self._cap = None

    def describe(self):
        return "camera %s" % (self.index,)


def _import_pylon():
    """pypylon, imported only when a Basler camera is actually asked for, so
    the window still opens - and still reads files - on a box without it."""
    try:
        from pypylon import pylon
    except Exception as e:
        raise RuntimeError("pypylon is not available (%s: %s). Install it in this "
                           "environment with:  pip install pypylon" % (type(e).__name__, e))
    return pylon


class BaslerFrameSource(FrameSource):
    """A Basler camera through pypylon, connected the way camera.py does it:
    enumerate -> InstantCamera -> Open -> Mono8 -> exposure / gain ->
    StartGrabbing(LatestImageOnly) -> RetrieveResult.

    camera.py's read() also runs its line-width analysis on every frame; that
    belongs to a different tool and is not done here - this only grabs.

    Errors are raised, never papered over: no camera, an unknown serial, a
    camera that will not deliver Mono8 (the pose code is 8-bit only), or
    MAX_BAD_GRABS failed grabs in a row.  A timeout is not an error - read()
    returns None and the grab loop simply asks again.
    """
    name = "basler"
    is_live = True
    MAX_BAD_GRABS = 10
    LIVE_POLL_S = 0.5

    def __init__(self, serial="", exposure_auto=False, exposure_us=5000.0,
                 gain_auto=False, gain_db=0.0, timeout_ms=1000):
        self.serial = str(serial or "").strip()
        self.exposure_auto, self.exposure_us = bool(exposure_auto), float(exposure_us)
        self.gain_auto, self.gain_db = bool(gain_auto), float(gain_db)
        self.timeout_ms = int(timeout_ms)
        self.applied = ""       # what the camera actually took, read back in open()
        # The values the camera is running with right now - what auto exposure /
        # auto gain have settled on.  Read back every LIVE_POLL_S during grabbing.
        self.live_exposure_us = self.live_gain_db = None
        self._polled = 0.0
        self._pylon = None
        self._cam = None
        self._bad = 0
        self._model = ""

    def open(self):
        pylon = self._pylon = _import_pylon()
        tl = pylon.TlFactory.GetInstance()
        devs = tl.EnumerateDevices()
        if not devs:
            raise RuntimeError("No Basler camera found")
        if self.serial:
            match = [d for d in devs if d.GetSerialNumber() == self.serial]
            if not match:
                raise RuntimeError("Basler camera with serial %s not found (connected: %s)"
                                   % (self.serial, ", ".join(d.GetSerialNumber() for d in devs)))
            dev = match[0]
        else:
            dev = devs[0]
        cam = pylon.InstantCamera(tl.CreateDevice(dev))
        cam.Open()
        self._cam = cam
        try:
            self._model = "%s %s" % (dev.GetModelName(), dev.GetSerialNumber())
            try:
                cam.PixelFormat.SetValue("Mono8")
            except Exception as e:
                raise RuntimeError("camera %s cannot deliver Mono8 (%s); the pose code "
                                   "needs 8-bit mono frames" % (self._model, e))
            cam.ExposureAuto.SetValue("Continuous" if self.exposure_auto else "Off")
            if not self.exposure_auto:
                cam.ExposureTime.SetValue(self.exposure_us)
            cam.GainAuto.SetValue("Continuous" if self.gain_auto else "Off")
            if not self.gain_auto:
                # A fixed gain is set explicitly: with auto off and nothing
                # written, the camera keeps whatever value auto last left.
                lo, hi = cam.Gain.GetMin(), cam.Gain.GetMax()
                cam.Gain.SetValue(min(max(self.gain_db, lo), hi))
            self._poll_live()
            self.applied = "exposure %.0f µs%s, gain %.2f dB%s" % (
                cam.ExposureTime.GetValue(), " (auto)" if self.exposure_auto else "",
                cam.Gain.GetValue(), " (auto)" if self.gain_auto else "")
            cam.StartGrabbing(pylon.GrabStrategy_LatestImageOnly)
        except Exception:
            self.close()
            raise
        self._bad = 0
        return cam

    def read(self):
        if self._cam is None: self.open()
        pylon = self._pylon
        res = self._cam.RetrieveResult(self.timeout_ms, pylon.TimeoutHandling_Return)
        if not res:
            return None                                 # timeout: ask again
        try:
            if not res.GrabSucceeded():
                self._bad += 1
                if self._bad >= self.MAX_BAD_GRABS:
                    raise IOError("%d failed grabs in a row, last: %s (0x%X)"
                                  % (self._bad, res.GetErrorDescription(), res.GetErrorCode()))
                return None
            frame = res.Array.copy()
        finally:
            res.Release()
        self._bad = 0
        if time.monotonic() - self._polled >= self.LIVE_POLL_S:
            self._poll_live()
        if frame.ndim == 3: frame = frame[:, :, 0]
        if frame.dtype != np.uint8:
            raise IOError("camera delivered %s frames, expected uint8 (Mono8)" % frame.dtype)
        return np.ascontiguousarray(frame)

    def close(self):
        cam, self._cam = self._cam, None
        if cam is None: return
        try:
            if cam.IsGrabbing(): cam.StopGrabbing()
        except Exception: pass
        try:
            if cam.IsOpen(): cam.Close()
        except Exception: pass

    def _poll_live(self):
        self._polled = time.monotonic()
        try:
            self.live_exposure_us = float(self._cam.ExposureTime.GetValue())
            self.live_gain_db = float(self._cam.Gain.GetValue())
        except Exception:
            pass                # a missed read-back just keeps the previous values

    def describe(self):
        return "Basler %s" % (self._model or self.serial or "(first found)")


def sync_auto_values(settings, source, dlg=None):
    """Copy what auto exposure / auto gain settled on into the manual values.

    While a value is on auto, its manual setting follows the camera, so when
    auto is switched off the box already holds the value auto had found.  An
    open settings dialog is updated too, as long as its auto box is ticked
    (while it is, the manual box is disabled, so nothing typed is overwritten).
    Returns a short "exposure ... · gain ..." text, or "" when there is nothing.
    """
    exp, gain = getattr(source, "live_exposure_us", None), getattr(source, "live_gain_db", None)
    if exp is None or gain is None:
        return ""
    if settings.get("basler_exposure_auto"):
        settings["basler_exposure_us"] = round(exp)
        if dlg is not None and dlg.chk_exp_auto.isChecked():
            dlg.spin_exposure.setValue(round(exp))
    if settings.get("basler_gain_auto"):
        settings["basler_gain_db"] = round(gain, 2)
        if dlg is not None and dlg.chk_gain_auto.isChecked():
            dlg.spin_gain.setValue(round(gain, 2))
    return "exposure %.0f µs%s · gain %.2f dB%s" % (
        exp, " (auto)" if settings.get("basler_exposure_auto") else "",
        gain, " (auto)" if settings.get("basler_gain_auto") else "")


# =============================================================================
# Workers
# =============================================================================
class MeasureWorker(QThread):
    """The five MTFs and the pose for one frame, off the GUI thread.

    Both measurements run in one worker rather than two: they read the same
    frame, they are reported together, and the window only has to track one
    busy flag - which matters in continuous mode, where a second thread racing
    the first is the easiest way to get two answers out of order.

    The MTF runs FIRST, and not by accident.  Whether the magnification can be
    measured at all depends on whether something is drawn over the centre of
    the frame, and locating the stars is what finds that out - so the MTF's
    answer is available to decide the pose call's `magnification` argument.

    `timing` on the emitted pose records where the milliseconds went, which is
    the only honest answer to "why is this slower than the 6-DOF window".
    """
    done = pyqtSignal(object, object, object)     # pose|None, mtf|None, frame
    failed = pyqtSignal(str)

    def __init__(self, frame, pose_opts, mtf_opts, do_pose=True, do_mtf=True,
                 auto_mag_off=True, build_meta=None, parent=None):
        super().__init__(parent)
        self._frame = frame
        self._pose_opts, self._mtf_opts = dict(pose_opts), dict(mtf_opts)
        self._do_pose, self._do_mtf = bool(do_pose), bool(do_mtf)
        self._auto_mag_off, self._build_meta = bool(auto_mag_off), build_meta
        self.timing = {}

    def run(self):
        pose = mtf = None
        t = time.perf_counter()
        try:
            if self._do_mtf:
                mtf = measure_field_mtf(self._frame, **self._mtf_opts)
        except Exception as e:
            self.failed.emit("mtf: %s: %s" % (type(e).__name__, e)); return
        self.timing["mtf_ms"] = (time.perf_counter() - t) * 1000.0

        opts = dict(self._pose_opts)
        why = ""
        t = time.perf_counter()
        if self._auto_mag_off:
            blocked, why = centre_star_blocks_magnification(mtf, self._build_meta)
            if not blocked and mtf is None and self._build_meta is None:
                # Nothing has looked at this frame: the MTF is switched off and
                # this window did not build it.  Rather than measure a
                # magnification that may be sitting on a target, look at the
                # one patch the answer depends on.
                try:
                    if centre_star_probe(self._frame, **self._mtf_opts):
                        blocked, why = True, "a star was found over the frame centre"
                except Exception:
                    pass                 # no probe, no evidence: measure it
            opts["magnification"] = not blocked
        self.timing["probe_ms"] = (time.perf_counter() - t) * 1000.0

        t = time.perf_counter()
        try:
            if self._do_pose:
                pose = pose_from_image(self._frame, **opts)
        except Exception as e:
            self.failed.emit("pose: %s: %s" % (type(e).__name__, e)); return
        self.timing["pose_ms"] = (time.perf_counter() - t) * 1000.0

        if pose is not None:
            pose["timing"] = dict(self.timing)
            if pose.get("magnification_off"):
                pose["magnification_off_reason"] = why
        self.done.emit(pose, mtf, self._frame)


class BuildWorker(QThread):
    """build_alignment_frame off the GUI thread - the render is a second or so
    at supersample 4, long enough to freeze the window if it ran inline."""
    done = pyqtSignal(object, object)             # frame, meta
    failed = pyqtSignal(str)

    def __init__(self, base, opts, parent=None):
        super().__init__(parent)
        self._base, self._opts = base, dict(opts)

    def run(self):
        try:
            frame, meta = build_alignment_frame(self._base, **self._opts)
        except Exception as e:
            self.failed.emit("%s: %s" % (type(e).__name__, e)); return
        self.done.emit(frame, meta)


class CameraThread(QThread):
    """Continuous grab.  It never measures - measuring stays in MeasureWorker
    so a slow measurement cannot stall the preview."""
    frame_ready = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, source, interval_ms=33, parent=None):
        super().__init__(parent)
        self._source, self._interval = source, interval_ms / 1000.0
        self._running = False

    def run(self):
        self._running = True
        try:
            self._source.open()
        except Exception as e:
            self.failed.emit(str(e)); return
        while self._running:
            try:
                frame = self._source.read()
            except Exception as e:
                self.failed.emit(str(e)); break
            if frame is not None:
                self.frame_ready.emit(frame)
            time.sleep(self._interval)
        self._source.close()

    def stop(self):
        self._running = False
        self.wait(2000)


# =============================================================================
# Preview widget
# =============================================================================
class FramePreview(QLabel):
    """Keeps the frame's aspect ratio and draws both overlays on top.

    The MAPS ROIs are the rectangles slice_for_coord() actually cuts and the
    MTF patches are the ones site_rect() actually crops, both recomputed here
    from the same rules rather than guessed, so neither overlay can drift away
    from what is measured.

    wanted_height() is what stops the container being taller than the picture:
    the window asks for it and caps the group box, so the dark surround is a
    few pixels rather than a few hundred.
    """
    ROI_COLOUR, CENTRE_COLOUR, STAR_COLOUR = "#38bdf8", "#fbbf24", "#c084fc"
    MARGIN = 4                                   # the inset _rescale scales into
    # The shape the box takes before any frame has arrived.  4:3 is the rig's
    # 1280x960, so the empty box is already the size the first frame will want
    # and the layout does not jump when one is opened or built.
    DEFAULT_ASPECT = 4.0 / 3.0
    PLACEHOLDER = ("No frame loaded\n\nFile → Open Image…\nFile → Build Artificial Frame\n"
                   "Camera → Start Live")

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._pix = QPixmap()
        self._aspect = self.DEFAULT_ASPECT
        self._roi = DEFAULT_ROI_SIZE
        self._span = DEFAULT_SPAN_PX
        self._show_roi = True
        self._show_star = True
        self.setScaledContents(False)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet("background:#0f172a; border:1px solid #dde3ea; border-radius:8px; color:#94a3b8;")
        self.setText(self.PLACEHOLDER)

    def set_frame(self, img, roi_size, span_px):
        """img is a 2-D uint8 array."""
        self._roi, self._span = int(roi_size), float(span_px)
        h, w = img.shape[:2]
        self._aspect = w / float(h)
        buf = np.ascontiguousarray(img)
        qimg = QImage(buf.data, w, h, buf.strides[0], QImage.Format_Grayscale8).copy()
        self._pix = QPixmap.fromImage(qimg)
        self.setText(""); self._rescale()

    def set_geometry(self, roi_size, span_px):
        self._roi, self._span = int(roi_size), float(span_px); self._rescale()

    def set_show_roi(self, on):
        self._show_roi = bool(on); self._rescale()

    def set_show_star(self, on):
        self._show_star = bool(on); self._rescale()

    def wanted_height(self):
        """How tall this widget has to be to show the frame at its own aspect
        ratio, at the width it currently has.

        Answered with or without a frame - an empty box takes DEFAULT_ASPECT -
        because a box that is only the right shape once something is in it is
        the inconsistency, not the fix.  None only while the layout has not
        settled enough to have a width.
        """
        w = self.width()
        if w < 8:
            return None
        return int(round((w - self.MARGIN) / self._aspect)) + self.MARGIN

    # -- geometry, mirroring slice_for_coord and site_rect --------------------
    @staticmethod
    def roi_rects(w, h, roi):
        """(label, x, y, w, h) for the four corners and the centre."""
        cy, cx = h // 2 - roi // 2, w // 2 - roi // 2
        return [("1", 0, 0, roi, roi),
                ("2", w - roi, 0, roi, roi),
                ("3", 0, h - roi, roi, roi),
                ("4", w - roi, h - roi, roi, roi),
                ("C", cx, cy, roi, roi)]

    @staticmethod
    def star_rects(w, h, roi, span):
        canvas = canvas_for(span)
        if canvas > min(w, h):
            return []
        centres = site_centres(w, h, roi, canvas)
        return [(k,) + site_rect(centres[k], canvas) for k, _, _ in SITES]

    def _draw_box(self, painter, fm, colour, label, rx, ry, rw, rh, pen_w, tag_below=False):
        painter.setPen(QPen(colour, pen_w)); painter.setBrush(Qt.NoBrush)
        half = pen_w / 2.0
        painter.drawRect(QRectF(rx + half, ry + half, rw - pen_w, rh - pen_w))
        tw, th, pad = fm.horizontalAdvance(label), fm.height(), 4
        ty = ry + rh - pen_w - (th + 2) if tag_below else ry + pen_w
        tag = QRectF(rx + pen_w, ty, tw + 2 * pad, th + 2)
        painter.setPen(Qt.NoPen); painter.setBrush(colour); painter.drawRect(tag)
        painter.setPen(QPen(QColor("#0f172a"))); painter.drawText(tag, Qt.AlignCenter, label)

    def _rescale(self):
        if self._pix.isNull():
            # setPixmap() - even with a null one - clears a QLabel's text, so
            # the placeholder has to be put back or the empty box shows nothing
            self.setPixmap(QPixmap()); self.setText(self.PLACEHOLDER); return
        r = self.contentsRect()
        if r.width() < 8 or r.height() < 8: return
        scaled = self._pix.scaled(r.width() - self.MARGIN, r.height() - self.MARGIN,
                                  Qt.KeepAspectRatio, Qt.SmoothTransformation)
        pw, ph = self._pix.width(), self._pix.height()
        if (self._show_roi or self._show_star) and self._roi > 0:
            sx, sy = scaled.width() / float(pw), scaled.height() / float(ph)
            painter = QPainter(scaled)
            painter.setRenderHint(QPainter.Antialiasing, True)
            pen_w = 3
            font = QFont("Arial", 13); font.setBold(True); painter.setFont(font)
            fm = painter.fontMetrics()
            if self._show_roi:
                for label, x, y, rw, rh in self.roi_rects(pw, ph, self._roi):
                    colour = QColor(self.CENTRE_COLOUR if label == "C" else self.ROI_COLOUR)
                    self._draw_box(painter, fm, colour, label,
                                   int(x * sx), int(y * sy),
                                   max(1, int(rw * sx)), max(1, int(rh * sy)), pen_w)
            if self._show_star:
                colour = QColor(self.STAR_COLOUR)
                for label, x, y, rw, rh in self.star_rects(pw, ph, self._roi, self._span):
                    self._draw_box(painter, fm, colour, label,
                                   int(x * sx), int(y * sy),
                                   max(1, int(rw * sx)), max(1, int(rh * sy)), 2,
                                   tag_below=True)
            painter.end()
        self.setPixmap(scaled)

    def resizeEvent(self, e):
        super().resizeEvent(e); self._rescale()

    def showEvent(self, e):
        super().showEvent(e); self._rescale()


# =============================================================================
# The MTF curves
# =============================================================================
# Five series, one per ROI, in SITES order.  The hues are the first five slots
# of the reference categorical palette, assigned in fixed order and never
# cycled, and they pass the lightness, chroma, CVD-separation and
# normal-vision checks on the adjacent pairlist that a line chart uses
# (worst adjacent CVD dE 9.1, worst adjacent normal-vision dE 19.6).  Three of
# them sit under 3:1 against a white surface, which obliges relief: the
# Per-ROI table directly above the plot is the table view that provides it,
# and each series also carries its own marker, so identity never rests on
# colour alone.
SERIES_COLOURS = ("#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4")
SERIES_MARKERS = ("o", "s", "^", "D", "v")
INK_PRIMARY, INK_SECONDARY, INK_MUTED = "#0b0b0b", "#52514e", "#8a8983"
GRID_INK, SURFACE = "#e6e6e3", "#ffffff"


def build_mtf_figure(mtf, width_in=6.2, height_in=4.2, dpi=100, base_font=9.0):
    """The five median MTF curves, as a matplotlib figure.

    One line per ROI against spatial frequency out to Nyquist.  No title: the
    panel above names it, and a figure dropped into a paper carries its caption
    instead - which is also why the fonts, the hairline grid and the legend are
    sized to survive being saved at 300 dpi rather than tuned to the panel.
    """
    from matplotlib.figure import Figure

    p = mtf["params"]
    pitch_mm = p["pitch_mm"]
    nyq_lpmm = 0.5 / pitch_mm
    read_lpmm = p["read_lpmm"]

    fig = Figure(figsize=(width_in, height_in), dpi=dpi, facecolor=SURFACE)
    ax = fig.add_subplot(111)
    ax.set_facecolor(SURFACE)

    by = {r["key"]: r for r in mtf["locations"]}
    drawn = 0
    for i, (key, label, _hint) in enumerate(SITES):
        r = by.get(key)
        if r is None or r.get("mtf_curve") is None:
            continue
        f_lpmm = r["f_cy_px"] / pitch_mm
        keep = f_lpmm <= nyq_lpmm * 1.001
        x, y = f_lpmm[keep], np.asarray(r["mtf_curve"])[keep]
        every = max(1, len(x) // 7)
        ax.plot(x, y, color=SERIES_COLOURS[i % len(SERIES_COLOURS)],
                linewidth=2.0, solid_capstyle="round", solid_joinstyle="round",
                marker=SERIES_MARKERS[i % len(SERIES_MARKERS)], markersize=4.5,
                markevery=(i * every // len(SITES), every),
                markeredgecolor=SURFACE, markeredgewidth=0.8,
                label="%-13s %.3f" % (label, r["mtf_at_read"]), zorder=3)
        drawn += 1

    # The read frequency is a threshold, not a gridline, so it is drawn as one
    # thin muted rule with its own label rather than another grid step.
    if read_lpmm <= nyq_lpmm:
        ax.axvline(read_lpmm, color=INK_MUTED, linewidth=1.0, zorder=2)
        ax.annotate("read %g lp/mm" % read_lpmm, xy=(read_lpmm, 1.0),
                    xytext=(4, -2), textcoords="offset points",
                    ha="left", va="top", fontsize=base_font - 1,
                    color=INK_SECONDARY)

    ax.set_xlim(0.0, nyq_lpmm)
    ax.set_ylim(0.0, 1.02)
    ax.set_xlabel("spatial frequency  (lp/mm at the sensor)",
                  fontsize=base_font + 1, color=INK_PRIMARY)
    ax.set_ylabel("MTF", fontsize=base_font + 1, color=INK_PRIMARY)
    ax.grid(True, which="major", color=GRID_INK, linewidth=0.8, linestyle="-")
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID_INK); ax.spines[side].set_linewidth(0.8)
    ax.tick_params(labelsize=base_font, colors=INK_SECONDARY, length=3, width=0.8)
    for lab in ax.get_xticklabels() + ax.get_yticklabels():
        lab.set_color(INK_SECONDARY)

    if drawn:
        leg = ax.legend(loc="upper right", fontsize=base_font - 0.5,
                        title="MTF @ %g lp/mm" % read_lpmm,
                        frameon=True, framealpha=1.0, edgecolor=GRID_INK,
                        facecolor=SURFACE, handlelength=1.8, borderpad=0.6,
                        labelspacing=0.35, prop={"family": "monospace",
                                                 "size": base_font - 0.5})
        leg.set_zorder(4)
        # the swatch carries identity; the text stays ink
        for t in leg.get_texts():
            t.set_color(INK_SECONDARY)
        leg.get_title().set_color(INK_PRIMARY)
        leg.get_title().set_fontsize(base_font - 0.5)
    else:
        ax.text(0.5, 0.5, "no MTF measured", transform=ax.transAxes,
                ha="center", va="center", fontsize=base_font + 1, color=INK_MUTED)

    fig.tight_layout(pad=0.6)
    return fig


class MtfPlot(QLabel):
    """The figure above, rendered to a pixmap and kept in step with the panel.

    Re-rendered on a timer rather than on every resize event, because a
    matplotlib draw is ~80 ms and a drag would otherwise queue dozens of them.
    """

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._mtf = None
        self._fig = None
        self.setAlignment(Qt.AlignCenter)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.setMinimumHeight(220)
        self.setStyleSheet("background:#ffffff; border:1px solid #dde3ea; "
                           "border-radius:8px; color:#8a8983;")
        self.setText("Run a measurement to plot the curves.")
        self._timer = QTimer(self); self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._render)

    def set_data(self, mtf):
        self._mtf = mtf
        if mtf is None:
            self._fig = None
            self.setPixmap(QPixmap())
            self.setText("Run a measurement to plot the curves.")
            return
        self._render()

    def figure(self, width_in=7.0, height_in=4.6, dpi=300, base_font=9.0):
        """A fresh figure at publication size - what Save MTF Plot writes."""
        if self._mtf is None:
            return None
        return build_mtf_figure(self._mtf, width_in, height_in, dpi, base_font)

    def _render(self):
        if self._mtf is None:
            return
        w, h = max(240, self.width()), max(180, self.height())
        dpi = 100.0
        try:
            from matplotlib.backends.backend_agg import FigureCanvasAgg
            fig = build_mtf_figure(self._mtf, w / dpi, h / dpi, dpi)
            canvas = FigureCanvasAgg(fig); canvas.draw()
            buf = np.asarray(canvas.buffer_rgba())
        except Exception as e:                       # a plot is never worth a crash
            self.setText("could not draw the curves: %s" % e); return
        self._fig = fig
        img = QImage(buf.tobytes(), buf.shape[1], buf.shape[0],
                     buf.shape[1] * 4, QImage.Format_RGBA8888)
        self.setText(""); self.setPixmap(QPixmap.fromImage(img))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self._mtf is not None:
            self._timer.start(120)


# =============================================================================
# Settings - grouped by the menu they belong to
# =============================================================================
class SettingsDialog(QDialog):
    """The settings for one menu.  `page` picks which.

    Every parameter in the application is in exactly one of these, reached from
    the menu whose work it affects - Camera for what the camera and the frame
    builder do, MAPS Algo for the pose, MTF Algo for the MTF.  One class rather
    than three so the widget building, the defaults and the read-back stay in
    one place; the pages that are not shown simply are not built.

    The dialog edits a copy and hands it back on OK, so Cancel really cancels.
    """
    TITLES = {"camera": "Camera & Frame", "maps": "MAPS Algorithm",
              "mtf": "MTF Algorithm"}

    def __init__(self, settings, page="camera", parent=None):
        super().__init__(parent)
        self.page = page
        self.setWindowTitle(self.TITLES.get(page, "Settings"))
        self.setMinimumWidth(560)
        self._s = dict(settings)

        v = QVBoxLayout(self); v.setContentsMargins(14, 14, 14, 14); v.setSpacing(10)
        v.addWidget({"camera": self._camera_page,
                     "maps": self._dof_tab,
                     "mtf": self._mtf_tab}[page](), 1)

        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel
                              | QDialogButtonBox.RestoreDefaults)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        bb.button(QDialogButtonBox.RestoreDefaults).clicked.connect(self._restore)
        v.addWidget(bb)
        if page == "mtf":
            self._sync_hint()

    def _camera_page(self):
        """The camera and what it is pointed at - including the artificial
        frame, which is this application's stand-in for a camera."""
        w = QWidget(); v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0); v.setSpacing(10)
        v.addWidget(self._camera_tab()); v.addWidget(self._target_tab())
        v.addStretch(1)
        return w

    # -- small builders ------------------------------------------------------
    @staticmethod
    def _spin(lo, hi, step, decimals, value, tip=None):
        s = QDoubleSpinBox(); s.setRange(lo, hi); s.setSingleStep(step)
        s.setDecimals(decimals); s.setValue(float(value))
        if tip: s.setToolTip(tip)
        return s

    @staticmethod
    def _page(title=None):
        w = QGroupBox(title) if title else QWidget()
        f = QFormLayout(w)
        f.setContentsMargins(16, 16 if title else 8, 16, 14)
        f.setSpacing(10)
        f.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        return w, f

    # -- tabs ----------------------------------------------------------------
    def _dof_tab(self):
        w, f = self._page(); s = self._s
        self.spin_roi = QSpinBox(); self.spin_roi.setRange(64, 1024)
        self.spin_roi.setValue(int(s["roi_size"]))
        self.spin_roi.setToolTip("Side of the five ROIs slice_for_coord cuts: four corners\n"
                                 "and the centre. 215 px is the rig's.")
        f.addRow("ROI size (px)", self.spin_roi)

        self.combo_bit = QComboBox()
        for b in SCALE_BITS: self.combo_bit.addItem(str(b), b)
        bit = int(s["scale_bit"])
        self.combo_bit.setCurrentIndex(SCALE_BITS.index(bit) if bit in SCALE_BITS
                                       else SCALE_BITS.index(10))
        self.combo_bit.setToolTip("Code width DataProcessing2 decodes the absolute scale with.")
        f.addRow("Scale bit", self.combo_bit)

        self.chk_flip = QCheckBox("Flip profile")
        self.chk_flip.setChecked(bool(s["flip"]))
        self.chk_flip.setToolTip("flip=True in pose_from_image - the rig's default.")
        f.addRow(self.chk_flip)

        self.chk_patch = QCheckBox("Patch shipped bugs")
        self.chk_patch.setChecked(bool(s["patch_bugs"]))
        self.chk_patch.setToolTip("Work around the ys[0] and DataProcessing2 arity bugs\n"
                                  "in CalcPosition.py (see Help → Conventions && Caveats).\n"
                                  "Leave on unless you are comparing against the rig.")
        f.addRow(self.chk_patch)

        self.chk_auto_mag = QCheckBox("Skip magnification when the centre is covered")
        self.chk_auto_mag.setChecked(bool(s["auto_mag_off"]))
        self.chk_auto_mag.setToolTip(
            "The magnification is center_pitch / 8, and center_pitch comes from an\n"
            "FFT of the top-left 128x128 of the centre ROI. With an MTF star drawn\n"
            "over that window the FFT still finds a peak, so the number comes back\n"
            "looking plausible and meaning nothing.\n\n"
            "On: when a star is known to be there - because this window built the\n"
            "frame, or because the MTF located one - the centre FFT is not run and\n"
            "the magnification reports 'off' instead of a wrong number.\n"
            "Off: always measure it, exactly as the rig does.\n\n"
            "Either way X, Y, Z, Tx, Ty, Tz and the error code are unchanged: they\n"
            "are built from the four corner ROIs and never touch the centre.")
        f.addRow(self.chk_auto_mag)

        note = QLabel("The profile extractor — the rig's own or the vectorised twin — "
                      "is File → Computation Method, because it changes nothing but the time.")
        note.setProperty("muted", True); note.setWordWrap(True)
        f.addRow(note)
        return w

    def _mtf_tab(self):
        w, f = self._page(); s = self._s

        self.chk_mtf = QCheckBox("Measure the MTF")
        self.chk_mtf.setChecked(bool(s["measure_mtf"]))
        self.chk_mtf.setToolTip("Off leaves this window doing exactly what MAPS_6DOF_GUI-1.0.py does.")
        f.addRow(self.chk_mtf)

        self.spin_span = self._spin(80.0, 900.0, 10.0, 1, s["span_px"],
            "Tip-to-tip length of the star. 270 px is the 2.70 mm pattern at the\n"
            "tester's 0.01 mm = 1 px scale. It sets the patch size too:\n"
            "patch = span + 2 x max(12, 0.12 x span/2).")
        self.spin_span.valueChanged.connect(self._sync_hint)
        f.addRow("Pattern span (px)", self.spin_span)

        self.spin_rot = self._spin(-45.0, 45.0, 0.5, 2, s["rot_deg"],
            "Rotation of the pattern as drawn: arms at k x 45 deg plus this.\n"
            "-5 deg is the Batugem sheet. It is what the star is DRAWN with;\n"
            "each site's rotation is then measured back off the image.")
        f.addRow("Rotation (deg)", self.spin_rot)

        self.spin_hw = self._spin(4.0, 60.0, 1.0, 1, s["half_width"],
            "Half width of the slanted rectangle scanned across each edge.\n"
            "12 px is the 0.24 mm box drawn on the pattern sheet at 100 px/mm.\n"
            "It also sets the ESF's extent: +/- this, binned at 0.25 px.")
        self.spin_hw.valueChanged.connect(self._sync_hint)
        f.addRow("ROI half width (px)", self.spin_hw)

        self.spin_len_rad = self._spin(20.0, 400.0, 5.0, 1, s["roi_len_radial"],
            "Cap on the scanned length of the eight radial edges - the ones that\n"
            "run through the centre of the star. 116 px is the 1.16 mm box.")
        f.addRow("ROI length, radial (px)", self.spin_len_rad)

        self.spin_len_off = self._spin(20.0, 400.0, 5.0, 1, s["roi_len_offset"],
            "The same cap for the eight offset edges, one bar width out.\n"
            "79 px is the 0.79 mm box; they reach less far than the radial ones\n"
            "because near the hub they are buried in the neighbouring arm.")
        f.addRow("ROI length, offset (px)", self.spin_len_off)

        self.spin_pitch = self._spin(0.5, 20.0, 0.1, 3, s["pitch_um"],
            "Sensor pitch, used only to convert cy/px to lp/mm.\n"
            "2.2 um is the sensor the simulation is written against.")
        self.spin_pitch.valueChanged.connect(self._sync_hint)
        f.addRow("Pixel pitch (um)", self.spin_pitch)

        self.spin_read = self._spin(1.0, 600.0, 5.0, 1, s["read_lpmm"],
            "Where the MTF is read - the number the panels report, as\n"
            "Pattern_MTF_comparison_260915.py reads it. MTF50 is measured too\n"
            "and goes into every saved result.")
        self.spin_read.valueChanged.connect(self._sync_hint)
        f.addRow("Read frequency (lp/mm)", self.spin_read)

        self.chk_locate = QCheckBox("Locate each star")
        self.chk_locate.setChecked(bool(s["locate"]))
        self.chk_locate.setToolTip("On: batugem_locate finds the centre and rotation of every\n"
                                   "patch from the image alone - what a real frame needs, and\n"
                                   "about 15 ms of the 30 ms a site costs.\n"
                                   "Off: the nominal geometry is trusted. Only safe on a frame\n"
                                   "this window built itself.")
        f.addRow(self.chk_locate)

        self.lbl_hint = QLabel("—"); self.lbl_hint.setWordWrap(True)
        f.addRow(self.lbl_hint)
        f.addRow(self._fourier_group())
        return w

    def _fourier_group(self):
        """The transform stage's own two parameters.

        mtf_from_esf takes exactly these - `bin_px` and `zero_pad` - and
        nothing else.  The Hann apodisation and the 0.2 floor on the
        sinc correction are written into the study script's body rather than
        its signature, so they are reported here as fixed rather than offered
        as controls that this window cannot honestly provide.
        """
        g, f = self._page("Fourier transform"); s = self._s

        self.spin_bin = self._spin(0.05, 1.0, 0.05, 3, s["esf_bin_px"],
            "Width of the ESF bins, in px, and therefore the sample spacing the\n"
            "FFT is told about - it is passed to esf_from_roi and mtf_from_esf\n"
            "together, so the frequency axis stays true.\n\n"
            "0.25 px is ISO 12233:2023's 4x oversampled e-SFR binning. Smaller\n"
            "resolves the ESF more finely but puts fewer pixels in each bin;\n"
            "larger coarsens the transform and lowers the ESF's own Nyquist.")
        self.spin_bin.valueChanged.connect(self._sync_hint)
        f.addRow("ESF bin width (px)", self.spin_bin)

        self.spin_pad = QSpinBox(); self.spin_pad.setRange(1, 64)
        self.spin_pad.setValue(int(s["zero_pad"]))
        self.spin_pad.setToolTip(
            "Zero-padding factor: the FFT is run over bins x this many samples.\n"
            "It adds no information - it interpolates the frequency grid, so\n"
            "MTF50 and the read frequency are taken off a fine axis instead of\n"
            "a coarse one. 1 is no padding, and on a ROI this short that costs\n"
            "several percent of MTF50 on its own. 8 is the study script's.")
        self.spin_pad.valueChanged.connect(self._sync_hint)
        f.addRow("Zero-pad factor", self.spin_pad)

        self.lbl_ft = QLabel("—"); self.lbl_ft.setWordWrap(True)
        f.addRow(self.lbl_ft)

        fixed = QLabel("Fixed inside the measurement chain: Hann apodisation centred on the LSF "
                       "centroid, and the sinc(f·bin)·sinc(2f·bin) correction for the binning and "
                       "central-difference transfer functions, discarded below 0.2. Changing "
                       "those means editing the study script.")
        fixed.setProperty("muted", True); fixed.setWordWrap(True)
        f.addRow(fixed)
        return g

    def _target_tab(self):
        w, f = self._page("Artificial frame"); s = self._s

        row = QHBoxLayout(); row.setSpacing(6)
        self.edit_base = QLineEdit(s.get("base_image", ""))
        btn = QPushButton("Browse…"); btn.setObjectName("secondary"); btn.setMaximumWidth(100)
        btn.clicked.connect(self._browse_base)
        row.addWidget(self.edit_base, 1); row.addWidget(btn)
        holder = QWidget(); holder.setLayout(row)
        f.addRow("Base frame", holder)

        # Defocus is deliberately NOT here.  It is the one parameter that gets
        # swept rather than set, so it lives beside the Measure button where it
        # can be turned without opening a dialog - and only there, because a
        # control in two places is what this window has been getting rid of.

        self.spin_snr = self._spin(0.0, 80.0, 1.0, 1, s["snr_db"],
            "Gaussian noise added after sampling, to the whole frame - where a\n"
            "sensor adds it, and the scale gets its share. 0 turns it off.")
        self.spin_snr.setSpecialValueText("off (noise free)")
        f.addRow("Noise SNR (dB)", self.spin_snr)

        self.spin_contrast = self._spin(1.2, 40.0, 0.5, 2, s["contrast"],
            "Bar : field brightness ratio. 4:1 is the low-contrast target of\n"
            "the ISO 12233:2023 e-SFR star. The MTF is contrast-normalised,\n"
            "so this changes how the frame LOOKS and how much the noise costs,\n"
            "not the MTF.")
        f.addRow("Contrast ratio", self.spin_contrast)

        self.spin_ss = QSpinBox(); self.spin_ss.setRange(1, 8)
        self.spin_ss.setValue(int(s["supersample"]))
        self.spin_ss.setToolTip("Rendering oversampling. 4 is what the study script sweeps at;\n"
                                "8 is slower and visibly cleaner on the tips.")
        f.addRow("Supersample", self.spin_ss)

        self.chk_centre = QCheckBox("Place a star at the frame centre")
        self.chk_centre.setChecked(bool(s["place_centre"]))
        self.chk_centre.setToolTip("On: five MTF sites, and the magnification is skipped.\n"
                                   "Off: four MTF sites and a real magnification.\n"
                                   "X, Y, Z, Tx, Ty, Tz are unaffected either way.")
        f.addRow(self.chk_centre)

        note = QLabel("The target is drawn sharp; the noise above and the <b>Defocus σ</b> beside "
                      "the Measure button are applied to the whole field afterwards, so the scale "
                      "blurs with the stars. The centre star costs the magnification reading and "
                      "nothing else — the six DOF numbers come from the four corner ROIs, which no "
                      "star touches. Pattern span and rotation live in MTF Algo → MTF Settings, so "
                      "the target is drawn with the same numbers it is measured with.")
        note.setProperty("muted", True); note.setWordWrap(True)
        f.addRow(note)
        return w

    def _camera_tab(self):
        w, f = self._page("Camera"); s = self._s
        self.combo_backend = QComboBox()
        for key, label in CAMERA_BACKENDS: self.combo_backend.addItem(label, key)
        self._write(self.combo_backend, s["camera_backend"])
        self.combo_backend.setToolTip("Where Camera → Start Live grabs from.")
        f.addRow("Camera", self.combo_backend)

        self.edit_serial = QLineEdit(str(s["basler_serial"] or ""))
        self.edit_serial.setPlaceholderText("empty = first Basler camera found")
        self.edit_serial.setToolTip("Serial number of the Basler camera to open.")
        f.addRow("Basler serial", self.edit_serial)
        self.chk_exp_auto = QCheckBox("Auto exposure (Continuous)")
        self.chk_exp_auto.setChecked(bool(s["basler_exposure_auto"]))
        f.addRow("", self.chk_exp_auto)
        self.spin_exposure = self._spin(10.0, 1000000.0, 100.0, 0, s["basler_exposure_us"],
                                        "ExposureTime in µs; used when auto exposure is off.")
        f.addRow("Exposure (µs)", self.spin_exposure)
        self.chk_gain_auto = QCheckBox("Auto gain (Continuous)")
        self.chk_gain_auto.setChecked(bool(s["basler_gain_auto"]))
        f.addRow("", self.chk_gain_auto)
        self.spin_gain = self._spin(0.0, 48.0, 0.5, 2, s["basler_gain_db"],
                                    "Gain in dB; used when auto gain is off. "
                                    "Clamped to the camera's own range.")
        f.addRow("Gain (dB)", self.spin_gain)

        self.spin_cam = QSpinBox(); self.spin_cam.setRange(0, 15)
        self.spin_cam.setValue(int(s["camera_index"]))
        f.addRow("OpenCV device index", self.spin_cam)

        def sync(*_):
            basler = self.combo_backend.currentData() == "basler"
            for wd in (self.edit_serial, self.chk_exp_auto, self.chk_gain_auto):
                wd.setEnabled(basler)
            self.spin_exposure.setEnabled(basler and not self.chk_exp_auto.isChecked())
            self.spin_gain.setEnabled(basler and not self.chk_gain_auto.isChecked())
            self.spin_cam.setEnabled(not basler)
        self.combo_backend.currentIndexChanged.connect(sync)
        self.chk_exp_auto.toggled.connect(sync)
        self.chk_gain_auto.toggled.connect(sync)
        sync()

        note = QLabel("The Basler camera is opened in Mono8 (the pose code is 8-bit only). "
                      "Changes apply the next time Live is started.")
        note.setProperty("muted", True); note.setWordWrap(True)
        f.addRow(note)
        return w

    # -- behaviour -----------------------------------------------------------
    def _browse_base(self):
        start = os.path.dirname(self.edit_base.text()) or HERE
        if not os.path.isdir(start): start = HERE
        path, _ = QFileDialog.getOpenFileName(self, "Base frame", start,
                                              "Images (*.bmp *.png *.jpg *.jpeg *.tif *.tiff);;All files (*)")
        if path: self.edit_base.setText(path)

    def _sync_hint(self, *_):
        """The derived numbers, and the two ways these parameters go wrong.

        Both failures are quiet ones - the measurement still returns, with
        fewer edges or with a star painted over - so they are reported here,
        while the parameter that causes them is still under the cursor.
        """
        pitch_mm = float(self.spin_pitch.value()) / 1000.0
        read = float(self.spin_read.value())
        span = float(self.spin_span.value())
        hw = float(self.spin_hw.value())
        canvas = canvas_for(span)
        try:
            bar = bar_width_px(span)
        except Exception as e:                      # the study script is missing
            self.lbl_hint.setText("cannot load %s: %s" % (STAR_SIM_FILE, e))
            self.lbl_hint.setStyleSheet("color:#b91c1c; font-size:12px;")
            return

        bits = ["read %.0f lp/mm = %.4f cy/px" % (read, read * pitch_mm),
                "Nyquist %.0f lp/mm" % (0.5 / pitch_mm),
                "patch %d px" % canvas,
                "bar %.1f px" % bar,
                "ESF bin %.3g px" % float(self.spin_bin.value())]
        warn = []
        if read * pitch_mm > 0.5:
            warn.append("the read frequency is above Nyquist")
        if hw >= bar:
            warn.append("ROI half width %.1f px ≥ bar width %.1f px — the eight offset "
                        "edges have no clean step and will drop out" % (hw, bar))
        frame = getattr(self.parent(), "_frame", None)
        if frame is not None:
            h, w = frame.shape[:2]
            if canvas > min(h, w):
                warn.append("the patch does not fit in this frame")
            else:
                # the ROI size is a MAPS setting and lives on another page, so
                # it comes from the settings copy rather than from a widget
                hit = site_collisions(w, h, int(self._s["roi_size"]), canvas)
                if hit:
                    warn.append("patches overlap (%s) — one star is stamped over another"
                                % ", ".join("%s/%s" % p for p in hit))
        text = "  ·  ".join(bits)
        if warn:
            text += "<br><b>%s</b>" % "; ".join(warn)
        self.lbl_hint.setText(text)
        self.lbl_hint.setStyleSheet("color:%s; font-size:12px;"
                                    % ("#b45309" if warn else "#64748b"))
        self._sync_fourier(hw, pitch_mm)

    def _sync_fourier(self, half_width, pitch_mm):
        """What the two transform parameters work out to.

        Every number here is derived, not set: the bin count is what
        esf_from_roi will make, the FFT length and the frequency step are what
        mtf_from_esf will use, and the ESF Nyquist is the ceiling the whole
        curve lives under.  They are the reason to change either control.
        """
        if not hasattr(self, "spin_bin"):
            return
        bin_px = float(self.spin_bin.value())
        pad = int(self.spin_pad.value())
        nb = int(2.0 * half_width / bin_px)          # esf_from_roi's own rule
        n_fft = int(nb * pad)
        df = 1.0 / (n_fft * bin_px) if n_fft and bin_px else float("inf")
        esf_nyq = 0.5 / bin_px
        sensor_nyq = 0.5

        bits = ["%.3g× oversampled" % (1.0 / bin_px),
                "%d ESF bins" % nb,
                "FFT over %d" % n_fft,
                "step %.4f cy/px = %.2f lp/mm" % (df, df / pitch_mm),
                "ESF Nyquist %.2f cy/px" % esf_nyq]
        warn = []
        if abs(bin_px - DEFAULT_ESF_BIN_PX) > 1e-9:
            warn.append("ISO 12233 specifies 4× oversampling (0.25 px); this is %.3g×"
                        % (1.0 / bin_px))
        if nb < 32:
            warn.append("only %d bins — too few samples for a usable transform; "
                        "raise the ROI half width or lower the bin width" % nb)
        if esf_nyq <= sensor_nyq:
            warn.append("the ESF grid tops out at %.2f cy/px, at or below the sensor's own "
                        "0.5 — the curve cannot reach Nyquist" % esf_nyq)
        if pad < 2:
            warn.append("no zero padding — MTF50 is read off a %.4f cy/px grid and will "
                        "be several percent out" % df)
        text = "  ·  ".join(bits)
        if warn:
            text += "<br><b>%s</b>" % "; ".join(warn)
        self.lbl_ft.setText(text)
        self.lbl_ft.setStyleSheet("color:%s; font-size:12px;"
                                  % ("#b45309" if warn else "#64748b"))

    # Each row says how one setting is written to its widget and read back.
    # Only the widgets this page built exist, so both directions walk the same
    # table and skip what is not there - which is what keeps three dialogs from
    # needing three copies of this.
    def _bindings(self):
        return {
            "roi_size": ("spin_roi", int),
            "scale_bit": ("combo_bit", int),
            "flip": ("chk_flip", bool),
            "patch_bugs": ("chk_patch", bool),
            "auto_mag_off": ("chk_auto_mag", bool),
            "measure_mtf": ("chk_mtf", bool),
            "span_px": ("spin_span", float),
            "rot_deg": ("spin_rot", float),
            "half_width": ("spin_hw", float),
            "roi_len_radial": ("spin_len_rad", float),
            "roi_len_offset": ("spin_len_off", float),
            "pitch_um": ("spin_pitch", float),
            "read_lpmm": ("spin_read", float),
            "locate": ("chk_locate", bool),
            "esf_bin_px": ("spin_bin", float),
            "zero_pad": ("spin_pad", int),
            "base_image": ("edit_base", str),
            "sigma_px": ("spin_sigma", float),
            "snr_db": ("spin_snr", float),
            "contrast": ("spin_contrast", float),
            "supersample": ("spin_ss", int),
            "place_centre": ("chk_centre", bool),
            "camera_index": ("spin_cam", int),
            "camera_backend": ("combo_backend", str),
            "basler_serial": ("edit_serial", str),
            "basler_exposure_auto": ("chk_exp_auto", bool),
            "basler_exposure_us": ("spin_exposure", float),
            "basler_gain_auto": ("chk_gain_auto", bool),
            "basler_gain_db": ("spin_gain", float),
        }

    @staticmethod
    def _read(widget, cast):
        if isinstance(widget, QComboBox):  return cast(widget.currentData())
        if isinstance(widget, QCheckBox):  return bool(widget.isChecked())
        if isinstance(widget, QLineEdit):  return widget.text()
        return cast(widget.value())

    @staticmethod
    def _write(widget, value):
        if isinstance(widget, QComboBox):
            i = widget.findData(value)
            widget.setCurrentIndex(i if i >= 0 else 0)
        elif isinstance(widget, QCheckBox): widget.setChecked(bool(value))
        elif isinstance(widget, QLineEdit): widget.setText(str(value))
        else: widget.setValue(value)

    def _restore(self):
        """Back to the tester's own numbers - only this page's, and never the
        paths, which are where the user keeps their own files."""
        for key, (name, _cast) in self._bindings().items():
            w = getattr(self, name, None)
            if w is not None and key in DEFAULTS and DEFAULTS[key] is not None:
                self._write(w, DEFAULTS[key])
        if self.page == "mtf":
            self._sync_hint()

    def values(self):
        s = dict(self._s)
        for key, (name, cast) in self._bindings().items():
            w = getattr(self, name, None)
            if w is not None:
                s[key] = self._read(w, cast)
        return s


# =============================================================================
# Main window
# =============================================================================
class AlignmentWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.setFixedSize(WIN_W, WIN_H)
        self._settings = load_settings()
        self._source = None            # current FrameSource
        self._settings_dlg = None      # the open settings dialog, fed live auto values
        self._frame = None             # last frame handed to the measurement
        self._pose = None              # last successful pose dict
        self._mtf = None               # last successful field-MTF dict
        self._build_meta = None        # meta of the last built frame
        self._worker = None
        self._builder = None
        self._camera_thread = None
        self._busy = False
        self._continuous = False
        self._t0 = self._t_build = time.time()
        self._build_menu_bar(); self._build_central()
        self._apply_settings()
        self.statusBar().showMessage("Ready. File → Open Image, File → Build Artificial Frame, "
                                     "or Camera → Start Live.")

    # ---------------------------------------------------------------- menu --
    def _build_menu_bar(self):
        """Five menus, split by what they act on rather than by what they are.

        File is the frame and the files that come out of it; Camera is where a
        frame comes from, real or built; MAPS Algo and MTF Algo each own one
        measurement and its settings; Help explains the numbers.  Every action
        and every parameter appears exactly once.
        """
        mb = QMenuBar(self); self.setMenuBar(mb)

        # -- File: get a frame in, get files out -----------------------------
        fm = mb.addMenu("File")
        a = QAction("Open Image…", self); a.setShortcut("Ctrl+O")
        a.triggered.connect(self.browse_image); fm.addAction(a)
        a = QAction("Build Artificial Frame", self); a.setShortcut("Ctrl+G")
        a.setToolTip("Stamp the Batugem star into the base frame at the five sites,\n"
                     "then apply the camera's defocus and noise to the whole field.")
        a.triggered.connect(self.build_frame); fm.addAction(a)
        fm.addSeparator()
        self.act_save_frame = QAction("Save Artificial Frame…", self)
        self.act_save_frame.setEnabled(False)
        self.act_save_frame.triggered.connect(self.save_frame); fm.addAction(self.act_save_frame)
        self.act_save = QAction("Save Result…", self); self.act_save.setShortcut("Ctrl+S")
        self.act_save.setEnabled(False); self.act_save.triggered.connect(self.save_result)
        fm.addAction(self.act_save)
        self.act_save_plot = QAction("Save MTF Plot…", self)
        self.act_save_plot.setEnabled(False)
        self.act_save_plot.setToolTip("The five curves at publication size — PNG, SVG or PDF.")
        self.act_save_plot.triggered.connect(self.save_plot); fm.addAction(self.act_save_plot)
        fm.addSeparator()
        a = QAction("Exit", self); a.triggered.connect(self.close); fm.addAction(a)

        # -- Camera: where a frame comes from, real or built ------------------
        cm = mb.addMenu("Camera")
        self.act_live = QAction("Start Live", self); self.act_live.setShortcut("Ctrl+L")
        self.act_live.triggered.connect(self.toggle_live); cm.addAction(self.act_live)
        cm.addSeparator()
        a = QAction("Camera && Frame Settings…", self)
        a.setToolTip("The device, and the artificial frame it stands in for:\n"
                     "base frame, contrast, supersample, centre star, and the\n"
                     "defocus and noise applied to the whole field.")
        a.triggered.connect(lambda: self.show_settings("camera")); cm.addAction(a)

        # -- MAPS Algo: the pose --------------------------------------------
        mm = mb.addMenu("MAPS Algo")
        a = QAction("MAPS Settings…", self)
        a.triggered.connect(lambda: self.show_settings("maps")); mm.addAction(a)
        mm.addSeparator()
        # Which profile extractor runs.  Both compute the same six numbers;
        # they differ only in how profile_fft.GetProfile spends its time, so
        # this is a menu choice rather than a setting.
        pm = mm.addMenu("Computation Method")
        self._method_group = QActionGroup(self); self._method_group.setExclusive(True)
        self.act_method_original = QAction("Original (rig algorithm)", self, checkable=True)
        self.act_method_original.setToolTip(
            "profile_fft.GetProfile exactly as the rig runs it. ~113 ms per frame.")
        self.act_method_fast = QAction("Fast (vectorised, ~10x)", self, checkable=True)
        self.act_method_fast.setToolTip(
            "extract_pose.fast_getprofile - the same arithmetic with the sampling\n"
            "loop vectorised. ~11 ms per frame; verified bit-identical output.")
        for a2 in (self.act_method_original, self.act_method_fast):
            self._method_group.addAction(a2); pm.addAction(a2)
        (self.act_method_fast if self._settings.get("fast_method")
         else self.act_method_original).setChecked(True)
        self._method_group.triggered.connect(self._on_method_changed)
        a = QAction("Compare Both Methods…", self)
        a.setToolTip("Run the loaded frame through both and report the timing and\n"
                     "the difference in all six numbers.")
        a.triggered.connect(self.compare_methods); mm.addAction(a)

        # -- MTF Algo: the five curves ---------------------------------------
        tm = mb.addMenu("MTF Algo")
        a = QAction("MTF Settings…", self)
        a.triggered.connect(lambda: self.show_settings("mtf")); tm.addAction(a)

        hm = mb.addMenu("Help")
        a = QAction("About", self); a.triggered.connect(self.show_about); hm.addAction(a)
        a = QAction("Conventions && Caveats", self); a.triggered.connect(self.show_conventions); hm.addAction(a)

    # ------------------------------------------------------------- central --
    def _build_central(self):
        # Stylesheet lifted from MAPS_6DOF_GUI-1.0.py, itself from
        # Camera_calibration_GUI-2.0.py, so the family stays one family.
        self.setStyleSheet("""
            QMainWindow, QDialog { background-color: #f3f5f7; }
            QWidget { font-family: 'Arial'; font-size: 13px; color: #0f172a; }
            QLabel { font-family: 'Arial'; font-size: 13px; color: #0f172a; }
            QLabel[muted="true"] { color: #64748b; font-size: 12px; }
            QLabel[cap="true"]   { color: #0f172a; font-weight: 700; }
            QLineEdit {
                font-family: 'Courier New'; font-size: 13px; padding: 7px 10px;
                border: 1px solid #d7dee8; border-radius: 10px; background-color: #fff; color: #0f172a;
            }
            QLineEdit:focus { border: 1px solid #3b82f6; background-color: #eff6ff; }
            QSpinBox, QDoubleSpinBox, QComboBox {
                font-family: 'Arial'; font-size: 13px; padding: 6px 8px;
                border: 1px solid #d7dee8; border-radius: 10px; background-color: #fff; color: #0f172a;
            }
            QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border: 1px solid #3b82f6; }
            QTextEdit {
                background: #f7fafc; border: 1px solid #dde3ea;
                border-radius: 8px; padding: 8px; font-size: 12px; color: #334155;
            }
            QPushButton {
                font-family: 'Arial'; font-size: 13px; font-weight: 750; padding: 6px 14px;
                border: none; border-radius: 10px;
                background-color: #3b82f6; color: white;
            }
            QPushButton:hover    { background-color: #2563eb; }
            QPushButton:pressed  { background-color: #1d4ed8; }
            QPushButton:disabled { background-color: #cbd5e1; color: #f1f5f9; }
            QPushButton#secondary {
                background-color: #eef2f7; color: #223046;
                border: 1px solid #d7dee8;
            }
            QPushButton#secondary:hover { background-color: #dde6f2; }
            QGroupBox {
                font-family: 'Arial'; font-size: 13px; font-weight: 650; color: #223046;
                background-color: #ffffff; border: 1px solid #dde3ea;
                border-radius: 14px; margin-top: 14px; padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin; left: 14px; padding: 2px 10px;
                background-color: #dbeafe; color: #1e3a8a;
                border: 1px solid #bfdbfe; border-radius: 10px;
            }
            QTabWidget::pane { border: 1px solid #ccc; background-color: #fff; border-radius: 4px; }
            QTabBar::tab {
                background-color: #e0e0e0; padding: 6px 14px; margin-right: 2px;
                border-top-left-radius: 5px; border-top-right-radius: 5px;
            }
            QTabBar::tab:selected { background-color: #0078d7; color: white; }
            QCheckBox { spacing: 6px; font-size: 13px; }
            QMenuBar { background-color: #ffffff; }
            QMenuBar::item:selected { background-color: #dbeafe; }
        """)

        c = QWidget(); self.setCentralWidget(c)
        main = QHBoxLayout(c); main.setContentsMargins(10, 10, 10, 10); main.setSpacing(10)

        left = QVBoxLayout(); left.setSpacing(10)
        right = QVBoxLayout(); right.setSpacing(10)
        main.addLayout(left, 55); main.addLayout(right, 45)

        # No Frame Source box: opening, building and going live are actions,
        # and actions live in the menus.  What is left here is the frame, what
        # it is, and the button that measures it.
        self._build_preview_box(left)       # the only item that stretches, so it
                                            # grows to the cap _fit_preview sets
                                            # and the slack is left below it
        self._build_measure_row(left)
        # The preview takes the surplus until _fit_preview's cap stops it; what
        # is left over then falls here, at the bottom, instead of opening a gap
        # above the status line.
        left.addStretch(1)
        self._build_result_tabs(right)

    # -- left column ---------------------------------------------------------
    def _build_preview_box(self, parent_layout):
        box = QGroupBox("Preview"); self.preview_box = box
        v = QVBoxLayout(box); v.setContentsMargins(12, 12, 12, 10); v.setSpacing(6)
        self.preview = FramePreview()
        v.addWidget(self.preview, 1)

        row = QHBoxLayout()
        self.chk_show_roi = QCheckBox("MAPS ROIs"); self.chk_show_roi.setChecked(True)
        self.chk_show_roi.setToolTip("The four corner ROIs and the centre ROI, as slice_for_coord cuts them.")
        self.chk_show_roi.toggled.connect(self.preview.set_show_roi)
        self.chk_show_star = QCheckBox("MTF patches"); self.chk_show_star.setChecked(True)
        self.chk_show_star.setToolTip("The five star patches, as site_rect crops them.")
        self.chk_show_star.toggled.connect(self.preview.set_show_star)
        # What the frame is, on one line: information, not a second set of
        # controls for the things the menus already do.
        self.lbl_frame_info = QLabel("No frame loaded")
        self.lbl_frame_info.setProperty("muted", True)
        self.btn_live = QPushButton("▶ Start Live")
        self.btn_live.setToolTip("Live preview from the camera chosen in Camera → Camera && Frame "
                                 "Settings (Ctrl+L).\nFile → Open Image still loads a still and "
                                 "stops the live view.")
        self.btn_live.clicked.connect(self.toggle_live)
        row.addWidget(self.btn_live)
        row.addWidget(self.chk_show_roi); row.addWidget(self.chk_show_star)
        row.addStretch(1); row.addWidget(self.lbl_frame_info)
        v.addLayout(row)
        parent_layout.addWidget(box, 100)

    def _build_measure_row(self, parent_layout):
        row = QHBoxLayout(); row.setSpacing(8)

        # Defocus is the one parameter you sweep rather than set, so it is the
        # one that is out here instead of behind a menu.  It is NOT also in the
        # Camera dialog - a control in two places is the thing this window has
        # been getting rid of.
        cap = QLabel("Defocus σ (px)"); cap.setProperty("muted", True)
        self.spin_defocus = QDoubleSpinBox()
        self.spin_defocus.setRange(0.0, 8.0); self.spin_defocus.setSingleStep(0.1)
        self.spin_defocus.setDecimals(2); self.spin_defocus.setMaximumWidth(90)
        self.spin_defocus.setValue(float(self._settings["sigma_px"]))
        self.spin_defocus.setToolTip(
            "Gaussian defocus applied to the WHOLE artificial frame - the MAPS\n"
            "scale as much as the five stars. Changing it rebuilds the frame.\n\n"
            "Only for a frame this window built: a photograph from disk or a\n"
            "camera has already been sampled, and blurring it afterwards is a\n"
            "different optical system from defocusing before the sensor.\n\n"
            "Past about 2 px the blurred scale stops decoding and the pose\n"
            "returns error 6, while the MTF keeps measuring.")
        self.spin_defocus.setEnabled(False)
        # A rebuild is ~500 ms, so the spinner is allowed to settle first
        # rather than starting one on every tick of an arrow key.
        self._defocus_timer = QTimer(self); self._defocus_timer.setSingleShot(True)
        self._defocus_timer.timeout.connect(self._on_defocus_changed)
        self.spin_defocus.valueChanged.connect(lambda _v: self._defocus_timer.start(350))
        row.addWidget(cap); row.addWidget(self.spin_defocus)

        self.btn_measure = QPushButton("Measure 6-DOF + MTF")
        self.btn_measure.setMinimumHeight(38); self.btn_measure.setEnabled(False)
        self.btn_measure.clicked.connect(self.measure_once)
        self.chk_continuous = QCheckBox("Continuous"); self.chk_continuous.setEnabled(False)
        self.chk_continuous.setToolTip("Measure every live frame. Live source only.")
        self.chk_continuous.toggled.connect(self._on_continuous_toggled)
        row.addWidget(self.btn_measure, 1); row.addWidget(self.chk_continuous)
        parent_layout.addLayout(row)

        self.lbl_meas_status = QLabel("Load a frame first."); self.lbl_meas_status.setProperty("muted", True)
        self.lbl_meas_status.setWordWrap(True)
        parent_layout.addWidget(self.lbl_meas_status)

    # -- right column --------------------------------------------------------
    def _build_result_tabs(self, parent_layout):
        tabs = QTabWidget(); self._tabs = tabs
        parent_layout.addWidget(tabs, 1)
        self._build_dof_tab(tabs)
        self._build_mtf_tab(tabs)
        self._build_diag_tab(tabs)
        self._build_log_tab(tabs)

    def _build_dof_tab(self, tabs):
        tab6 = QWidget(); tabs.addTab(tab6, "6-DOF")
        v = QVBoxLayout(tab6); v.setContentsMargins(8, 10, 8, 8); v.setSpacing(8)

        badge = ("font-size:17px; font-weight:bold; color:#1f2937; background-color:#e6f3ff; "
                 "border:1px solid #1a73e8; padding:5px 8px; border-radius:6px; min-width:96px; "
                 "qproperty-alignment: AlignCenter;")
        mono = QFont("Consolas"); mono.setPointSize(11)

        grid = QGridLayout(); grid.setHorizontalSpacing(8); grid.setVerticalSpacing(6)
        self.lbl_dof = {}
        for i, (name, unit) in enumerate(DOF_FIELDS):
            r, c = divmod(i, 3)
            cap = QLabel("%s (%s)" % (name, unit), alignment=Qt.AlignCenter)
            cap.setProperty("muted", True)
            val = QLabel("—", alignment=Qt.AlignCenter); val.setFont(mono); val.setStyleSheet(badge)
            grid.addWidget(cap, r * 2, c); grid.addWidget(val, r * 2 + 1, c)
            self.lbl_dof[name] = val
        for c in range(3): grid.setColumnStretch(c, 1)
        v.addLayout(grid)

        roi_box = QGroupBox("Decoded corners (µm on the scale)")
        rv = QVBoxLayout(roi_box); rv.setContentsMargins(12, 10, 12, 10); rv.setSpacing(6)
        self.tbl_roi = self._make_table(4, ["ROI Name", "X", "Y"], rows_fixed=4)
        for r in range(4):
            it = QTableWidgetItem("ROI %d" % (r + 1)); it.setTextAlignment(Qt.AlignCenter)
            self.tbl_roi.setItem(r, 0, it)
        rv.addWidget(self.tbl_roi)
        v.addWidget(roi_box)

        sec = QGroupBox("Cross-check")
        sg = QGridLayout(sec); sg.setContentsMargins(12, 10, 12, 10)
        sg.setHorizontalSpacing(8); sg.setVerticalSpacing(5)
        self.lbl_extra = {}
        rows = [("Corner rotation", "deg",
                 "In-plane rotation of the target, from the DECODED POSITIONS of the four\n"
                 "corner ROIs (pose['rotation_deg'], result_t in CalcPosition):\n"
                 "    -(atan2(y4-y1, x4-x1) + atan2(y2-y3, x2-x3)) / 2\n"
                 "the mean angle of the two diagonals ROI1-ROI4 and ROI3-ROI2, in scale\n"
                 "coordinates. It spans the whole frame, so perspective, distortion and\n"
                 "decode error all enter it. This is the rig's rotation output; compare\n"
                 "with Tz. It is NOT an FFT result, and its sign convention differs from\n"
                 "the FFT angle below (scale frame vs image-pixel frame)."),
                ("FFT angle ROI 1", "deg",
                 "CalcRotationAngle_FFT(ROI_1): the direction of the grating's FFT peak in\n"
                 "the top-left 128x128 of ROI 1, as -atan(dRow/dCol) of the sub-pixel peak\n"
                 "(angle2 *= -1). A LOCAL grating orientation in image pixels. The rig uses\n"
                 "it only as initAngle, to steer GetProfile along the lines of all four\n"
                 "corner ROIs. The pitch is 128 / peak radius: the grating period in px.\n"
                 "plot_fft_angle_steps.py --roi ROI_1 reproduces this value."),
                ("FFT angle centre", "deg",
                 "CalcRotationAngle_FFT(center): the same FFT measurement on the top-left\n"
                 "128x128 of the centre ROI. Its pitch is the source of the magnification\n"
                 "(pitch / 8 * 3.75/4). 'off' when the centre FFT was skipped because a\n"
                 "star covers it. plot_fft_angle_steps.py --roi center reproduces it."),
                ("Mean corner position", "mm",
                 "Mean of the four decoded corner coordinates - the scale coordinate\n"
                 "at the CENTRE of the frame, because the four corner ROI centres are\n"
                 "symmetric about it."),
                ("Magnification", "",
                 "1.0 means the frame is at nominal working distance.\n"
                 "It is built from an FFT of the top-left 128x128 of the centre ROI,\n"
                 "so it cannot be measured when a star covers the frame centre.\n"
                 "It then reads 'off': the FFT was skipped, not run and mistrusted."),
                ("Error code", "", "0 is clean; see Help → Conventions && Caveats.")]
        for r, (name, unit, tip) in enumerate(rows):
            cap = QLabel(name + (" (%s)" % unit if unit else "")); cap.setProperty("muted", True)
            cap.setToolTip(tip)
            val = QLabel("—"); val.setFont(mono); val.setProperty("cap", True); val.setToolTip(tip)
            val.setWordWrap(True)
            sg.addWidget(cap, r, 0); sg.addWidget(val, r, 1)
            self.lbl_extra[name] = val
        sg.setColumnStretch(1, 1)
        v.addWidget(sec)
        v.addStretch(1)

    def _build_mtf_tab(self, tabs):
        tab = QWidget(); tabs.addTab(tab, "MTF")
        v = QVBoxLayout(tab); v.setContentsMargins(8, 10, 8, 8); v.setSpacing(8)

        box = QGroupBox("Per-ROI MTF")
        bv = QVBoxLayout(box); bv.setContentsMargins(12, 10, 12, 10); bv.setSpacing(6)
        self.tbl_mtf = self._make_table(len(SITES), ["Site", "Centre (px)", "MTF"],
                                        rows_fixed=len(SITES))
        for r, (key, label, hint) in enumerate(SITES):
            it = QTableWidgetItem(label); it.setTextAlignment(Qt.AlignCenter)
            it.setToolTip(hint)
            self.tbl_mtf.setItem(r, 0, it)
        bv.addWidget(self.tbl_mtf)
        v.addWidget(box)

        sum_box = QGroupBox("Field summary")
        sg = QGridLayout(sum_box); sg.setContentsMargins(12, 10, 12, 10)
        sg.setHorizontalSpacing(8); sg.setVerticalSpacing(5)
        mono = QFont("Consolas"); mono.setPointSize(11)
        self.lbl_field = {}
        rows = [("Median", "Median over the sites that measured."),
                ("Spread", "(max - min) / median across the field, in per cent.\n"
                           "A big spread with a centred peak is defocus; with an off-centre\n"
                           "peak it is tilt."),
                ("Left - Right", "Site 1-3 minus site 2-4.\n"
                                 "Non-zero means the field is sharper on one side: a rotation\n"
                                 "about the vertical axis, which Ty reports independently."),
                ("Top - Bottom", "Site 1-2 minus site 3-4.\n"
                                 "A rotation about the horizontal axis - compare with Tx."),
                ("Max (Centre - Edge)",
                 "Centre minus each of the four edge sites, and the one that differs\n"
                 "MOST, with its sign and the site it came from - not the average of\n"
                 "the four, which hides a single soft corner. Large and negative\n"
                 "means that edge is sharper than the centre.")]
        for r, (name, tip) in enumerate(rows):
            cap = QLabel(name); cap.setProperty("muted", True); cap.setToolTip(tip)
            val = QLabel("—"); val.setFont(mono); val.setProperty("cap", True); val.setToolTip(tip)
            sg.addWidget(cap, r, 0); sg.addWidget(val, r, 1)
            self.lbl_field[name] = val
        sg.setColumnStretch(1, 1)
        v.addWidget(sum_box)

        plot_box = QGroupBox("MTF curves")
        pv = QVBoxLayout(plot_box); pv.setContentsMargins(12, 10, 12, 10); pv.setSpacing(6)
        self.plot = MtfPlot()
        pv.addWidget(self.plot, 1)
        v.addWidget(plot_box, 1)

    def _build_diag_tab(self, tabs):
        tab_diag = QWidget(); tabs.addTab(tab_diag, "Diagnostics")
        dv = QVBoxLayout(tab_diag); dv.setContentsMargins(8, 10, 8, 8); dv.setSpacing(8)

        star_box = QGroupBox("Star detection and edges")
        sv = QVBoxLayout(star_box); sv.setContentsMargins(12, 10, 12, 10); sv.setSpacing(6)
        hint = QLabel("How many of the sixteen edges each site measured, where batugem_locate "
                      "put the star, and the MTF50 of the eight radial edges against the eight "
                      "offset ones. The two families see the same optics, so a split between "
                      "them is a located-badly symptom, not a lens one.")
        hint.setProperty("muted", True); hint.setWordWrap(True); sv.addWidget(hint)
        self.txt_locate = QTextEdit(); self.txt_locate.setReadOnly(True)
        self.txt_locate.setLineWrapMode(QTextEdit.NoWrap)
        self.txt_locate.setFontFamily("Consolas"); self.txt_locate.setFontPointSize(9)
        self.txt_locate.setFixedHeight(130)
        self.txt_locate.setPlaceholderText("Run a measurement to populate.")
        sv.addWidget(self.txt_locate)
        dv.addWidget(star_box)

        dec_box = QGroupBox("Decode health")
        dg = QGridLayout(dec_box); dg.setContentsMargins(12, 10, 12, 10)
        dg.setHorizontalSpacing(8); dg.setVerticalSpacing(5)
        mono_d = QFont("Consolas"); mono_d.setPointSize(10)
        self.lbl_diag = {}
        for r, (name, tip) in enumerate((
                ("Digicode lengths", "Bits recovered per ROI. A short list means that corner failed\n"
                                     "to decode. Only ROI 1-4 matter: the pose is built from them.\n"
                                     "The Center entry is meaningless when a star covers the frame\n"
                                     "centre - the rig decodes it and then never reads it."),
                ("Corner spacing", "|ROI2-ROI1| and |ROI4-ROI3| in µm; error 6 fires when their\n"
                                   "ratio leaves 0.69-1.87."),
                ("Frame", "Size of the frame handed to the measurement, and where it came from."),
                ("Timing", "Where the milliseconds went. The MTF is the added cost over\n"
                           "MAPS_6DOF_GUI-1.0.py; the pose is ~113 ms with the rig's own\n"
                           "extractor and ~11 ms with the fast one (File → Computation Method)."),
                ("Target build", "Parameters of the last frame this window built or opened."))):
            cap2 = QLabel(name); cap2.setProperty("muted", True); cap2.setToolTip(tip)
            val = QLabel("—"); val.setFont(mono_d); val.setProperty("cap", True)
            val.setWordWrap(True); val.setToolTip(tip)
            dg.addWidget(cap2, r, 0, Qt.AlignTop); dg.addWidget(val, r, 1)
            self.lbl_diag[name] = val
        dg.setColumnStretch(1, 1)
        dv.addWidget(dec_box)

        cmp_box = QGroupBox("As shipped (ys[0] bug present)")
        cv_ = QVBoxLayout(cmp_box); cv_.setContentsMargins(12, 10, 12, 10); cv_.setSpacing(6)
        note = QLabel("What CalcPosition.GetPositionMagnification returns unmodified. "
                      "With “Patch shipped bugs” on, the 6-DOF tab shows the corrected "
                      "version; the difference is the ys[0] defect.")
        note.setProperty("muted", True); note.setWordWrap(True); cv_.addWidget(note)
        self.txt_shipped = QTextEdit(); self.txt_shipped.setReadOnly(True)
        self.txt_shipped.setLineWrapMode(QTextEdit.NoWrap)
        self.txt_shipped.setFontFamily("Consolas"); self.txt_shipped.setFontPointSize(9)
        self.txt_shipped.setFixedHeight(90)
        self.txt_shipped.setPlaceholderText("Run a measurement to populate.")
        cv_.addWidget(self.txt_shipped)
        dv.addWidget(cmp_box)
        dv.addStretch(1)

    def _build_log_tab(self, tabs):
        tab_log = QWidget(); tabs.addTab(tab_log, "Log")
        lv = QVBoxLayout(tab_log); lv.setContentsMargins(8, 10, 8, 8); lv.setSpacing(8)
        self.txt_log = QTextEdit(); self.txt_log.setReadOnly(True)
        self.txt_log.setLineWrapMode(QTextEdit.NoWrap)
        self.txt_log.setFontFamily("Consolas"); self.txt_log.setFontPointSize(9)
        lv.addWidget(self.txt_log, 1)
        brow = QHBoxLayout(); brow.addStretch(1)
        b = QPushButton("Clear"); b.setObjectName("secondary"); b.setMaximumWidth(100)
        b.clicked.connect(self.txt_log.clear); brow.addWidget(b)
        lv.addLayout(brow)

    def _make_table(self, n_rows, headers, rows_fixed=None):
        t = QTableWidget(n_rows, len(headers))
        t.setHorizontalHeaderLabels(headers)
        t.verticalHeader().setVisible(False)
        h = t.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        for c in range(1, len(headers)):
            h.setSectionResizeMode(c, QHeaderView.Stretch)
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.setSelectionMode(QAbstractItemView.NoSelection)
        t.setFocusPolicy(Qt.NoFocus)
        t.setAlternatingRowColors(True); t.setShowGrid(True)
        t.setStyleSheet("""
            QTableWidget {
                background-color: #ffffff; border: 1px solid #dde3ea; border-radius: 0px;
                gridline-color: #dde3ea; alternate-background-color: #f7fafc;
                selection-background-color: transparent;
            }
        """)
        h.setStyleSheet("""
            QHeaderView::section {
                background-color: #f0f4f8; color: #475569; font-weight: 800;
                border: none; border-right: 1px solid #dde3ea; border-bottom: 2px solid #94a3b8;
                padding: 6px 10px; font-size: 12px;
            }
        """)
        # These tables are exactly as tall as their rows, so a scrollbar
        # appearing is never useful - it just steals the width or the height it
        # needs from a row and hides one.  Off, and the columns squeeze.
        t.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        t.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        HDR, ROW = 30, 28
        h.setFixedHeight(HDR); t.verticalHeader().setDefaultSectionSize(ROW)
        if rows_fixed: t.setFixedHeight(HDR + ROW * rows_fixed + 2 * t.frameWidth())
        mono_small = QFont("Consolas"); mono_small.setPointSize(10)
        for r in range(n_rows):
            for c in range(1, len(headers)):
                it = QTableWidgetItem("—"); it.setTextAlignment(Qt.AlignCenter)
                it.setFont(mono_small); t.setItem(r, c, it)
        return t

    # ------------------------------------------------------------- helpers --
    def log(self, msg):
        self.txt_log.append("[%s] %s" % (datetime.now().strftime("%H:%M:%S"), msg))


    # -- settings ------------------------------------------------------------
    def show_settings(self, page="camera"):
        dlg = self._settings_dlg = SettingsDialog(self._settings, page, self)
        try:
            ok = dlg.exec_() == QDialog.Accepted
        finally:
            self._settings_dlg = None
        if not ok:
            return
        before = dict(self._settings)
        self._settings = dlg.values()
        try: save_settings(self._settings)
        except Exception as e: self.log("could not save settings: %s" % e)
        changed = [k for k in self._settings if self._settings[k] != before.get(k)]
        if changed:
            self.log("settings changed: %s" % ", ".join(sorted(changed)))
        self._apply_settings()

        # Changing what the camera does to a built frame is meaningless unless
        # the frame is rebuilt with it - so "apply the defocus" is literally
        # what pressing OK here does.
        rebuild = {"base_image", "sigma_px", "snr_db", "contrast", "supersample",
                   "place_centre", "span_px", "rot_deg", "roi_size"}
        if isinstance(self._source, SyntheticFrameSource) and rebuild.intersection(changed):
            self.log("rebuilding the artificial frame with the new settings")
            self.build_frame()

    def _apply_settings(self):
        """Push the settings into the widgets that display them.

        One direction only: the settings dict is the truth and the window reads
        from it, so there is nowhere for a second copy of a parameter to live.
        """
        s = self._settings
        self.tbl_mtf.setHorizontalHeaderItem(
            2, QTableWidgetItem("MTF @ %g lp/mm" % s["read_lpmm"]))
        self.btn_measure.setText("Measure 6-DOF + MTF" if s["measure_mtf"] else "Measure 6-DOF")
        self.preview.set_geometry(s["roi_size"], s["span_px"])
        self.spin_defocus.blockSignals(True)
        self.spin_defocus.setValue(float(s["sigma_px"]))
        self.spin_defocus.blockSignals(False)
        if self._frame is not None:
            self._set_frame(self._frame, self._source.describe() if self._source else "frame")

    def _pose_opts(self):
        s = self._settings
        return {"roi": int(s["roi_size"]), "scalebit": int(s["scale_bit"]),
                "flip": bool(s["flip"]), "patch_bugs": bool(s["patch_bugs"]),
                "fast": bool(self.act_method_fast.isChecked())}

    def _mtf_opts(self):
        s = self._settings
        return {"span_px": float(s["span_px"]), "rot_deg": float(s["rot_deg"]),
                "roi": int(s["roi_size"]), "half_width": float(s["half_width"]),
                "roi_length": {"radial": float(s["roi_len_radial"]),
                               "offset": float(s["roi_len_offset"])},
                "pitch_mm": float(s["pitch_um"]) / 1000.0,
                "read_lpmm": float(s["read_lpmm"]),
                "supersample": int(s["supersample"]),
                "locate": bool(s["locate"]),
                "bin_px": float(s["esf_bin_px"]),
                "zero_pad": int(s["zero_pad"])}

    def _build_opts(self):
        s = self._settings
        snr = float(s["snr_db"])
        sites = [k for k, _, _ in SITES]
        if not s["place_centre"]:
            sites = [k for k in sites if k != "C"]
        return {"span_px": float(s["span_px"]), "rot_deg": float(s["rot_deg"]),
                "roi": int(s["roi_size"]), "sigma_px": float(s["sigma_px"]),
                "snr_db": None if snr <= 0 else snr,
                "contrast": float(s["contrast"]),
                "supersample": int(s["supersample"]), "sites": sites}

    def _on_method_changed(self, _action):
        fast = self.act_method_fast.isChecked()
        self.log("profile extractor: %s" % ("fast (vectorised)" if fast else "original (rig)"))
        self.statusBar().showMessage("Computation method: %s" % ("fast" if fast else "original"))
        self._settings["fast_method"] = bool(fast)
        try: save_settings(self._settings)
        except Exception: pass

    def compare_methods(self):
        """Run the loaded frame both ways and report timing and any divergence."""
        if self._frame is None:
            QMessageBox.information(self, "Compare methods", "Load a frame first."); return
        if self._busy:
            QMessageBox.information(self, "Compare methods", "A measurement is already running."); return

        opts = dict(self._pose_opts()); opts.pop("fast", None)
        frame = np.array(self._frame, copy=True)
        self.statusBar().showMessage("Comparing methods…"); QApplication.processEvents()
        try:
            out = {}
            for tag, fast in (("original", False), ("fast", True)):
                pose_from_image(frame, fast=fast, **opts)        # warm up / install
                t = time.perf_counter()
                pose = pose_from_image(frame, fast=fast, **opts)
                out[tag] = ((time.perf_counter() - t) * 1000.0, pose)
        except Exception as e:
            QMessageBox.critical(self, "Compare methods", "%s: %s" % (type(e).__name__, e))
            self.statusBar().showMessage("Comparison failed"); return

        (t_o, p_o), (t_f, p_f) = out["original"], out["fast"]
        a = np.array(list(p_o["corrected"]["free6"]) + list(p_o["corrected"]["euler_deg"]))
        b = np.array(list(p_f["corrected"]["free6"]) + list(p_f["corrected"]["euler_deg"]))
        worst = float(np.abs(a - b).max())
        lines = ["%-10s %8.1f ms" % ("original", t_o),
                 "%-10s %8.1f ms   (%.1fx faster)" % ("fast", t_f, t_o / t_f if t_f else 0.0),
                 "",
                 "%-4s %18s %18s %12s" % ("", "original", "fast", "difference")]
        for i, (name, unit) in enumerate(DOF_FIELDS):
            lines.append("%-4s %+18.9f %+18.9f %12.2e" % (name, a[i], b[i], abs(a[i] - b[i])))
        lines += ["", "error code: %d / %d" % (p_o["error"], p_f["error"]),
                  "largest difference in any of the six: %.3e" % worst,
                  "", ("IDENTICAL - the fast path changes nothing but the time."
                       if worst == 0.0 else
                       "Differences at the 1e-12 level are float summation order."
                       if worst < 1e-9 else
                       "DIVERGENT - do not use the fast path on this frame.")]
        self.log("compare: original %.1f ms, fast %.1f ms, worst delta %.3e" % (t_o, t_f, worst))
        self.statusBar().showMessage("Comparison done")

        dlg = QMessageBox(self); dlg.setWindowTitle("Compare Both Methods")
        dlg.setIcon(QMessageBox.Information if worst < 1e-9 else QMessageBox.Warning)
        dlg.setText("Both methods on the current frame")
        dlg.setInformativeText("<pre style='font-family:Consolas,monospace'>%s</pre>"
                               % "\n".join(lines))
        dlg.exec_()

    # ------------------------------------------------------------- actions --
    def browse_image(self):
        start = self._settings.get("last_image_dir") or HERE
        if not os.path.isdir(start): start = HERE
        path, _ = QFileDialog.getOpenFileName(
            self, "Open frame", start,
            "Images (*.bmp *.png *.jpg *.jpeg *.tif *.tiff);;All files (*)")
        if not path: return
        self._settings["last_image_dir"] = os.path.dirname(path)
        try: save_settings(self._settings)
        except Exception: pass
        self.load_file(path)

    def load_file(self, path):
        if self._camera_thread is not None:
            self.stop_live()
        src = FileFrameSource(path)
        try:
            frame = src.open()
        except Exception as e:
            QMessageBox.critical(self, "Cannot open image", str(e)); return
        self._source = src
        self._build_meta = load_build_sidecar(path)
        self.act_save_frame.setEnabled(False)
        self._set_frame(frame, "file", os.path.basename(path))
        self.log("loaded %s  (%dx%d)" % (os.path.basename(path), frame.shape[1], frame.shape[0]))
        if self._build_meta is not None:
            self.log("found the build sidecar beside it — %d sites, span %.0f px; "
                     "this frame is one of ours"
                     % (len(self._build_meta["sites"]), self._build_meta["span_px"]))
        self._show_build_meta()
        self.statusBar().showMessage("Loaded %s" % os.path.basename(path))
        self.lbl_meas_status.setText("Ready to measure.")

    # -- target builder ------------------------------------------------------
    def build_frame(self):
        if self._busy:
            QMessageBox.information(self, "Build", "A measurement is already running."); return
        base_path = self._settings.get("base_image") or default_base_image()
        if not os.path.isfile(base_path):
            QMessageBox.critical(self, "Build", "Base frame not found:\n%s\n\n"
                                 "Pick one in File → Settings → Target." % base_path); return
        try:
            base = load_frame(base_path)
        except Exception as e:
            QMessageBox.critical(self, "Build", "Cannot read the base frame:\n%s" % e); return

        if self._camera_thread is not None:
            self.stop_live()
        self._busy = True
        self.btn_measure.setEnabled(False)
        self.statusBar().showMessage("Building artificial frame…")
        self.lbl_meas_status.setText("Building the target…")
        w = BuildWorker(base, self._build_opts(), parent=self)
        w.done.connect(lambda f, m, p=base_path: self._on_build_done(f, m, p))
        w.failed.connect(self._on_build_failed)
        w.finished.connect(w.deleteLater)
        self._builder = w
        self._t_build = time.time()
        w.start()

    def _on_build_done(self, frame, meta, base_path):
        self._busy = False
        dt = (time.time() - self._t_build) * 1000.0
        self._build_meta = meta
        self._source = SyntheticFrameSource(frame, meta, os.path.basename(base_path))
        self._set_frame(frame, "built",
                        "built: %s + %d stars, sigma %.2f px"
                        % (os.path.basename(base_path), len(meta["sites"]),
                           meta["sigma_px"]))
        self.act_save_frame.setEnabled(True)
        self.lbl_meas_status.setText("Target built. Ready to measure.")
        self.lbl_meas_status.setStyleSheet("color:#64748b; font-size:12px;")
        sites = ", ".join("%s@(%.0f,%.0f)" % (p["key"], p["centre"][0], p["centre"][1])
                          for p in meta["sites"])
        self.log("built in %.0f ms: span %.0f px, patch %d px, sigma %.2f — %s"
                 % (dt, meta["span_px"], meta["canvas"], meta["sigma_px"], sites))
        if not meta["magnification_valid"]:
            self.log("note: the centre star covers the centre ROI's FFT window — "
                     "the magnification %s. The six DOF numbers are unaffected."
                     % ("will be skipped" if self._settings["auto_mag_off"]
                        else "will read nonsense (auto-skip is off)"))
        self.statusBar().showMessage("Artificial frame built (%.0f ms)" % dt)
        self._show_build_meta()

        # Both of these silently spoil the frame, so they are said out loud
        # rather than left in the log.
        bad = []
        if not meta["pose_valid"]:
            bad.append("A patch overlaps one of the four corner ROIs, so the pose measured "
                       "off this frame will be wrong. Reduce the pattern span.")
        if meta["collisions"]:
            bad.append("These patches overlap each other: %s. They are stamped in order, so "
                       "the one underneath is partly painted over and will not measure. "
                       "Reduce the pattern span."
                       % ", ".join("%s/%s" % p for p in meta["collisions"]))
        if bad:
            for line in bad: self.log("WARNING: " + line)
            QMessageBox.warning(self, "Target geometry", "\n\n".join(bad))

    def _on_build_failed(self, msg):
        self._busy = False
        self.btn_measure.setEnabled(self._frame is not None)
        self.log("build failed: %s" % msg)
        self.statusBar().showMessage("Build failed")
        QMessageBox.critical(self, "Build failed", msg)

    def save_frame(self):
        if not isinstance(self._source, SyntheticFrameSource): return
        start = self._settings.get("last_save_dir") or results_dir()
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default = os.path.join(start, "alignment_target_%s.bmp" % stamp)
        path, _ = QFileDialog.getSaveFileName(self, "Save artificial frame", default,
                                              "BMP (*.bmp);;PNG (*.png);;TIFF (*.tif)")
        if not path: return
        self._settings["last_save_dir"] = os.path.dirname(path)
        try: save_settings(self._settings)
        except Exception: pass
        if not cv2.imwrite(path, self._source.frame):
            QMessageBox.critical(self, "Save failed", "cv2.imwrite refused %s" % path); return
        # the build parameters beside the frame, so a saved target is
        # reproducible and reopens knowing what it is
        side = os.path.splitext(path)[0] + "_build.json"
        try:
            with open(side, "w", encoding="utf-8") as fh:
                json.dump(self._source.meta, fh, indent=2, default=float)
        except Exception as e:
            self.log("frame saved, but the sidecar failed: %s" % e)
        self.log("saved %s (+ %s)" % (path, os.path.basename(side)))
        self.statusBar().showMessage("Saved %s" % os.path.basename(path))

    # -- frame plumbing ------------------------------------------------------
    def _set_frame(self, frame, origin, source_text=None):
        s = self._settings
        self._frame = frame
        if source_text is not None:
            self._source_text = source_text
        self.preview.set_frame(frame, s["roi_size"], s["span_px"])
        self._fit_preview()
        h, w = frame.shape[:2]
        roi = int(s["roi_size"])
        canvas = canvas_for(s["span_px"])
        self.lbl_frame_info.setText(
            "%s  ·  %d × %d px  ·  ROI %d px %s  ·  patch %d px %s"
            % (getattr(self, "_source_text", origin), w, h,
               roi, "ok" if min(h, w) >= roi else "TOO SMALL",
               canvas, "ok" if min(h, w) >= canvas else "TOO BIG"))
        self.btn_measure.setEnabled(min(h, w) >= roi and not self._busy)
        # a photograph has already been sampled; there is nothing correct to
        # apply a defocus to except a frame we are about to render
        self.spin_defocus.setEnabled(isinstance(self._source, SyntheticFrameSource))

    def _on_defocus_changed(self):
        """Apply the new defocus by rebuilding the frame with it."""
        sigma = float(self.spin_defocus.value())
        if sigma == float(self._settings.get("sigma_px", -1)):
            return
        self._settings["sigma_px"] = sigma
        try: save_settings(self._settings)
        except Exception: pass
        if isinstance(self._source, SyntheticFrameSource) and not self._busy:
            self.log("defocus sigma %.2f px — rebuilding the frame" % sigma)
            self.build_frame()
        else:
            self.log("defocus sigma %.2f px (applies to the next built frame)" % sigma)

    def _fit_preview(self):
        """Cap the Preview box at the height the frame's aspect ratio asks for.

        Without this the box takes whatever the column has left and the picture
        floats in a tall dark surround.  The chrome - group title, margins, the
        checkbox row - is measured rather than guessed, so it stays right if the
        box gains a widget.
        """
        want = self.preview.wanted_height()
        if want is None:
            return
        chrome = self.preview_box.height() - self.preview.height()
        if chrome < 0:
            return
        cap = want + chrome
        if abs(self.preview_box.maximumHeight() - cap) > 1:
            self.preview_box.setMaximumHeight(cap)

    def showEvent(self, e):
        super().showEvent(e)
        # The first fit needs a laid-out window, which is one event loop away.
        QTimer.singleShot(0, self._fit_preview)

    def _on_continuous_toggled(self, on):
        self._continuous = bool(on)
        if on and self._camera_thread is None:
            self.lbl_meas_status.setText("Continuous is armed; start the live feed to use it.")

    # -- camera --------------------------------------------------------------
    def toggle_live(self):
        if self._camera_thread is not None:
            self.stop_live()
        else:
            self.start_live()

    def _make_camera_source(self):
        s = self._settings
        backend = s["camera_backend"]
        if backend == "basler":
            return BaslerFrameSource(serial=s["basler_serial"],
                                     exposure_auto=s["basler_exposure_auto"],
                                     exposure_us=s["basler_exposure_us"],
                                     gain_auto=s["basler_gain_auto"],
                                     gain_db=s["basler_gain_db"])
        if backend == "opencv":
            return CameraFrameSource(int(s["camera_index"]))
        raise ValueError("unknown camera backend %r (expected one of %s)"
                         % (backend, ", ".join(k for k, _ in CAMERA_BACKENDS)))

    def start_live(self):
        if self._camera_thread is not None: return
        try:
            src = self._make_camera_source()
        except Exception as e:
            QMessageBox.critical(self, "Camera error", str(e)); return
        self._source = src
        self._build_meta = None
        self.act_save_frame.setEnabled(False)
        th = CameraThread(src, interval_ms=33, parent=self)
        th.frame_ready.connect(self._on_live_frame)
        th.failed.connect(self._on_live_failed)
        self._camera_thread = th
        th.start()
        self.act_live.setText("Stop Live"); self.btn_live.setText("■ Stop Live")
        self.chk_continuous.setEnabled(True)
        self._source_text = "live — " + src.describe()
        self._applied_logged = ""
        self.log("live view started on %s" % src.describe())
        self.statusBar().showMessage("Live view running")

    def stop_live(self):
        if self._camera_thread is None: return
        th, self._camera_thread = self._camera_thread, None
        try:
            th.stop()
        except Exception: pass
        self.act_live.setText("Start Live"); self.btn_live.setText("▶ Start Live")
        self.chk_continuous.setChecked(False); self.chk_continuous.setEnabled(False)
        live = sync_auto_values(self._settings, self._source)
        if live:
            self.log("last camera values: %s" % live)
            try: save_settings(self._settings)
            except Exception as e: self.log("could not save settings: %s" % e)
        self.log("live view stopped")
        self.statusBar().showMessage("Live view stopped")

    def _on_live_frame(self, frame):
        if self._camera_thread is None:
            return                     # a grab that was queued before Stop Live
        # The model and serial are only known once the grab thread has opened it.
        self._source_text = "live — " + self._source.describe()
        live = sync_auto_values(self._settings, self._source, self._settings_dlg)
        if live: self._source_text += "  ·  " + live
        applied = getattr(self._source, "applied", "")
        if applied and applied != self._applied_logged:
            self._applied_logged = applied
            self.log("camera settings in effect: %s" % applied)
        self._set_frame(frame, "camera")
        if self._continuous and not self._busy:
            self.measure_once()

    def _on_live_failed(self, msg):
        self.stop_live()
        self.log("camera error: %s" % msg)
        QMessageBox.critical(self, "Camera error", msg)

    # -- measurement ---------------------------------------------------------
    def measure_once(self):
        if self._frame is None or self._busy: return
        pose_opts, mtf_opts = self._pose_opts(), self._mtf_opts()
        h, w = self._frame.shape[:2]
        if min(h, w) < pose_opts["roi"]:
            self.lbl_meas_status.setText("Frame is smaller than the ROI."); return
        do_mtf = bool(self._settings["measure_mtf"])
        if do_mtf and min(h, w) < canvas_for(mtf_opts["span_px"]):
            self.lbl_meas_status.setText("Frame is smaller than one MTF patch — "
                                         "reduce the pattern span in Settings."); return
        self._busy = True
        self.btn_measure.setEnabled(False)
        self.lbl_meas_status.setText("Measuring…")
        self.lbl_meas_status.setStyleSheet("color:#64748b; font-size:12px;")
        # The frame is copied so a live grab cannot overwrite it mid-measurement.
        w2 = MeasureWorker(np.array(self._frame, copy=True), pose_opts, mtf_opts,
                           do_pose=True, do_mtf=do_mtf,
                           auto_mag_off=bool(self._settings["auto_mag_off"]),
                           build_meta=self._build_meta, parent=self)
        w2.done.connect(self._on_measure_done)
        w2.failed.connect(self._on_measure_failed)
        # Continuous mode creates one of these per frame; without this the
        # finished threads pile up as children of the window.
        w2.finished.connect(w2.deleteLater)
        self._worker = w2
        self._t0 = time.time()
        w2.start()

    def _on_measure_done(self, pose, mtf, _frame):
        self._busy = False
        self.btn_measure.setEnabled(True)
        self.act_save.setEnabled(True)
        dt = (time.time() - self._t0) * 1000.0

        if pose is not None:
            self._pose = pose
            self._show_pose(pose)
        # Cleared, not kept, when the MTF was switched off: a saved result
        # pairing this frame's pose with the previous frame's MTF would look
        # like one measurement and be two.
        self._mtf = mtf
        self._show_mtf(mtf) if mtf is not None else self._clear_mtf()

        err = int(pose["error"]) if pose else -1
        hint = ERROR_HINTS.get(err, "see CalcPosition for this code")
        bits = ["%.0f ms" % dt]
        bits.append("error %d%s" % (err, " (clean)" if err == 0 else " — %s" % hint))
        if mtf is not None:
            s = mtf["summary"]["at_read"]
            ok = sum(1 for r in mtf["locations"] if r["n_edges"])
            bits.append("MTF %.4f over %d/%d sites"
                        % (s["median"], ok, len(mtf["locations"])))
        if pose is not None and pose.get("magnification_off"):
            bits.append("magnification off")
        self.lbl_meas_status.setText("  ·  ".join(bits))
        self.lbl_meas_status.setStyleSheet("color:%s; font-size:12px;"
                                           % ("#15803d" if err == 0 else "#b45309"))
        if pose:
            x, y, z = pose["corrected"]["xyz_mm"]
            tx, ty, tz = pose["corrected"]["euler_deg"]
            self.log("6-DOF  X %+.5f  Y %+.5f  Z %+.5f mm   Tx %+.5f  Ty %+.5f  Tz %+.5f deg   err %d"
                     % (x, y, z, tx, ty, tz, err))
            if pose.get("magnification_off"):
                self.log("magnification not measured — %s; the centre FFT was skipped"
                         % (pose.get("magnification_off_reason") or "the centre ROI is covered"))
        if mtf:
            s = mtf["summary"]["at_read"]
            self.log("MTF @ %g lp/mm  median %.4f  spread %.1f%%  L-R %+.4f  T-B %+.4f  "
                     "max C-E %+.4f (%s)"
                     % (mtf["params"]["read_lpmm"], s["median"], s["spread_pct"],
                        s["left_minus_right"], s["top_minus_bottom"],
                        s["centre_minus_edge_max"],
                        SITE_LABEL.get(s["centre_minus_edge_worst"], "-")))
        self.statusBar().showMessage("Measured in %.0f ms" % dt)

    def _on_measure_failed(self, msg):
        self._busy = False
        self.btn_measure.setEnabled(True)
        self.lbl_meas_status.setText("Failed: %s" % msg)
        self.lbl_meas_status.setStyleSheet("color:#b91c1c; font-size:12px;")
        self.log("measurement failed: %s" % msg)
        self.statusBar().showMessage("Measurement failed")

    # -- result panels -------------------------------------------------------
    def _show_pose(self, pose):
        c = pose["corrected"]
        values = dict(zip(("X", "Y", "Z"), c["xyz_mm"]))
        values.update(dict(zip(("Tx", "Ty", "Tz"), c["euler_deg"])))
        for name, _unit in DOF_FIELDS:
            self.lbl_dof[name].setText("%+.5f" % values[name])

        self.lbl_extra["Corner rotation"].setText("%+.5f" % pose["rotation_deg"])
        raw = pose["raw"]
        a1, p1 = raw["roi 1 init andgle & pitch"]
        self.lbl_extra["FFT angle ROI 1"].setText("%+.5f   pitch %.4f px" % (math.degrees(a1), p1))
        if pose.get("magnification_off"):
            self.lbl_extra["FFT angle centre"].setText("off — centre FFT skipped")
            self.lbl_extra["FFT angle centre"].setStyleSheet("color:#b45309;")
        else:
            ac, pc = raw["roi center angle & pitch"]
            self.lbl_extra["FFT angle centre"].setText("%+.5f   pitch %.4f px" % (math.degrees(ac), pc))
            self.lbl_extra["FFT angle centre"].setStyleSheet("")
        self.lbl_extra["Mean corner position"].setText("%+.5f , %+.5f" % c["translation_mm"])

        # Off means the centre FFT never ran, so there is no number to show -
        # not a number with a warning next to it.
        if pose.get("magnification_off"):
            why = pose.get("magnification_off_reason") or "the centre ROI is covered"
            self.lbl_extra["Magnification"].setText("off — %s" % why)
            self.lbl_extra["Magnification"].setStyleSheet("color:#b45309;")
        else:
            self.lbl_extra["Magnification"].setText("%.6f" % pose["magnification"])
            self.lbl_extra["Magnification"].setStyleSheet("")

        err = int(pose["error"])
        self.lbl_extra["Error code"].setText("%d  (%s)" % (err, ERROR_HINTS.get(err, "unmapped")))
        self.lbl_extra["Error code"].setStyleSheet("color:#15803d;" if err == 0 else "color:#b45309;")

        for r, key in enumerate(("ROI_1", "ROI_2", "ROI_3", "ROI_4")):
            xr, yr = pose["roi_xy"][key]
            self.tbl_roi.item(r, 1).setText("%+14.4f" % xr)
            self.tbl_roi.item(r, 2).setText("%+14.4f" % yr)

        dg = pose.get("digicodes") or {}
        self.lbl_diag["Digicode lengths"].setText(
            "  ".join("%s %d/%d" % (n, len(dg.get("x_%s" % n.lower(), [])),
                                    len(dg.get("y_%s" % n.lower(), [])))
                      for n in ("1", "2", "3", "4", "Center")))
        (x1, y1) = pose["roi_xy"]["ROI_1"]; (x2, y2) = pose["roi_xy"]["ROI_2"]
        (x3, y3) = pose["roi_xy"]["ROI_3"]; (x4, y4) = pose["roi_xy"]["ROI_4"]
        top = math.hypot(x2 - x1, y2 - y1); bot = math.hypot(x4 - x3, y4 - y3)
        ratio = (top / bot) if bot else float("nan")
        self.lbl_diag["Corner spacing"].setText(
            "top %.1f   bottom %.1f   ratio %.4f" % (top, bot, ratio))
        h, w = self._frame.shape[:2] if self._frame is not None else (0, 0)
        self.lbl_diag["Frame"].setText(
            "%d x %d px from %s" % (w, h, self._source.describe() if self._source else "?"))

        t = pose.get("timing") or {}
        self.lbl_diag["Timing"].setText(
            "pose %.0f ms (%s)   ·   MTF %.0f ms   ·   centre probe %.0f ms"
            % (t.get("pose_ms", float("nan")), pose.get("method", "original"),
               t.get("mtf_ms", 0.0), t.get("probe_ms", 0.0)))

        s = pose["as_shipped"]
        self.txt_shipped.setPlainText(
            "rotation     %+.5f deg\n"
            "translation  %+.5f , %+.5f mm\n"
            "free6        %+.5f , %+.5f , %+.5f\n"
            "euler        %+.5f , %+.5f , %+.5f deg"
            % ((s["rotation_deg"],) + tuple(s["translation_mm"])
               + tuple(s["free6"]) + tuple(s["euler_deg"])))

    def _clear_mtf(self):
        """Blank the MTF panels, so numbers from an earlier frame cannot be
        read as this one's after the measurement is switched off."""
        for row in range(len(SITES)):
            for c in (1, 2):
                self.tbl_mtf.item(row, c).setText("—")
                self.tbl_mtf.item(row, c).setForeground(QColor("#0f172a"))
        for lab in self.lbl_field.values():
            lab.setText("—")
        self.txt_locate.clear()
        self.plot.set_data(None)
        self.act_save_plot.setEnabled(False)

    def _show_mtf(self, mtf):
        by = {r["key"]: r for r in mtf["locations"]}
        for row, (key, label, _hint) in enumerate(SITES):
            r = by.get(key)
            if r is None:
                for c in (1, 2): self.tbl_mtf.item(row, c).setText("—")
                continue
            fc = r.get("frame_centre") or r["site_centre"]
            self.tbl_mtf.item(row, 1).setText("%.1f, %.1f" % (fc[0], fc[1]))
            cell = self.tbl_mtf.item(row, 2)
            if r["n_edges"]:
                cell.setText("%.4f" % r["mtf_at_read"])
                cell.setForeground(QColor("#15803d") if r["status"] == "ok"
                                   else QColor("#b45309"))
            else:
                cell.setText("—"); cell.setForeground(QColor("#b91c1c"))
            cell.setToolTip("%s — %d of %d edges"
                            % (r["status"], r["n_edges"], r["n_expected"]))

        s = mtf["summary"]["at_read"]
        def d(v): return "%+.4f" % v if np.isfinite(v) else "—"
        self.lbl_field["Median"].setText(
            "%.4f  at %g lp/mm" % (s["median"], mtf["params"]["read_lpmm"])
            if np.isfinite(s["median"]) else "—")
        self.lbl_field["Spread"].setText(
            "%.1f %%   (%.4f … %.4f over %d sites)"
            % (s["spread_pct"], s["min"], s["max"], s["n"]) if s["n"] else "—")
        self.lbl_field["Left - Right"].setText(d(s["left_minus_right"]))
        self.lbl_field["Top - Bottom"].setText(d(s["top_minus_bottom"]))
        worst = s.get("centre_minus_edge_worst")
        self.lbl_field["Max (Centre - Edge)"].setText(
            "%s   at %s" % (d(s["centre_minus_edge_max"]), SITE_LABEL.get(worst, "?"))
            if worst else "—")
        self.plot.set_data(mtf)
        self.act_save_plot.setEnabled(True)

        lines = ["%-12s %6s %6s %7s %10s %8s %8s  %s"
                 % ("site", "edges", "off px", "rot deg", "dark/light",
                    "M50 rad", "M50 off", "status")]
        for key, label, _h in SITES:
            r = by.get(key)
            if r is None:
                lines.append("%-12s %s" % (label, "not measured")); continue
            rad = r["by_kind"].get("radial"); off = r["by_kind"].get("offset")
            lines.append("%-12s %2d/%-3d %6s %7s %10s %8s %8s  %s"
                         % (label, r["n_edges"], r["n_expected"],
                            "%.2f" % r["centre_err_px"] if np.isfinite(r["centre_err_px"]) else "-",
                            "%+.3f" % r["rot_deg"] if np.isfinite(r["rot_deg"]) else "-",
                            "%.0f/%.0f" % r["levels"] if np.isfinite(r["levels"][0]) else "-",
                            "%.4f" % rad["mtf50_cy_px"] if rad else "-",
                            "%.4f" % off["mtf50_cy_px"] if off else "-",
                            r["status"]))
        self.txt_locate.setPlainText("\n".join(lines))

    def _show_build_meta(self):
        m = self._build_meta
        if not m:
            self.lbl_diag["Target build"].setText("—"); return
        # .get throughout: this may be a sidecar read back from disk, possibly
        # written by an older build than the one reading it.
        self.lbl_diag["Target build"].setText(
            "span %.0f px · bar %.1f px · rot %+.2f° · patch %d px · sigma %.2f px · "
            "SNR %s · %.1f:1 · ss %d · %d sites%s%s"
            % (m.get("span_px", 0), m.get("bar_width_px", float("nan")),
               m.get("rot_deg", 0), m.get("canvas", 0), m.get("sigma_px", 0),
               "off" if m.get("snr_db") is None else "%.0f dB" % m["snr_db"],
               m.get("contrast", 0), m.get("supersample", 0), len(m.get("sites", [])),
               "" if m.get("magnification_valid", True) else "  (magnification off)",
               "  (patches overlap!)" if m.get("collisions") else ""))

    # -- saving --------------------------------------------------------------
    def save_result(self):
        if self._pose is None and self._mtf is None: return
        start = self._settings.get("last_save_dir") or results_dir()
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default = os.path.join(start, "alignment_%s.csv" % stamp)
        path, _ = QFileDialog.getSaveFileName(self, "Save result", default,
                                              "CSV (*.csv);;JSON (*.json)")
        if not path: return
        self._settings["last_save_dir"] = os.path.dirname(path)
        try: save_settings(self._settings)
        except Exception: pass
        try:
            if path.lower().endswith(".json"):
                self._save_json(path)
            else:
                self._save_csv(path)
        except Exception as e:
            QMessageBox.critical(self, "Save failed", str(e)); return
        self.log("saved %s" % path)
        self.statusBar().showMessage("Saved %s" % os.path.basename(path))

    def save_plot(self):
        """The five curves at publication size.

        Re-rendered rather than scraped off the panel: the panel's copy is
        sized to the panel, and a figure that will be printed wants its own
        geometry and 300 dpi.  SVG and PDF come out as vectors with the text
        still text, which is what a journal asks for.
        """
        fig = self.plot.figure()
        if fig is None:
            QMessageBox.information(self, "Save MTF plot", "Measure an MTF first."); return
        start = self._settings.get("last_save_dir") or results_dir()
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default = os.path.join(start, "mtf_curves_%s.png" % stamp)
        path, _ = QFileDialog.getSaveFileName(self, "Save MTF plot", default,
                                              "PNG (*.png);;SVG (*.svg);;PDF (*.pdf)")
        if not path: return
        self._settings["last_save_dir"] = os.path.dirname(path)
        try: save_settings(self._settings)
        except Exception: pass
        try:
            import matplotlib as mpl
            with mpl.rc_context({"svg.fonttype": "none", "pdf.fonttype": 42}):
                fig.savefig(path, dpi=300, bbox_inches="tight", facecolor=SURFACE)
        except Exception as e:
            QMessageBox.critical(self, "Save failed", "%s: %s" % (type(e).__name__, e)); return
        self.log("saved %s" % path)
        self.statusBar().showMessage("Saved %s" % os.path.basename(path))

    def _result_row(self):
        s = self._settings
        row = {"timestamp": datetime.now().isoformat(timespec="seconds"),
               "source": self._source.describe() if self._source else "",
               "roi_px": int(s["roi_size"]), "scale_bit": int(s["scale_bit"]),
               "flip": bool(s["flip"]), "patched": bool(s["patch_bugs"])}
        if self._pose is not None:
            p, c = self._pose, self._pose["corrected"]
            x, y, z = c["xyz_mm"]; tx, ty, tz = c["euler_deg"]
            row.update({
                "method": p.get("method", "original"),
                "X_mm": x, "Y_mm": y, "Z_mm": z,
                "Tx_deg": tx, "Ty_deg": ty, "Tz_deg": tz,
                "corner_rotation_deg": p["rotation_deg"],
                "fft_angle_roi1_deg": math.degrees(p["raw"]["roi 1 init andgle & pitch"][0]),
                "fft_pitch_roi1_px": p["raw"]["roi 1 init andgle & pitch"][1],
                "fft_angle_center_deg": "" if p.get("magnification_off")
                                        else math.degrees(p["raw"]["roi center angle & pitch"][0]),
                "fft_pitch_center_px": "" if p.get("magnification_off")
                                       else p["raw"]["roi center angle & pitch"][1],
                "mean_corner_x_mm": c["translation_mm"][0],
                "mean_corner_y_mm": c["translation_mm"][1],
                # Blank, not 0 and not a stale reading: the column says "this
                # was not measured", which is a different fact from any number.
                "magnification": "" if p.get("magnification_off") else p["magnification"],
                "magnification_off": bool(p.get("magnification_off")),
                "magnification_off_reason": p.get("magnification_off_reason", ""),
                "error": int(p["error"])})
        if self._mtf is not None:
            m = self._mtf; pr = m["params"]
            at, m50 = m["summary"]["at_read"], m["summary"]["mtf50"]
            row.update({"span_px": pr["span_px"], "pattern_rot_deg": pr["rot_deg"],
                        "roi_half_width_px": pr["half_width"],
                        "roi_len_radial_px": pr["roi_length"]["radial"],
                        "roi_len_offset_px": pr["roi_length"]["offset"],
                        "pixel_pitch_um": pr["pitch_mm"] * 1000.0,
                        "read_lpmm": pr["read_lpmm"],
                        "esf_bin_px": pr["bin_px"], "zero_pad": pr["zero_pad"],
                        "mtf_median": at["median"], "mtf_spread_pct": at["spread_pct"],
                        "mtf_left_minus_right": at["left_minus_right"],
                        "mtf_top_minus_bottom": at["top_minus_bottom"],
                        "mtf_centre_minus_edge": at["centre_minus_edge"],
                        "mtf_centre_minus_edge_max": at["centre_minus_edge_max"],
                        "mtf_centre_minus_edge_worst": at["centre_minus_edge_worst"] or "",
                        "mtf50_median_cy_px": m50["median"],
                        "mtf50_median_lpmm": m50["median"] / pr["pitch_mm"],
                        "mtf50_spread_pct": m50["spread_pct"]})
            for r in m["locations"]:
                k = r["key"]
                row["mtf_%s" % k] = r["mtf_at_read"]
                row["mtf50_%s_cy_px" % k] = r["mtf50_cy_px"]
                row["mtf50_%s_lpmm" % k] = r["mtf50_lpmm"]
                row["edges_%s" % k] = r["n_edges"]
        return row

    def _save_csv(self, path):
        row = self._result_row()
        new = not os.path.isfile(path)
        with open(path, "a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(row.keys()))
            if new: w.writeheader()
            w.writerow(row)

    def _save_json(self, path):
        row = self._result_row()
        if self._pose is not None:
            row["roi_xy"] = {k: list(map(float, v)) for k, v in self._pose["roi_xy"].items()}
            row["as_shipped"] = {
                "rotation_deg": self._pose["as_shipped"]["rotation_deg"],
                "translation_mm": list(self._pose["as_shipped"]["translation_mm"]),
                "free6": list(self._pose["as_shipped"]["free6"]),
                "euler_deg": list(self._pose["as_shipped"]["euler_deg"])}
            row["timing_ms"] = self._pose.get("timing", {})
        if self._mtf is not None:
            row["mtf_sites"] = [
                {kk: (list(map(float, r[kk])) if isinstance(r[kk], np.ndarray) else r[kk])
                 for kk in ("key", "label", "status", "n_edges", "n_expected",
                                      "centre_px", "frame_centre", "site_centre", "rect",
                                      "centre_err_px", "rot_deg", "levels", "contrast",
                                      "mtf50_cy_px", "mtf50_lpmm", "mtf_at_read", "by_kind")}
                for r in self._mtf["locations"]]
        if self._build_meta is not None:
            row["build"] = self._build_meta
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(row, fh, indent=2, default=float)

    # -- help ----------------------------------------------------------------
    def show_about(self):
        QMessageBox.about(self, "About", (
            "<b>%s</b><br><br>"
            "One frame in; six degrees of freedom and five MTFs out.<br><br>"
            "The pose is <code>MAPS_calc.extract_pose.pose_from_image()</code>, which calls "
            "the rig's own <code>CalcPosition.GetPositionMagnification()</code>. The pattern "
            "and the whole ISO 12233 e-SFR chain are "
            "<code>Slanted-star_simulation_260910.py</code>. Neither is reimplemented here: "
            "this window places the target, normalises the levels of a real patch, and lays "
            "the answers out.<br><br>"
            "Every setting is in File → Settings. Theme follows MAPS_6DOF_GUI-1.0.py."
        ) % APP_TITLE)

    def show_conventions(self):
        QMessageBox.information(self, "Conventions && Caveats", (
            "<b>The six numbers</b><br>"
            "X, Y (mm) are the 4-corner mean position on the scale, Z (mm) the homography t_z (<code>xyz_mm</code>); Tx, Ty, Tz (deg) are the Euler "
            "angles recovered from the homography. Tz is the in-plane rotation and should "
            "match the Corner rotation shown beside it.<br><br>"
            "<b>Corner rotation vs FFT angle — two different quantities</b><br>"
            "<i>Corner rotation</i> is <code>pose['rotation_deg']</code> "
            "(<code>result_t</code>): "
            "<code>-(atan2(y4-y1, x4-x1) + atan2(y2-y3, x2-x3)) / 2</code>, the mean angle of "
            "the two diagonals between the <i>decoded scale positions</i> of the four corner "
            "ROIs. It is the rig's rotation output and spans the whole frame, so perspective, "
            "distortion and decode error enter it.<br>"
            "<i>FFT angle</i> is <code>CalcRotationAngle_FFT</code>: the direction of the "
            "grating's spectral peak in one 128×128 window, in image pixels — a local grating "
            "orientation. ROI 1's value only steers <code>GetProfile</code> (initAngle); the "
            "centre's pitch gives the magnification. <code>plot_fft_angle_steps.py</code> "
            "reproduces these, not the Corner rotation.<br>"
            "The two are close in size but not equal, "
            "and they are in different frames, so their signs can be opposite "
            "(e.g. Corner −0.987°, FFT ROI 1 +1.005°).<br><br>"
            "<b>Sign</b><br>"
            "The FFT angle is the negative of the grating's rotation in the frame "
            "(<code>CalcRotationAngle_FFT</code> ends with <code>angle2 *= -1</code>). "
            "A target rotated +7° reads as −7°.<br><br>"
            "<b>Error 6</b><br>"
            "The four ROI separations failed a 0.69–1.87 plausibility check. The shipped "
            "code overwrites the per-ROI decode error with this one, so a decode failure "
            "usually surfaces as 6 rather than its own code.<br><br>"
            "<b>What the stars cost the pose — one number</b><br>"
            "The six DOF come from the four corner ROIs only, and no star touches them: the "
            "pose off a built frame is bit-identical to the pose off the untouched original. "
            "The magnification is the exception. It is <code>center_pitch / 8</code> from "
            "<code>CalcRotationAngle_FFT(roi_center)</code>, which FFTs the <i>top-left "
            "128×128</i> of the 215 px centre ROI — rows 373–501, columns 533–661 on a "
            "1280×960 frame. The centre star covers that window.<br><br>"
            "<b>Skip magnification when the centre is covered</b><br>"
            "On by default. The centre FFT is not run at all — "
            "<code>pose_from_image(magnification=False)</code> — and the panel reads "
            "<i>off</i> with the reason, instead of the 1.30 the FFT returns off a star "
            "where the same frame without one reads 1.00. The decision is automatic: this "
            "window knows when it built the frame, otherwise the MTF pass says whether it "
            "located a star over the centre (which is why the MTF runs first), and with the "
            "MTF off a single 15 ms probe looks at that one patch. Saving a built frame "
            "writes a <code>_build.json</code> beside it, and reopening that frame reads it "
            "back. Untick the box to measure it always, as the rig does. Either way the six "
            "DOF numbers and the error code do not move.<br><br>"
            "<b>Where the stars go</b><br>"
            "The four edge sites are the midpoints of the corner-ROI centres, pulled inward "
            "just far enough that the whole patch fits in the frame. On 1280×960 with a "
            "215 px ROI and a 270 px span the top site moves from y=107 to y=151. Two limits "
            "bound the span, both reported in Settings → MTF: the patches stop being disjoint "
            "past about 285 px, and the ROI half width must fit on a bar (span/18) or the "
            "eight offset edges drop out.<br><br>"
            "<b>MTF chain</b><br>"
            "ISO 12233:2023 e-SFR: slanted-rectangle ROI → 4× oversampled ESF binned at "
            "0.25 px → LSF → Hann apodisation → zero-padded FFT → correction for the binning "
            "and central-difference transfer functions. Each site reports the median over "
            "sixteen edges, and the plotted curve is that same median across the frequency "
            "grid. The panels read the MTF at the read frequency; MTF50 is measured too and "
            "is in the Diagnostics tab and every saved result. The Hann window biases "
            "the MTF upward slightly on a ROI this short — the same bias at every site, so "
            "the field <i>differences</i> are cleaner than the absolute numbers.<br><br>"
            "<b>Fourier transform</b> (MTF Algo → MTF Settings)<br>"
            "The transform stage takes exactly two parameters. The <i>ESF bin width</i> "
            "(0.25 px, ISO's 4× oversampling) is both the binning step and the sample "
            "spacing the FFT is told about, so it goes to <code>esf_from_roi</code> and "
            "<code>mtf_from_esf</code> together — feeding it to one and not the other would "
            "silently rescale the frequency axis. The <i>zero-pad factor</i> (8) adds no "
            "information; it interpolates the frequency grid so MTF50 is read off a fine "
            "axis rather than a 1/(2·half width) step. Neither moves the physics: MTF50 "
            "holds to 0.5 % across bin widths 0.125–0.5 px.<br>"
            "The Hann apodisation and the 0.2 floor on the sinc(f·bin)·sinc(2f·bin) "
            "correction are in the study script's body rather than its signature, so the "
            "dialog reports them as fixed instead of offering controls it cannot honestly "
            "provide.<br><br>"
            "<b>Max (Centre − Edge)</b><br>"
            "The centre's number minus each of the four edge sites' in turn, reported as "
            "whichever of the four differs <i>most</i>, with its sign and the site it came "
            "from. Negative means that edge is sharper than the centre. The mean of the four "
            "is kept in every saved result, but a single soft corner is what an alignment is "
            "judged by and a mean hides it.<br><br>"
            "<b>Defocus reaches the whole field</b><br>"
            "The target is drawn sharp; the defocus and noise in Camera → Camera &amp; Frame "
            "Settings are applied to the MAPS scale as much as to the five stars, because a "
            "lens does not defocus one and leave the other alone. Changing either rebuilds "
            "the frame. The stars are blurred before sampling (the order the MTF theory is "
            "written for) and the scale at sensor resolution, since it is already a "
            "photograph. Past about σ 2 px the blurred scale stops decoding and the pose "
            "returns error 6, while the MTF keeps measuring — the two have different working "
            "ranges on one frame.<br><br>"
            "<b>Levels</b><br>"
            "The measurement chain tests against absolute dark and light levels, because in "
            "the simulator that is what the target is. A real patch is split by Otsu and "
            "affinely rescaled so its two means land on those levels. Nothing about the edge "
            "shape, and so nothing about the MTF, is changed by that.<br><br>"
            "<b>Timing</b> (Diagnostics tab)<br>"
            "The MTF is the added cost over MAPS_6DOF_GUI-1.0.py: about 150 ms for five "
            "sites, roughly half of it locating the stars and half measuring the sixteen "
            "edges each. The pose is ~113 ms with the rig's own profile extractor and ~11 ms "
            "with the vectorised one (File → Computation Method), which is the single "
            "biggest thing you can change.<br><br>"
            "<b>Patch shipped bugs</b><br>"
            "With it on, two defects in CalcPosition.py are worked around without editing "
            "the file: <code>ys[0]</code> uses <code>x_1</code> where it should use "
            "<code>y_1</code>, and <code>DataProcessing2</code> returns 4 values on error "
            "but 5 on success."
        ))

    # -- lifecycle -----------------------------------------------------------
    def closeEvent(self, e):
        self.stop_live()
        for w in (self._worker, self._builder):
            try:
                if w is not None and w.isRunning():
                    w.wait(5000)
            except RuntimeError:
                pass                   # already deleted by finished -> deleteLater
        try: save_settings(self._settings)
        except Exception: pass
        super().closeEvent(e)


# =============================================================================
# Headless self-test - the plumbing, without a screen
# =============================================================================
def self_test(base_path=None, verbose=True):
    """Build a frame and measure it, checking the three claims this file makes:
    the pose is unchanged by the stars, skipping the centre FFT changes nothing
    else, and the tight-bbox ESF is the study script's ESF."""
    global FAST_ESF
    base_path = base_path or default_base_image()
    base = load_frame(base_path)
    S = sim()
    out = {}

    t = time.perf_counter()
    frame, meta = build_alignment_frame(base, span_px=DEFAULT_SPAN_PX,
                                        rot_deg=DEFAULT_ROT_DEG, sigma_px=DEFAULT_SIGMA_PX)
    out["build_ms"] = (time.perf_counter() - t) * 1000.0
    out["meta"] = meta

    # "the stars do not move the pose" is a claim about the STARS, so it is
    # checked on a sharp build.  With defocus on, the scale is blurred too and
    # the pose is expected to move a little - that is the point of the change,
    # and the sweep below is where it is reported.
    sharp, _ = build_alignment_frame(base, span_px=DEFAULT_SPAN_PX,
                                     rot_deg=DEFAULT_ROT_DEG, sigma_px=0.0)
    p0 = pose_from_image(base, fast=True)
    p1 = pose_from_image(sharp, fast=True)
    p2 = pose_from_image(frame, fast=True, magnification=False)
    a = np.array(list(p0["corrected"]["free6"]) + list(p0["corrected"]["euler_deg"]))
    b = np.array(list(p1["corrected"]["free6"]) + list(p1["corrected"]["euler_deg"]))
    c = np.array(list(p2["corrected"]["free6"]) + list(p2["corrected"]["euler_deg"]))
    out["pose_delta"] = float(np.abs(a - b).max())
    out["error"] = (int(p0["error"]), int(p1["error"]))
    out["magnification"] = (p0["magnification"], p1["magnification"], p2["magnification"])

    p3 = pose_from_image(frame, fast=True, magnification=True)
    d = np.array(list(p3["corrected"]["free6"]) + list(p3["corrected"]["euler_deg"]))
    out["mag_off_delta"] = float(np.abs(d - c).max())

    # The defocus now reaches the scale as well as the stars, so the two
    # measurements have different working ranges on the same frame; this is
    # where they part company.
    sweep = []
    for sg in (0.0, 0.4, 0.8, 1.2, 1.6, 2.0):
        fr, _m = build_alignment_frame(base, sigma_px=sg)
        pp = pose_from_image(fr, fast=True, magnification=False)
        mm = measure_field_mtf(fr)
        sweep.append((sg, int(pp["error"]),
                      float(np.abs(np.array(list(pp["corrected"]["free6"])) - a[:3]).max()),
                      mm["summary"]["at_read"]["median"],
                      mm["summary"]["mtf50"]["median"]))
    out["sweep"] = sweep

    # the tight-bbox ESF against the study script's, on every edge of every site
    worst, n = 0.0, 0
    original = S.esf_from_roi

    def spy(img, origin, direction, r_in, r_out, hw, **kw):
        nonlocal worst, n
        x = original(img, origin, direction, r_in, r_out, hw, **kw)
        y = fast_esf_from_roi(img, origin, direction, r_in, r_out, hw, **kw)
        n += 1
        if x is None or y is None:
            assert x is y, "the two ESFs disagree about whether this ROI is usable"
        else:
            worst = max(worst, float(np.abs(x[1] - y[1]).max()),
                        abs(x[2] - y[2]), abs(x[3] - y[3]))
        return x
    was, FAST_ESF = FAST_ESF, False
    S.esf_from_roi = spy
    measure_field_mtf(frame)
    S.esf_from_roi = original
    FAST_ESF = was
    out["esf_edges"], out["esf_delta"] = n, worst

    t = time.perf_counter()
    mtf = measure_field_mtf(frame)
    out["mtf_ms"] = (time.perf_counter() - t) * 1000.0
    out["mtf"] = mtf
    out["blocked"] = centre_star_blocks_magnification(mtf, meta)

    if verbose:
        pitch = mtf["params"]["pitch_mm"]
        print("base            %s  (%dx%d)" % (os.path.basename(base_path),
                                               base.shape[1], base.shape[0]))
        print("built           %d sites, patch %d px, %.0f ms"
              % (len(meta["sites"]), meta["canvas"], out["build_ms"]))
        print("pose delta      %.3e  (0 means the stars did not move the pose, sharp build)"
              % out["pose_delta"])
        print("mag-off delta   %.3e  (0 means skipping the centre FFT moved nothing)"
              % out["mag_off_delta"])
        print("esf twin        %.3e over %d edges  (0 means the tight bbox is exact)"
              % (out["esf_delta"], out["esf_edges"]))
        print("error code      %d -> %d" % out["error"])
        print("magnification   plain %.6f · with stars %.6f · skipped %s"
              % out["magnification"])
        print("")
        print("%-12s %7s %10s %12s %12s %9s" % ("site", "edges", "MTF@read", "MTF50 cy/px",
                                                "MTF50 lp/mm", "rot deg"))
        for r in mtf["locations"]:
            print("%-12s %3d/%-3d %10.4f %12.4f %12.1f %9.3f"
                  % (r["label"], r["n_edges"], r["n_expected"], r["mtf_at_read"],
                     r["mtf50_cy_px"], r["mtf50_lpmm"], r["rot_deg"]))
        s = mtf["summary"]["at_read"]
        print("")
        print("MTF at %g lp/mm: median %.4f   spread %.1f%%   L-R %+.4f   T-B %+.4f   C-E %+.4f"
              % (mtf["params"]["read_lpmm"], s["median"], s["spread_pct"],
                 s["left_minus_right"], s["top_minus_bottom"], s["centre_minus_edge"]))
        f = np.linspace(0, 1.0, 4001)
        truth = S.mtf50(f, S.mtf_theory(f, DEFAULT_SIGMA_PX, 0.0))
        print("MTF50 median %.4f cy/px against a theoretical %.4f at sigma %.2f (Hann bias)"
              % (mtf["summary"]["mtf50"]["median"], truth, DEFAULT_SIGMA_PX))
        print("measured in %.0f ms for %d sites" % (out["mtf_ms"], len(mtf["locations"])))
        print("")
        print("defocus applied to the WHOLE field - the scale blurs with the stars:")
        print("  %6s %7s %14s %10s %12s" % ("sigma", "pose", "|dXYZ| mm", "MTF@read", "MTF50 cy/px"))
        for sg, err, dxyz, at, m50 in out["sweep"]:
            print("  %6.1f %7s %14.5f %10.4f %12.4f"
                  % (sg, "ok" if err == 0 else "err %d" % err, dxyz, at, m50))
        print("  the scale stops decoding before the stars stop measuring")
        print("")
        print("magnification decision from the frame alone: %s%s"
              % ("off" if out["blocked"][0] else "measure",
                 " — %s" % out["blocked"][1] if out["blocked"][1] else ""))
    return out


def main():
    if "--selftest" in sys.argv:
        self_test(); return
    app = QApplication(sys.argv)
    w = AlignmentWindow(); w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
