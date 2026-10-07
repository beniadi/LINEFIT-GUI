# -*- coding: utf-8 -*-
"""ILS Retrieval GUI - linefit 14.x behind one window.

A front end for the linefit ILS retrieval (lft149.exe and lft14.inp in this
folder), in the same window family as Alignment_GUI.py: same stylesheet, same
badge/table/plot conventions, same matplotlib palette.

    python ILS_Retrieval_GUI.py
    python ILS_Retrieval_GUI.py --selftest     # parse/round-trip every lft14.inp, no screen

TWO TASKS
---------
1. Retrieve ILS (linefit mode 3).  The ILS is unknown; linefit fits it together
   with the gas column, baseline and spectral shift.  The ILS tab shows the
   retrieved ILS, the modulation efficiency and the phase error along OPD.

2. Known ILS -> column and path length (linefit mode 4, "fit of aux parms
   only").  The ILS is held at known values - the last retrieval of this
   session, an ilsparms.dat from disk, the template's own values, or a
   simple-model modulation/phase typed in - and linefit fits only the column
   (and baseline, shift, T/p if flagged).  The fitted column then gives the
   path length, using the relation written in the lft14.inp header:

       column [molec/m^2] = 7.243e24 * p_part [mbar] * L [m] / T [K]
       L [m]              = column * T / (7.243e24 * p_part)

   or, if the path length is the known quantity (open path, ambient H2O),
   the partial pressure instead.  T is the fitted gas T when the species has
   "fit gas T" on, otherwise the input T.

ITERATION
---------
linefit reports a column SCALING FACTOR (ergs/colparms.dat, one per species
and microwindow; the mean over microwindows is used, as lft_app does).  With
"Iterate" ticked the scaled column is written back into the input and linefit
is run again until the scale is within the tolerance of 1 - and, when solving
for the partial pressure, p_part is updated with it so that column and p_part
stay consistent (step 5/6 of the COCCON open-path recipe,
examples-win/COCCON/210421-supplement-analysis-open-path-H2O.txt).

WHAT IS EDITED
--------------
lft14.inp is read as its 24 `$`-delimited sections and only the data lines of
the sections this window shows are rewritten; every comment and every section
it does not show is written back byte for byte.  The number of microwindows
and species is taken from the template - change those in Input File (raw
edit) or in the template itself, because they ripple through six sections.

linefit always reads lft14.inp from its working folder.  The first time this
window writes it, the existing file is kept as lft14.inp.bak; an existing .bak
is never replaced, so it stays the file from before the window touched it.

Requires numpy, matplotlib and PyQt5.
"""

import os, sys, json, glob, shutil, time, subprocess, copy
from datetime import datetime

import numpy as np

import matplotlib
matplotlib.use("Agg")

from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel,
    QPushButton, QLineEdit, QFileDialog, QGridLayout, QMenuBar, QAction, QMessageBox, QSpinBox, QComboBox,
    QCheckBox, QSizePolicy, QTabWidget, QTextEdit, QTableWidget, QTableWidgetItem, QScrollArea,
    QHeaderView, QAbstractItemView, QDoubleSpinBox, QFrame, QActionGroup, QDialog, QDialogButtonBox,
    QFormLayout)
from PyQt5.QtCore import Qt, QThread, QTimer, pyqtSignal
from PyQt5.QtGui import QFont, QPixmap, QImage, QColor

HERE = os.path.dirname(os.path.abspath(__file__))

APP_TITLE = "ILS Retrieval 1.0"
WIN_W, WIN_H = 1440, 940

# column [m-2] = COLUMN_FACTOR * p[mbar] * l[m] / T[K]   (lft14.inp, species section)
COLUMN_FACTOR = 7.243e24

N_SECTIONS = 24
(S_FILES, S_OUT, S_MODE, S_MODEL, S_FLAGS, S_MW, S_DEW, S_RESAMP, S_SPECTRA, S_SPECIES, S_BASE, S_ABSC,
 S_CHAN, S_CHAMP, S_NOISE, S_INSTR, S_CELL, S_GRID, S_ITER, S_REG, S_ILS, S_MODPROF, S_MODREG,
 S_PHREG) = range(N_SECTIONS)

MODE_RETRIEVE, MODE_KNOWN = 3, 4
TASKS = ((MODE_RETRIEVE, "Retrieve ILS  (mode 3)"),
         (MODE_KNOWN, "Known ILS → column & path length  (mode 4)"))
ILS_MODELS = ((1, "1: Simple (linear modulation + const. phase)"),
              (2, "2: TCCON"),
              (3, "3: Extended (20 modulation / phase values)"),
              (4, "4: TCCON 14.8"))
APODISATIONS = ((1, "1: Boxcar"), (2, "2: Triangular"), (3, "3: Hamming"),
                (4, "4: Blackman-Harris 3-term"), (5, "5: Blackman-Harris 4-term"),
                (6, "6: Norton-Beer weak"), (7, "7: Norton-Beer medium"), (8, "8: Norton-Beer strong"))
SPEC_FORMATS = ((0, "0: dpt"), (1, "1: bin"), (2, "2: OPUS transmittance"))
SOLVE_PATH, SOLVE_PPART = "path", "ppart"
KNOWN_SOURCES = (("template", "Values in the template"),
                 ("last", "Last retrieval of this session"),
                 ("file", "ilsparms.dat from disk…"),
                 ("manual", "Manual (simple model)"))

SPECIES_COLS = ("#", "T (K)", "Fit T", "p tot", "Fit p", "p part", "L (m)", "Column")
SPECIES_TIPS = ("Species (hover for its linelist)", "Gas temperature [K]", "Fit the gas temperature",
                "Total pressure [mbar]", "Fit the total pressure", "Partial pressure [mbar]",
                "Path length [m] = column · T / (7.243e24 · p_part)", "Column [molec/m²]")


def ensure_dir(p): os.makedirs(p, exist_ok=True); return p
def config_dir():  return ensure_dir(os.path.join(HERE, "Config"))
def results_dir(): return ensure_dir(os.path.join(HERE, "Results"))
def settings_path(): return os.path.join(config_dir(), "ils_retrieval_settings.json")


def default_exe():
    for name in ("lft149.exe", "lft148.exe"):
        p = os.path.join(HERE, name)
        if os.path.isfile(p):
            return p
    found = sorted(glob.glob(os.path.join(HERE, "lft*.exe")))
    found = [p for p in found if "_dbg" not in os.path.basename(p)] or found
    return found[0] if found else os.path.join(HERE, "lft149.exe")


DEFAULTS = {
    "exe": None, "workdir": None, "template": None, "last_spectrum_dir": None,
    "solve_for": SOLVE_PATH, "iterate": True, "max_iter": 5, "tolerance": 1e-4,
}


def load_settings():
    try:
        s = json.load(open(settings_path(), "r", encoding="utf-8")) if os.path.isfile(settings_path()) else {}
        if not isinstance(s, dict): s = {}
    except Exception:
        s = {}
    for k, v in DEFAULTS.items():
        s.setdefault(k, v)
    if not s["exe"]:      s["exe"] = default_exe()
    if not s["workdir"]:  s["workdir"] = os.path.dirname(s["exe"])
    if not s["template"]: s["template"] = os.path.join(s["workdir"], "lft14.inp")
    return s


def save_settings(s):
    p = settings_path(); tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(s, f, indent=2)
    os.replace(tmp, p)


# =============================================================================
# lft14.inp - read as sections, rewrite only the data lines that are edited
# =============================================================================
def ffloat(s):
    return float(s.strip().lower().replace("d", "e"))


def fbool(s):
    return s.strip().strip(".").lower() in ("true", "t")


def fbool_str(b):
    return ".true." if b else ".false."


def ftuple(s):
    a, b = s.strip().strip("()").split(",")[:2]
    return ffloat(a), ffloat(b)


def fmt_g(x, sig=6):
    """Short, Fortran-readable float (no 'nan', always a decimal point or exponent)."""
    s = "%.*g" % (sig, x)
    if "e" not in s and "." not in s:
        s += ".0"
    return s


def column_from_path(path_m, ppart_mbar, T_K):
    return COLUMN_FACTOR * ppart_mbar * path_m / T_K


def path_from_column(column, ppart_mbar, T_K):
    return column * T_K / (COLUMN_FACTOR * ppart_mbar) if ppart_mbar > 0 else float("nan")


def ppart_from_column(column, path_m, T_K):
    return column * T_K / (COLUMN_FACTOR * path_m) if path_m > 0 else float("nan")


class LftInput:
    """lft14.inp as lines, with accessors for the sections the window edits.

    A section's data is the run of non-blank lines that follows its `$` line.
    Everything else - headers, comments, the commented-out alternatives some
    templates keep above a `$` - is never touched.
    """

    def __init__(self, text, crlf=True):
        self.lines = text.splitlines()
        self.crlf = crlf
        self._index()

    @classmethod
    def from_file(cls, path):
        with open(path, "r", encoding="latin-1", newline="") as f:
            raw = f.read()
        return cls(raw, crlf="\r\n" in raw)

    def copy(self):
        return LftInput("\n".join(self.lines), self.crlf)

    def text(self, newline="\n"):
        return newline.join(self.lines) + newline

    def write(self, path):
        with open(path, "w", encoding="latin-1", newline="") as f:
            f.write(self.text("\r\n" if self.crlf else "\n"))

    def _index(self):
        self.dollar = [i for i, l in enumerate(self.lines) if l.strip() == "$"]
        if len(self.dollar) != N_SECTIONS:
            raise ValueError("expected %d '$' sections (linefit 14.x input), found %d"
                             % (N_SECTIONS, len(self.dollar)))

    def _span(self, k):
        s = self.dollar[k] + 1
        e = s
        while e < len(self.lines) and self.lines[e].strip() and self.lines[e].strip() != "$":
            e += 1
        return s, e

    def block(self, k):
        s, e = self._span(k)
        return [l.strip() for l in self.lines[s:e]]

    def set_block(self, k, new_lines):
        s, e = self._span(k)
        self.lines[s:e] = list(new_lines)
        self._index()

    def set_line(self, k, i, value):
        b = self.block(k); b[i] = value; self.set_block(k, b)

    # -- simple scalars --------------------------------------------------------
    @property
    def mode(self): return int(self.block(S_MODE)[0].split()[0])
    @mode.setter
    def mode(self, v): self.set_line(S_MODE, 0, str(int(v)))

    @property
    def ils_model(self): return int(self.block(S_MODEL)[0].split()[0])
    @ils_model.setter
    def ils_model(self, v): self.set_line(S_MODEL, 0, str(int(v)))

    @property
    def n_species(self): return int(self.block(S_FILES)[1].split()[0])

    @property
    def n_mw(self): return int(self.block(S_MW)[0].split()[0])

    @property
    def fit_imag(self): return fbool(self.block(S_FLAGS)[0])

    @property
    def erg_dir(self): return self.block(S_OUT)[0]

    @property
    def iterations(self): return int(self.block(S_ITER)[0].split()[0])
    @iterations.setter
    def iterations(self, v): self.set_line(S_ITER, 0, str(int(v)))

    # -- microwindows and spectra ----------------------------------------------
    def microwindows(self):
        b = self.block(S_MW)
        return [ftuple(l) for l in b[2:2 + self.n_mw]]

    def set_microwindow(self, i, lo, hi):
        self.set_line(S_MW, 2 + i, "(%s,%s)" % (fmt_g(lo, 8), fmt_g(hi, 8)))

    @property
    def spectrum_format(self): return int(self.block(S_SPECTRA)[0].split()[0])
    @spectrum_format.setter
    def spectrum_format(self, v): self.set_line(S_SPECTRA, 0, str(int(v)))

    def spectra(self):
        return self.block(S_SPECTRA)[1:]

    def set_spectrum(self, i, path):
        self.set_line(S_SPECTRA, 1 + i, path)

    # -- species ---------------------------------------------------------------
    def _species_line(self, i):
        return i * (1 + self.n_mw)

    def species(self):
        b = self.block(S_SPECIES)
        out = []
        for i in range(self.n_species):
            f = [x.strip() for x in b[self._species_line(i)].split(",")]
            out.append({"T": ffloat(f[0]), "fitT": fbool(f[1]), "column": ffloat(f[2]),
                        "ptot": ffloat(f[3]), "fitP": fbool(f[4]), "ppart": ffloat(f[5]),
                        "gamma": f[6] if len(f) > 6 else "0.0075"})
        return out

    def set_species(self, i, d):
        self.set_line(S_SPECIES, self._species_line(i),
                      "%s,%s,%.4e,%s,%s,%s,%s" % (fmt_g(d["T"]), fbool_str(d["fitT"]), d["column"],
                                                  fmt_g(d["ptot"]), fbool_str(d["fitP"]),
                                                  fmt_g(d["ppart"]), d["gamma"]))

    def linelists(self):
        b = self.block(S_FILES)
        return [l for l in b[2:] if l.lower().endswith(".par")]

    # -- instrument ------------------------------------------------------------
    def instrument(self):
        b = self.block(S_INSTR)
        return {"apod": int(b[0].split()[0]), "mopd": ffloat(b[1]), "selfapo": fbool(b[2]), "fov": ffloat(b[3])}

    def set_instrument(self, d):
        b = self.block(S_INSTR)
        b[0] = str(int(d["apod"])); b[1] = fmt_g(d["mopd"]); b[2] = fbool_str(d["selfapo"]); b[3] = fmt_g(d["fov"])
        self.set_block(S_INSTR, b)

    # -- regularisation (smooth terms of modulation and phase) -----------------
    def regularisation(self):
        f = self.block(S_REG)[0].split(",")
        return ffloat(f[1]), ffloat(f[3])

    def set_regularisation(self, reg_mod, reg_phase):
        b = self.block(S_REG)
        f = [x.strip() for x in b[0].split(",")]
        f[1] = fmt_g(reg_mod); f[3] = fmt_g(reg_phase)
        b[0] = ",".join(f); self.set_block(S_REG, b)

    # -- ILS parameters --------------------------------------------------------
    def ils_parameters(self):
        out = []
        for l in self.block(S_ILS):
            f = l.replace(",", " ").split()
            if len(f) >= 2:
                out.append((ffloat(f[0]), ffloat(f[1])))
        return out

    def set_ils_parameters(self, pairs):
        """Known ILS into the 'Parameter apo, Parameter Phase' block.

        The block keeps its length: a simple-model pair is written into the
        first line and the rest are left as they were, which is what linefit
        reads for the simple model.
        """
        b = self.block(S_ILS)
        n = max(len(b), len(pairs))
        b = b + ["1.0,0.0"] * (n - len(b))
        for i, (m, p) in enumerate(pairs):
            b[i] = "%s,%s" % (fmt_g(m, 7), fmt_g(p, 7))
        self.set_block(S_ILS, b)

    def summary(self):
        return "%d species | %d MW | mode %d | ILS model %d" % (
            self.n_species, self.n_mw, self.mode, self.ils_model)


# =============================================================================
# linefit outputs
# =============================================================================
def _read_table(path, skip=0):
    rows = []
    with open(path, "r", encoding="latin-1") as f:
        for i, l in enumerate(f):
            if i < skip:
                continue
            try:
                rows.append([ffloat(x) for x in l.split()])
            except ValueError:
                continue
    w = min((len(r) for r in rows), default=0)
    return np.array([r[:w] for r in rows], dtype=float) if rows else np.zeros((0, 0))


def read_colparms(path):
    """{species: [scale per MW]} from colparms.dat."""
    out, cur = {}, None
    with open(path, "r", encoding="latin-1") as f:
        for l in f:
            if l.strip().lower().startswith("species"):
                cur = int(l.split(":")[1]); out[cur] = []
            elif l.strip() and cur is not None:
                out[cur].append(ffloat(l.split()[0]))
    return out


def read_tparms(path):
    out = {}
    if not os.path.isfile(path):
        return out
    with open(path, "r", encoding="latin-1") as f:
        for l in f:
            p = l.split()
            if len(p) >= 2:
                try: out[int(p[0])] = ffloat(p[1])
                except ValueError: pass
    return out


def read_ilsparms(path):
    t = _read_table(path)
    return [(float(r[0]), float(r[1])) for r in t] if t.size else []


def read_results(erg):
    """Everything the tabs show, from one ergs folder."""
    r = {"erg": erg}
    p = os.path.join(erg, "ilsre.dat")
    r["ils"] = _read_table(p) if os.path.isfile(p) else None
    p = os.path.join(erg, "modulat.dat")
    r["modulat"] = _read_table(p, skip=1) if os.path.isfile(p) else None
    p = os.path.join(erg, "ilsparms.dat")
    r["ilsparms"] = read_ilsparms(p) if os.path.isfile(p) else []
    p = os.path.join(erg, "colparms.dat")
    r["colparms"] = read_colparms(p) if os.path.isfile(p) else {}
    r["tparms"] = read_tparms(os.path.join(erg, "Tparms.dat"))
    r["spectra"] = []
    for sp in sorted(glob.glob(os.path.join(erg, "specre*.dat"))):
        t = _read_table(sp)
        if t.size and t.shape[1] >= 4:
            meas, calc = t[:, 1], t[:, 2]
            res = meas - calc
            level = float(np.mean(np.abs(meas))) or 1.0
            r["spectra"].append({"name": os.path.basename(sp), "wn": t[:, 0], "meas": meas, "calc": calc,
                                 "res": res, "rms_pct": 100.0 * float(np.sqrt(np.mean(res ** 2))) / level})
    return r


# =============================================================================
# The worker - write, run, read, and iterate the column
# =============================================================================
class LinefitWorker(QThread):
    line = pyqtSignal(str)
    progress = pyqtSignal(str)
    done = pyqtSignal(dict)

    def __init__(self, exe, workdir, model, solve_for, iterate, max_iter, tol, parent=None):
        super().__init__(parent)
        self.exe, self.workdir, self.model = exe, workdir, model.copy()
        self.solve_for, self.iterate = solve_for, iterate
        self.max_iter, self.tol = max(1, int(max_iter)), float(tol)
        self._proc = None
        self._stop = False

    def stop(self):
        self._stop = True
        if self._proc is not None and self._proc.poll() is None:
            try: self._proc.kill()
            except Exception: pass

    def _run_once(self):
        cmd = [self.exe]
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        self._proc = subprocess.Popen(cmd, cwd=self.workdir, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT, text=True, encoding="latin-1",
                                      errors="replace", creationflags=flags)
        # linefit may ask for <enter> at the end or on a warning; never leave it waiting
        try:
            self._proc.stdin.write("\n" * 10); self._proc.stdin.close()
        except Exception:
            pass
        out = []
        for l in self._proc.stdout:
            l = l.rstrip()
            out.append(l); self.line.emit(l)
        rc = self._proc.wait()
        self._proc = None
        return rc, "\n".join(out)

    def run(self):
        res = {"ok": False, "history": [], "error": None, "model": None}
        t_start = time.time()
        try:
            m = self.model
            erg = os.path.join(self.workdir, m.erg_dir)
            n_runs = self.max_iter if self.iterate else 1
            # the path held fixed when p_part is the unknown: from the first guess, once
            L_fixed = [path_from_column(d["column"], d["ppart"], d["T"]) for d in m.species()]
            for it in range(1, n_runs + 1):
                if self._stop:
                    res["error"] = "stopped"; break
                m.write(os.path.join(self.workdir, "lft14.inp"))
                self.progress.emit("linefit run %d%s…" % (it, " of up to %d" % n_runs if n_runs > 1 else ""))
                self.line.emit("=" * 20 + " linefit run %d " % it + "=" * 20)
                t0 = time.time()
                rc, out = self._run_once()
                if self._stop:
                    res["error"] = "stopped"; break
                spec1 = os.path.join(erg, "specre01.dat")
                if not os.path.isfile(spec1) or os.path.getmtime(spec1) < t0 - 1.0:
                    tail = "\n".join(out.splitlines()[-6:])
                    res["error"] = "linefit produced no new output (exit code %s).\n\n%s" % (rc, tail)
                    break
                r = read_results(erg)
                res.update(r)
                res["warnings"] = [w for w in ("undersampled", "significant spectral detuning", "Shift too big")
                                   if w.lower() in out.lower()]
                sp = m.species()
                step = {"iter": it, "species": []}
                worst = 0.0
                for i, d in enumerate(sp):
                    scales = r["colparms"].get(i + 1, [])
                    scale = float(np.mean(scales)) if scales else float("nan")
                    T = r["tparms"].get(i + 1, d["T"]) if d["fitT"] else d["T"]
                    col = d["column"] * scale
                    if self.solve_for == SOLVE_PPART:
                        L = L_fixed[i]
                        pp = ppart_from_column(col, L, T)
                    else:
                        pp = d["ppart"]
                        L = path_from_column(col, pp, T)
                    step["species"].append({"scale": scale, "scales": scales, "column0": d["column"],
                                            "column": col, "T": T, "ppart": pp, "path": L})
                    if np.isfinite(scale):
                        worst = max(worst, abs(scale - 1.0))
                res["history"].append(step)
                res["ok"] = True
                self.line.emit("column scale: %s" % ", ".join("%.6f" % s["scale"] for s in step["species"]))
                if not self.iterate or worst <= self.tol or it == n_runs:
                    res["converged"] = worst <= self.tol
                    break
                # carry the scaled column (and p_part, if that is the unknown) into the next run
                for i, (d, s) in enumerate(zip(sp, step["species"])):
                    if not np.isfinite(s["scale"]):
                        continue
                    d = dict(d); d["column"] = s["column"]
                    if self.solve_for == SOLVE_PPART and np.isfinite(s["ppart"]):
                        d["ppart"] = s["ppart"]
                    m.set_species(i, d)
            res["model"] = m
        except Exception as e:
            res["error"] = "%s: %s" % (type(e).__name__, e)
        res["elapsed"] = time.time() - t_start
        self.done.emit(res)


# =============================================================================
# Figures - same palette and ink as Alignment_GUI.py
# =============================================================================
SERIES_COLOURS = ("#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4")
INK_PRIMARY, INK_SECONDARY, INK_MUTED = "#0b0b0b", "#52514e", "#8a8983"
GRID_INK, SURFACE = "#e6e6e3", "#ffffff"


def style_axes(ax, base_font):
    ax.set_facecolor(SURFACE)
    ax.grid(True, which="major", color=GRID_INK, linewidth=0.8, linestyle="-")
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID_INK); ax.spines[side].set_linewidth(0.8)
    ax.tick_params(labelsize=base_font, colors=INK_SECONDARY, length=3, width=0.8)
    ax.xaxis.label.set_color(INK_PRIMARY); ax.yaxis.label.set_color(INK_PRIMARY)
    ax.xaxis.label.set_fontsize(base_font + 1); ax.yaxis.label.set_fontsize(base_font + 1)


def style_legend(ax, base_font, loc="best", title=None):
    leg = ax.legend(loc=loc, fontsize=base_font - 0.5, title=title, frameon=True, framealpha=1.0,
                    edgecolor=GRID_INK, facecolor=SURFACE, handlelength=1.8, borderpad=0.6, labelspacing=0.35)
    for t in leg.get_texts():
        t.set_color(INK_SECONDARY)
    if title:
        leg.get_title().set_color(INK_PRIMARY); leg.get_title().set_fontsize(base_font - 0.5)
    leg.set_zorder(4)
    return leg


def _ils_window(x, y):
    """Trim the ILS x range to where it carries signal, with a margin."""
    if len(x) < 3:
        return x.min(), x.max()
    keep = np.abs(y) > 0.05 * np.max(np.abs(y))
    if not keep.any():
        return x.min(), x.max()
    lo, hi = x[keep].min(), x[keep].max()
    half = max(abs(lo), abs(hi)) * 1.4
    return max(x.min(), -half), min(x.max(), half)


def build_ils_figure(res, prev=None, width_in=6.6, height_in=6.0, dpi=100, base_font=9.0):
    """ILS (top) and modulation efficiency / phase error along OPD (bottom)."""
    from matplotlib.figure import Figure
    fig = Figure(figsize=(width_in, height_in), dpi=dpi, facecolor=SURFACE)
    ax1 = fig.add_subplot(211); ax2 = fig.add_subplot(212)
    for ax in (ax1, ax2): style_axes(ax, base_font)

    runs = [(res, "this run", 1.0, "-")]
    if prev is not None and prev is not res:
        runs.insert(0, (prev, "previous run", 0.55, "--"))

    for r, label, alpha, ls in runs:
        prev_style = ls == "--"
        if r.get("ils") is not None and r["ils"].size:
            x, y = r["ils"][:, 0], r["ils"][:, 1]
            ax1.plot(x, y, color=INK_MUTED if prev_style else SERIES_COLOURS[0], linewidth=1.2 if prev_style else 1.8,
                     linestyle=ls, label=label, zorder=3)
        if r.get("modulat") is not None and r["modulat"].size:
            opd, mod, ph = r["modulat"][:, 0], r["modulat"][:, 1], r["modulat"][:, 2]
            ax2.plot(opd, mod, color=INK_MUTED if prev_style else SERIES_COLOURS[0], linewidth=1.2 if prev_style else 1.8,
                     linestyle=ls, marker=None if prev_style else "o", markersize=3.5, markeredgecolor=SURFACE,
                     markeredgewidth=0.6, label="modulation" + (" (previous)" if prev_style else ""), zorder=3)
            if not prev_style:
                axp = ax2.twinx()
                axp.plot(opd, ph, color=SERIES_COLOURS[1], linewidth=1.8, marker="s", markersize=3.2,
                         markeredgecolor=SURFACE, markeredgewidth=0.6, label="phase", zorder=3)
                axp.set_ylabel("phase error (rad)", fontsize=base_font + 1, color=SERIES_COLOURS[1])
                axp.tick_params(labelsize=base_font, colors=INK_SECONDARY, length=3, width=0.8)
                for side in ("top", "left", "bottom"):
                    axp.spines[side].set_visible(False)
                axp.spines["right"].set_color(GRID_INK)
                lim = max(0.02, float(np.max(np.abs(ph))) * 1.3)
                axp.set_ylim(-lim, lim)
                h1, l1 = ax2.get_legend_handles_labels(); h2, l2 = axp.get_legend_handles_labels()
                ax2._phase_handles = (h2, l2)

    if res.get("ils") is not None and res["ils"].size:
        ax1.set_xlim(*_ils_window(res["ils"][:, 0], res["ils"][:, 1]))
    ax1.axhline(0.0, color=INK_MUTED, linewidth=0.8, zorder=2)
    ax1.set_xlabel("wavenumber offset (cm⁻¹)"); ax1.set_ylabel("ILS")
    if len(runs) > 1:
        style_legend(ax1, base_font, loc="upper right")
    ax2.set_xlabel("optical path difference (cm)"); ax2.set_ylabel("modulation efficiency")
    if ax2.lines:
        h, l = ax2.get_legend_handles_labels()
        h2, l2 = getattr(ax2, "_phase_handles", ([], []))
        leg = ax2.legend(h + h2, l + l2, loc="lower left", fontsize=base_font - 0.5, frameon=True, framealpha=1.0,
                         edgecolor=GRID_INK, facecolor=SURFACE)
        for t in leg.get_texts(): t.set_color(INK_SECONDARY)
        leg.set_zorder(5)
    else:
        ax2.text(0.5, 0.5, "no modulat.dat", transform=ax2.transAxes, ha="center", va="center", color=INK_MUTED)
    fig.tight_layout(pad=0.6)
    return fig


def build_fit_figure(res, mw_index=0, width_in=6.6, height_in=6.0, dpi=100, base_font=9.0):
    """Measured vs calculated spectrum (top) and the residual (bottom)."""
    from matplotlib.figure import Figure
    fig = Figure(figsize=(width_in, height_in), dpi=dpi, facecolor=SURFACE)
    gs = fig.add_gridspec(3, 1, hspace=0.08)
    ax1 = fig.add_subplot(gs[:2, 0]); ax2 = fig.add_subplot(gs[2, 0], sharex=ax1)
    for ax in (ax1, ax2): style_axes(ax, base_font)
    sp = res.get("spectra") or []
    if not sp:
        ax1.text(0.5, 0.5, "no specre*.dat", transform=ax1.transAxes, ha="center", va="center", color=INK_MUTED)
        fig.tight_layout(pad=0.6); return fig
    s = sp[min(mw_index, len(sp) - 1)]
    ax1.plot(s["wn"], s["meas"], color=INK_PRIMARY, linewidth=1.0, label="measured", zorder=3)
    ax1.plot(s["wn"], s["calc"], color=SERIES_COLOURS[0], linewidth=1.2, alpha=0.9, label="calculated", zorder=4)
    ax1.set_ylabel("transmittance")
    style_legend(ax1, base_font, loc="lower left", title="MW %d" % (min(mw_index, len(sp) - 1) + 1))
    for lab in ax1.get_xticklabels(): lab.set_visible(False)
    ax2.plot(s["wn"], s["res"], color=SERIES_COLOURS[1], linewidth=0.9, zorder=3)
    ax2.axhline(0.0, color=INK_MUTED, linewidth=0.8, zorder=2)
    ax2.set_xlabel("wavenumber (cm⁻¹)"); ax2.set_ylabel("meas − calc")
    ax2.annotate("RMS %.4f %%" % s["rms_pct"], xy=(1.0, 1.0), xycoords="axes fraction", xytext=(-4, -4),
                 textcoords="offset points", ha="right", va="top", fontsize=base_font - 0.5, color=INK_SECONDARY)
    ax1.set_xlim(s["wn"].min(), s["wn"].max())
    fig.subplots_adjust(left=0.12, right=0.97, top=0.97, bottom=0.09)
    return fig


class FigurePlot(QLabel):
    """A matplotlib figure rendered to a pixmap, re-rendered on a resize timer (as MtfPlot)."""

    def __init__(self, builder, placeholder, *a, **k):
        super().__init__(*a, **k)
        self._builder = builder
        self._args = None
        self._placeholder = placeholder
        self.setAlignment(Qt.AlignCenter)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.setMinimumHeight(260)
        self.setStyleSheet("background:#ffffff; border:1px solid #dde3ea; border-radius:8px; color:#8a8983;")
        self.setText(placeholder)
        self._timer = QTimer(self); self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._render)

    def set_data(self, *args):
        self._args = args if args and args[0] is not None else None
        if self._args is None:
            self.setPixmap(QPixmap()); self.setText(self._placeholder); return
        self._render()

    def figure(self, width_in=7.0, height_in=6.0, dpi=300):
        if self._args is None:
            return None
        return self._builder(*self._args, width_in=width_in, height_in=height_in, dpi=dpi)

    def _render(self):
        if self._args is None:
            return
        w, h = max(260, self.width()), max(200, self.height())
        dpi = 100.0
        try:
            from matplotlib.backends.backend_agg import FigureCanvasAgg
            fig = self._builder(*self._args, width_in=w / dpi, height_in=h / dpi, dpi=dpi)
            canvas = FigureCanvasAgg(fig); canvas.draw()
            buf = np.asarray(canvas.buffer_rgba())
        except Exception as e:                       # a plot is never worth a crash
            self.setText("could not draw: %s" % e); return
        img = QImage(buf.tobytes(), buf.shape[1], buf.shape[0], buf.shape[1] * 4, QImage.Format_RGBA8888)
        self.setText(""); self.setPixmap(QPixmap.fromImage(img))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self._args is not None:
            self._timer.start(120)


# =============================================================================
# The window
# =============================================================================
STYLESHEET = """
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
    QSpinBox:disabled, QDoubleSpinBox:disabled, QComboBox:disabled, QLineEdit:disabled {
        background-color: #f1f5f9; color: #94a3b8;
    }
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
    QPushButton#secondary:disabled { background-color: #f1f5f9; color: #94a3b8; }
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
    QScrollArea { border: none; background: transparent; }
"""

BADGE = ("font-size:17px; font-weight:bold; color:#1f2937; background-color:#e6f3ff; "
         "border:1px solid #1a73e8; padding:5px 8px; border-radius:6px; min-width:96px; "
         "qproperty-alignment: AlignCenter;")
BADGE_ACCENT = BADGE.replace("#e6f3ff", "#dcfce7").replace("#1a73e8", "#15803d")


class IlsWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(WIN_W, WIN_H); self.setMinimumSize(1100, 760)
        self._settings = load_settings()
        self._model = None             # LftInput as loaded (the base everything is written onto)
        self._results = None           # last successful run
        self._prev_results = None      # the one before, overlaid in grey
        self._last_retrieved_ils = None
        self._known_file_ils = None
        self._manual_ils = (1.0, 0.0)
        self._worker = None
        self._backed_up = False
        self._syncing = False
        self._build_menu_bar(); self._build_central()
        self._load_template(self._settings["template"], quiet=True); self._refresh_setup_summary()
        self.statusBar().showMessage("Ready. File → Open Input Template, then Run.")

    # ---------------------------------------------------------------- menu --
    def _build_menu_bar(self):
        mb = QMenuBar(self); self.setMenuBar(mb)

        fm = mb.addMenu("File"); fm.setToolTipsVisible(True)
        # where linefit is and what it reads: actions, so the window keeps its
        # room for the form, as Alignment_GUI.py keeps its frame sources in menus
        self.act_exe = QAction("Linefit Executable…", self)
        self.act_exe.triggered.connect(self.browse_exe); fm.addAction(self.act_exe)
        self.act_workdir = QAction("Working Folder…", self)
        self.act_workdir.triggered.connect(self.browse_workdir); fm.addAction(self.act_workdir)
        self.act_template = QAction("Open Input Template…", self); self.act_template.setShortcut("Ctrl+O")
        self.act_template.triggered.connect(self.browse_template); fm.addAction(self.act_template)
        self._refresh_path_tips()
        fm.addSeparator()
        a = QAction("Load Previous Results (ergs folder)…", self)
        a.setToolTip("Show the outputs of an earlier linefit run without running it again.")
        a.triggered.connect(self.load_ergs); fm.addAction(a)
        fm.addSeparator()
        a = QAction("Save Input File As…", self)
        a.triggered.connect(self.save_input_as); fm.addAction(a)
        self.act_save = QAction("Save Results…", self); self.act_save.setShortcut("Ctrl+S")
        self.act_save.setEnabled(False); self.act_save.triggered.connect(self.save_results); fm.addAction(self.act_save)
        self.act_save_ils = QAction("Save ILS Plot…", self); self.act_save_ils.setEnabled(False)
        self.act_save_ils.triggered.connect(lambda: self.save_plot(self.plot_ils, "ILS")); fm.addAction(self.act_save_ils)
        self.act_save_fit = QAction("Save Fit Plot…", self); self.act_save_fit.setEnabled(False)
        self.act_save_fit.triggered.connect(lambda: self.save_plot(self.plot_fit, "fit")); fm.addAction(self.act_save_fit)
        fm.addSeparator()
        a = QAction("Exit", self); a.triggered.connect(self.close); fm.addAction(a)

        lm = mb.addMenu("Linefit"); lm.setToolTipsVisible(True)
        # the task is a choice of what linefit does, so it sits with Run
        lm.addSection("Task")
        self._task_group = QActionGroup(self); self._task_group.setExclusive(True)
        self._task_actions = {}
        tips = {MODE_RETRIEVE: "linefit mode 3: fit the ILS together with the gas column,\n"
                               "baseline and spectral shift.",
                MODE_KNOWN: "linefit mode 4: keep the ILS fixed at known values and fit the\n"
                            "column, from which the path length (or partial pressure) follows."}
        for code, name in TASKS:
            a = QAction(name.replace("&", "&&"), self, checkable=True); a.setData(code); a.setToolTip(tips[code])
            self._task_group.addAction(a); lm.addAction(a)
            self._task_actions[code] = a
        self._task_actions[MODE_RETRIEVE].setChecked(True)
        self._task_group.triggered.connect(self._on_task_changed)

        # how linefit models the ILS, and where a known one comes from
        lm.addSection("Settings")
        mm = lm.addMenu("ILS Model"); mm.setToolTipsVisible(True)
        self._model_actions = self._radio_menu(mm, ILS_MODELS, ILS_MODELS[0][0], self._on_model_changed)

        self.menu_known = lm.addMenu("Known ILS"); self.menu_known.setToolTipsVisible(True)
        self.act_known_info = QAction("—", self); self.act_known_info.setEnabled(False)
        self.menu_known.addAction(self.act_known_info); self.menu_known.addSeparator()
        self._known_actions = self._radio_menu(self.menu_known, KNOWN_SOURCES, "last", self._on_known_source_changed)
        self._known_actions["file"].setToolTip("The ILS in an ilsparms.dat - pick it with Load ilsparms.dat…")
        self._known_actions["manual"].setToolTip("A simple-model modulation efficiency and phase - set them with\n"
                                                 "Manual ILS Values…")
        self.menu_known.addSeparator()
        a = QAction("Load ilsparms.dat…", self); a.triggered.connect(self.browse_known_ils)
        self.menu_known.addAction(a)
        a = QAction("Manual ILS Values…", self); a.triggered.connect(self.edit_manual_ils)
        self.menu_known.addAction(a)

        sm = lm.addMenu("Solve For"); sm.setToolTipsVisible(True)
        self._solve_actions = self._radio_menu(
            sm, ((SOLVE_PATH, "Path length  (partial pressure known)"),
                 (SOLVE_PPART, "Partial pressure  (path length known)")),
            self._settings["solve_for"], self._on_solve_changed)
        for a in self._solve_actions.values():
            a.setToolTip("column = 7.243e24 · p_part[mbar] · L[m] / T[K]\n"
                         "The fitted column fixes one of p_part and L once the other is known.")
        a = QAction("Column Iteration…", self)
        a.setToolTip("Write the scaled column back into the input and rerun linefit\n"
                     "until the column scale is within the tolerance of 1.")
        a.triggered.connect(self.edit_iteration); lm.addAction(a)
        lm.addSeparator()
        self.act_run = QAction("Run", self); self.act_run.setShortcut("F5")
        self.act_run.triggered.connect(self.run_linefit); lm.addAction(self.act_run)
        self.act_stop = QAction("Stop", self); self.act_stop.setEnabled(False)
        self.act_stop.triggered.connect(self.stop_linefit); lm.addAction(self.act_stop)
        lm.addSeparator()
        a = QAction("Open Working Folder", self)
        a.triggered.connect(lambda: self._open_folder(self._settings["workdir"])); lm.addAction(a)
        a = QAction("Open ergs Folder", self)
        a.triggered.connect(lambda: self._open_folder(self._erg_path())); lm.addAction(a)

        hm = mb.addMenu("Help")
        a = QAction("About", self); a.triggered.connect(self.show_about); hm.addAction(a)
        a = QAction("Path Length && Conventions", self); a.triggered.connect(self.show_conventions); hm.addAction(a)

    def _radio_menu(self, menu, items, current, slot):
        """Exclusive checkable actions for (code, name) items; {code: action}."""
        group = QActionGroup(self); group.setExclusive(True)
        out = {}
        for code, name in items:
            a = QAction(name.replace("&", "&&"), self, checkable=True); a.setData(code)
            group.addAction(a); menu.addAction(a); out[code] = a
        (out.get(current) or next(iter(out.values()))).setChecked(True)
        group.triggered.connect(slot)
        return out

    @staticmethod
    def _checked(actions, default):
        for code, a in actions.items():
            if a.isChecked():
                return code
        return default

    # ------------------------------------------------------------- central --
    def _build_central(self):
        self.setStyleSheet(STYLESHEET)
        c = QWidget(); self.setCentralWidget(c)
        main = QHBoxLayout(c); main.setContentsMargins(10, 10, 10, 10); main.setSpacing(10)

        left_col = QVBoxLayout(); left_col.setSpacing(8)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        holder = QWidget(); holder.setStyleSheet("background: transparent;")
        left = QVBoxLayout(holder); left.setContentsMargins(0, 0, 6, 0); left.setSpacing(10)
        scroll.setWidget(holder)
        left_col.addWidget(scroll, 1)

        self._build_mw_box(left)
        self._build_species_box(left)
        self._build_instrument_box(left)
        left.addStretch(1)
        self._build_run_row(left_col)
        # long combo entries must not set the column's minimum width
        for cmb in holder.findChildren(QComboBox):
            cmb.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            cmb.setMinimumContentsLength(12)
        for ed in holder.findChildren(QLineEdit):
            ed.setMinimumWidth(60)

        right = QVBoxLayout(); right.setSpacing(10)
        self._build_result_tabs(right)

        main.addLayout(left_col, 45); main.addLayout(right, 55)

    # -- left column ---------------------------------------------------------
    def _build_mw_box(self, parent):
        box = QGroupBox("Spectrum && microwindows")
        v = QVBoxLayout(box); v.setContentsMargins(12, 12, 12, 10); v.setSpacing(6)
        row = QHBoxLayout()
        cap = QLabel("Format"); cap.setProperty("muted", True)
        self.cmb_format = QComboBox()
        for code, name in SPEC_FORMATS: self.cmb_format.addItem(name, code)
        b = QPushButton("Spectrum for all MWs…"); b.setObjectName("secondary"); b.clicked.connect(self.browse_spectrum_all)
        row.addWidget(cap); row.addWidget(self.cmb_format); row.addStretch(1); row.addWidget(b)
        v.addLayout(row)
        self.tbl_mw = self._make_table(0, ["MW", "From (cm⁻¹)", "To (cm⁻¹)", "Spectrum"], editable=True)
        self.tbl_mw.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.tbl_mw.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.tbl_mw.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.tbl_mw.cellDoubleClicked.connect(self._on_mw_double_clicked)
        self.tbl_mw.setToolTip("Edit the range in place. Double-click a spectrum to browse for it.\n"
                               "The number of microwindows comes from the template.")
        v.addWidget(self.tbl_mw)
        parent.addWidget(box)

    def _build_species_box(self, parent):
        box = QGroupBox("Gas  (first guess)")
        v = QVBoxLayout(box); v.setContentsMargins(12, 12, 12, 10); v.setSpacing(6)
        self.tbl_sp = self._make_table(0, list(SPECIES_COLS), editable=True)
        h = self.tbl_sp.horizontalHeader()
        for c in range(len(SPECIES_COLS)):
            h.setSectionResizeMode(c, QHeaderView.Stretch)
            self.tbl_sp.horizontalHeaderItem(c).setToolTip(SPECIES_TIPS[c])
        for c in (0, 2, 4, 7): h.setSectionResizeMode(c, QHeaderView.ResizeToContents)
        self.tbl_sp.itemChanged.connect(self._on_species_item_changed)
        v.addWidget(self.tbl_sp)
        note = QLabel("Pressures in mbar, column in molec/m². Path and column are one quantity: "
                      "column = 7.243e24 · p_part · L / T — edit either and the other follows.")
        note.setProperty("muted", True); note.setWordWrap(True)
        v.addWidget(note)
        parent.addWidget(box)

    def _build_instrument_box(self, parent):
        box = QGroupBox("Instrument && retrieval")
        g = QGridLayout(box); g.setContentsMargins(12, 12, 12, 10); g.setHorizontalSpacing(8); g.setVerticalSpacing(6)

        def cap(t, tip=""):
            l = QLabel(t); l.setProperty("muted", True); l.setToolTip(tip); return l
        self.cmb_apod = QComboBox()
        for code, name in APODISATIONS: self.cmb_apod.addItem(name, code)
        self.spin_mopd = QDoubleSpinBox(); self.spin_mopd.setRange(0.01, 1000.0); self.spin_mopd.setDecimals(4)
        self.spin_fov = QLineEdit(); self.spin_fov.setToolTip("aperture radius / focal length of collimator")
        self.chk_selfapo = QCheckBox("Self-apodisation")
        self.spin_iter = QSpinBox(); self.spin_iter.setRange(1, 1000)
        self.ed_regmod = QLineEdit(); self.ed_regph = QLineEdit()
        for w in (self.ed_regmod, self.ed_regph):
            w.setToolTip("Smoothing regularisation (extended model). Larger = smoother ILS.")
        g.addWidget(cap("Apodisation"), 0, 0); g.addWidget(self.cmb_apod, 0, 1, 1, 3)
        g.addWidget(cap("MOPD (cm)"), 1, 0); g.addWidget(self.spin_mopd, 1, 1)
        g.addWidget(cap("Max. inclination (rad)", "aperture radius / focal length of collimator"), 1, 2)
        g.addWidget(self.spin_fov, 1, 3)
        g.addWidget(self.chk_selfapo, 2, 0, 1, 2)
        g.addWidget(cap("Iterations"), 2, 2); g.addWidget(self.spin_iter, 2, 3)
        g.addWidget(cap("Reg. modulation"), 3, 0); g.addWidget(self.ed_regmod, 3, 1)
        g.addWidget(cap("Reg. phase"), 3, 2); g.addWidget(self.ed_regph, 3, 3)
        g.setColumnStretch(1, 1); g.setColumnStretch(3, 1)
        parent.addWidget(box)

    def _build_run_row(self, parent):
        # what the Linefit menu is set to, on one line, so it is visible without opening it
        self.lbl_setup = QLabel("No template loaded — File → Open Input Template")
        self.lbl_setup.setWordWrap(True)
        self.lbl_setup.setStyleSheet("color:#334155; font-size:12px; background:#ffffff; "
                                     "border:1px solid #dde3ea; border-radius:8px; padding:6px 10px;")
        parent.addWidget(self.lbl_setup)
        row = QHBoxLayout(); row.setSpacing(8)
        self.btn_run = QPushButton("▶ Run ILS Retrieval"); self.btn_run.setMinimumHeight(38)
        self.btn_run.clicked.connect(self.run_linefit)
        self.btn_stop = QPushButton("Stop"); self.btn_stop.setObjectName("secondary")
        self.btn_stop.setMinimumHeight(38); self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self.stop_linefit)
        row.addWidget(self.btn_run, 1); row.addWidget(self.btn_stop)
        parent.addLayout(row)
        self.lbl_status = QLabel("Load a template first."); self.lbl_status.setProperty("muted", True)
        self.lbl_status.setWordWrap(True)
        parent.addWidget(self.lbl_status)

    # -- right column --------------------------------------------------------
    def _build_result_tabs(self, parent):
        tabs = QTabWidget(); self._tabs = tabs
        parent.addWidget(tabs, 1)
        self._build_ils_tab(tabs)
        self._build_fit_tab(tabs)
        self._build_path_tab(tabs)
        self._build_input_tab(tabs)
        self._build_log_tab(tabs)
        tabs.currentChanged.connect(self._on_tab_changed)

    def _badges(self, parent_layout, fields, accent=()):
        grid = QGridLayout(); grid.setHorizontalSpacing(8); grid.setVerticalSpacing(6)
        mono = QFont("Consolas"); mono.setPointSize(11)
        out, caps = {}, {}
        for i, (name, tip) in enumerate(fields):
            cap = QLabel(name, alignment=Qt.AlignCenter); cap.setProperty("muted", True); cap.setToolTip(tip)
            val = QLabel("—", alignment=Qt.AlignCenter); val.setFont(mono); val.setToolTip(tip)
            val.setStyleSheet(BADGE_ACCENT if name in accent else BADGE)
            grid.addWidget(cap, 0, i); grid.addWidget(val, 1, i)
            grid.setColumnStretch(i, 1)
            out[name] = val; caps[name] = cap
        parent_layout.addLayout(grid)
        return out, caps

    def _build_ils_tab(self, tabs):
        tab = QWidget(); tabs.addTab(tab, "ILS")
        v = QVBoxLayout(tab); v.setContentsMargins(8, 10, 8, 8); v.setSpacing(8)
        self.lbl_ils, _ = self._badges(v, (
            ("Mod. eff. @ MOPD", "Modulation efficiency at the largest OPD in modulat.dat."),
            ("Phase @ MOPD (rad)", "Phase error at the largest OPD in modulat.dat."),
            ("RMS residual (%)", "RMS of measured − calculated over all microwindows, relative to\n"
                                 "the mean signal."),
            ("Runs", "linefit runs in the last job, and whether the column converged.")))
        box = QGroupBox("ILS and modulation efficiency")
        bv = QVBoxLayout(box); bv.setContentsMargins(12, 12, 12, 10); bv.setSpacing(6)
        self.plot_ils = FigurePlot(build_ils_figure, "Run linefit to plot the ILS.")
        bv.addWidget(self.plot_ils, 1)
        row = QHBoxLayout()
        self.lbl_ils_note = QLabel(""); self.lbl_ils_note.setProperty("muted", True)
        self.btn_use_ils = QPushButton("Use as known ILS →"); self.btn_use_ils.setObjectName("secondary")
        self.btn_use_ils.setEnabled(False)
        self.btn_use_ils.setToolTip("Switch to the known-ILS task with this ILS, to fit the column\n"
                                    "and path length of another spectrum.")
        self.btn_use_ils.clicked.connect(self.use_last_ils)
        row.addWidget(self.lbl_ils_note, 1); row.addWidget(self.btn_use_ils)
        bv.addLayout(row)
        v.addWidget(box, 1)

    def _build_fit_tab(self, tabs):
        tab = QWidget(); tabs.addTab(tab, "Spectrum fit")
        v = QVBoxLayout(tab); v.setContentsMargins(8, 10, 8, 8); v.setSpacing(8)
        row = QHBoxLayout()
        cap = QLabel("Microwindow"); cap.setProperty("muted", True)
        self.cmb_fit_mw = QComboBox(); self.cmb_fit_mw.setMinimumWidth(220)
        self.cmb_fit_mw.currentIndexChanged.connect(self._redraw_fit)
        row.addWidget(cap); row.addWidget(self.cmb_fit_mw); row.addStretch(1)
        v.addLayout(row)
        box = QGroupBox("Measured and calculated")
        bv = QVBoxLayout(box); bv.setContentsMargins(12, 12, 12, 10)
        self.plot_fit = FigurePlot(build_fit_figure, "Run linefit to plot the fit.")
        bv.addWidget(self.plot_fit, 1)
        v.addWidget(box, 1)

    def _build_path_tab(self, tabs):
        tab = QWidget(); tabs.addTab(tab, "Path length")
        v = QVBoxLayout(tab); v.setContentsMargins(8, 10, 8, 8); v.setSpacing(8)
        self.lbl_path, self.cap_path = self._badges(v, (
            ("Column scale", "Mean column scaling factor over microwindows (colparms.dat), species 1,\n"
                             "of the LAST run."),
            ("Column (m⁻²)", "First-guess column × scale, species 1."),
            ("T used (K)", "Fitted gas T (Tparms.dat) when 'Fit T' is on, else the input T."),
            ("Result", "L = column · T / (7.243e24 · p_part)"),
            ), accent=("Result",))
        self.cap_path["Result"].setText("Path length (m)")
        self.lbl_path_mode = QLabel(""); self.lbl_path_mode.setProperty("muted", True); self.lbl_path_mode.setWordWrap(True)
        v.addWidget(self.lbl_path_mode)

        box = QGroupBox("Per species")
        bv = QVBoxLayout(box); bv.setContentsMargins(12, 12, 12, 10)
        self.tbl_path = self._make_table(0, ["Species", "Scale", "Column (m⁻²)", "T (K)", "p part (mbar)", "Path (m)"])
        bv.addWidget(self.tbl_path)
        v.addWidget(box)

        box = QGroupBox("Iterations")
        bv = QVBoxLayout(box); bv.setContentsMargins(12, 12, 12, 10)
        self.tbl_hist = self._make_table(0, ["Run", "Species", "Scale", "Column (m⁻²)", "p part (mbar)", "Path (m)"])
        bv.addWidget(self.tbl_hist); bv.addStretch(1)
        v.addWidget(box, 1)

        btn_row = QHBoxLayout(); btn_row.addStretch(1)
        self.btn_apply_col = QPushButton("Write fitted column into form"); self.btn_apply_col.setObjectName("secondary")
        self.btn_apply_col.setEnabled(False)
        self.btn_apply_col.setToolTip("Put the last fitted column (and p_part when solving for it) into the\n"
                                      "Gas table as the first guess of the next run.")
        self.btn_apply_col.clicked.connect(self.apply_fitted_column)
        btn_row.addWidget(self.btn_apply_col)
        v.addLayout(btn_row)

    def _build_input_tab(self, tabs):
        tab = QWidget(); tabs.addTab(tab, "Input file")
        v = QVBoxLayout(tab); v.setContentsMargins(8, 10, 8, 8); v.setSpacing(8)
        note = QLabel("The lft14.inp the next run will write, built from the form. Edit it here for anything the "
                      "form does not cover (number of MWs, baseline, channeling…) and press Apply.")
        note.setProperty("muted", True); note.setWordWrap(True); v.addWidget(note)
        self.txt_input = QTextEdit(); self.txt_input.setLineWrapMode(QTextEdit.NoWrap)
        self.txt_input.setFontFamily("Consolas"); self.txt_input.setFontPointSize(9)
        self.txt_input.setAcceptRichText(False)
        v.addWidget(self.txt_input, 1)
        row = QHBoxLayout(); row.addStretch(1)
        b = QPushButton("Refresh from form"); b.setObjectName("secondary"); b.clicked.connect(self._refresh_input_preview)
        row.addWidget(b)
        b = QPushButton("Apply text to form"); b.clicked.connect(self._apply_raw_text)
        row.addWidget(b)
        v.addLayout(row)

    def _build_log_tab(self, tabs):
        tab = QWidget(); tabs.addTab(tab, "Log")
        lv = QVBoxLayout(tab); lv.setContentsMargins(8, 10, 8, 8); lv.setSpacing(8)
        self.txt_log = QTextEdit(); self.txt_log.setReadOnly(True)
        self.txt_log.setLineWrapMode(QTextEdit.NoWrap)
        self.txt_log.setFontFamily("Consolas"); self.txt_log.setFontPointSize(9)
        lv.addWidget(self.txt_log, 1)
        brow = QHBoxLayout(); brow.addStretch(1)
        b = QPushButton("Clear"); b.setObjectName("secondary"); b.setMaximumWidth(100)
        b.clicked.connect(self.txt_log.clear); brow.addWidget(b)
        lv.addLayout(brow)

    def _make_table(self, n_rows, headers, editable=False):
        t = QTableWidget(n_rows, len(headers))
        t.setHorizontalHeaderLabels(headers)
        t.verticalHeader().setVisible(False)
        h = t.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        for c in range(1, len(headers)):
            h.setSectionResizeMode(c, QHeaderView.Stretch)
        if not editable:
            t.setEditTriggers(QAbstractItemView.NoEditTriggers)
            t.setSelectionMode(QAbstractItemView.NoSelection)
            t.setFocusPolicy(Qt.NoFocus)
        else:
            t.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed
                              | QAbstractItemView.AnyKeyPressed)
            t.setSelectionMode(QAbstractItemView.SingleSelection)
        t.setAlternatingRowColors(True); t.setShowGrid(True)
        t.setStyleSheet("""
            QTableWidget {
                background-color: #ffffff; border: 1px solid #dde3ea; border-radius: 0px;
                gridline-color: #dde3ea; alternate-background-color: #f7fafc;
                selection-background-color: #dbeafe; selection-color: #0f172a;
            }
        """)
        h.setStyleSheet("""
            QHeaderView::section {
                background-color: #f0f4f8; color: #475569; font-weight: 800;
                border: none; border-right: 1px solid #dde3ea; border-bottom: 2px solid #94a3b8;
                padding: 6px 10px; font-size: 12px;
            }
        """)
        t.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        h.setFixedHeight(30); t.verticalHeader().setDefaultSectionSize(28)
        self._fit_table_height(t)
        return t

    def _fit_table_height(self, t, max_rows=8):
        rows = max(1, min(t.rowCount(), max_rows))
        t.setFixedHeight(30 + 28 * rows + 2 * t.frameWidth())
        t.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded if t.rowCount() > max_rows else Qt.ScrollBarAlwaysOff)

    def _cell(self, text, editable=False, mono=True, align=Qt.AlignCenter):
        it = QTableWidgetItem(text); it.setTextAlignment(align)
        if mono:
            f = QFont("Consolas"); f.setPointSize(10); it.setFont(f)
        if not editable:
            it.setFlags(it.flags() & ~Qt.ItemIsEditable)
        return it

    def _check_cell(self, checked):
        it = QTableWidgetItem("")
        it.setFlags((it.flags() | Qt.ItemIsUserCheckable) & ~Qt.ItemIsEditable)
        it.setCheckState(Qt.Checked if checked else Qt.Unchecked)
        return it

    # ------------------------------------------------------------- helpers --
    def log(self, msg):
        self.txt_log.append("[%s] %s" % (datetime.now().strftime("%H:%M:%S"), msg))

    def _set_status(self, text, colour="#64748b"):
        self.lbl_status.setText(text)
        self.lbl_status.setStyleSheet("color:%s; font-size:12px;" % colour)

    def _erg_path(self):
        erg = self._model.erg_dir if self._model else "ergs"
        return os.path.join(self._settings["workdir"], erg)

    def _open_folder(self, path):
        if not os.path.isdir(path):
            QMessageBox.information(self, APP_TITLE, "Folder does not exist:\n%s" % path); return
        if sys.platform == "win32":
            os.startfile(path)
        else:
            subprocess.Popen(["xdg-open", path])

    def _save_settings(self):
        s = self._settings
        s["solve_for"] = self._solve_for()
        try: save_settings(s)
        except Exception as e: self.log("could not save settings: %s" % e)

    def _refresh_path_tips(self):
        s = self._settings
        self.act_exe.setToolTip("The linefit executable, e.g. lft149.exe.\nNow: %s" % s["exe"])
        self.act_workdir.setToolTip("Where linefit runs: it reads lft14.inp here and resolves the hit, spectra\n"
                                    "and the output folder (ergs) relative to it.\nNow: %s" % s["workdir"])
        self.act_template.setToolTip("The lft14.inp the form is built from. Everything this window does not\n"
                                     "show is written back unchanged.\nNow: %s" % s["template"])
        if hasattr(self, "lbl_setup"):
            self.lbl_setup.setToolTip("Executable:  %s\nWorking folder:  %s\nTemplate:  %s\n\n"
                                      "Task, ILS model, known ILS, solve-for and iteration are set\n"
                                      "in the Linefit menu." % (s["exe"], s["workdir"], s["template"]))

    def _rel_to_workdir(self, path):
        wd = os.path.abspath(self._settings["workdir"])
        p = os.path.abspath(path)
        try:
            if os.path.commonpath([wd, p]) == wd:
                return os.path.relpath(p, wd).replace("/", "\\")
        except ValueError:
            pass
        return p

    # -------------------------------------------------------- browse/load --
    def browse_exe(self):
        p, _ = QFileDialog.getOpenFileName(self, "Linefit executable", os.path.dirname(self._settings["exe"]),
                                           "Executables (*.exe);;All files (*)")
        if p:
            self._settings["exe"] = os.path.normpath(p)
            if not self._settings["workdir"]:
                self._settings["workdir"] = os.path.dirname(os.path.normpath(p))
            self._refresh_path_tips(); self._save_settings()
            self.log("linefit executable: %s" % self._settings["exe"])

    def browse_workdir(self):
        p = QFileDialog.getExistingDirectory(self, "Linefit working folder", self._settings["workdir"])
        if p:
            self._settings["workdir"] = os.path.normpath(p)
            self._refresh_path_tips(); self._save_settings()
            self.log("working folder: %s" % self._settings["workdir"])

    def browse_template(self):
        start = os.path.dirname(self._settings["template"]) or self._settings["workdir"]
        p, _ = QFileDialog.getOpenFileName(self, "Linefit input template", start, "Linefit input (*.inp);;All files (*)")
        if p:
            self._load_template(os.path.normpath(p))

    def _load_template(self, path, quiet=False):
        try:
            m = LftInput.from_file(path)
            m.species(); m.microwindows(); m.instrument()          # fail now, not at Run
        except Exception as e:
            if not quiet:
                QMessageBox.warning(self, APP_TITLE, "Could not read %s:\n%s" % (path, e))
            self.log("template not loaded: %s (%s)" % (path, e))
            self._set_status("Open an lft14.inp template (File → Open Input Template).", "#b45309")
            return False
        self._model = m
        self._settings["template"] = path
        self._refresh_path_tips()
        self._model_to_form(m)
        self.log("template loaded: %s — %s" % (path, m.summary()))
        self._set_status("Template loaded: %s" % m.summary())
        self._save_settings()
        return True

    def _model_to_form(self, m):
        self._syncing = True
        try:
            self._set_task(m.mode if m.mode in (MODE_RETRIEVE, MODE_KNOWN) else MODE_RETRIEVE)
            if m.ils_model in self._model_actions: self._model_actions[m.ils_model].setChecked(True)
            self.cmb_format.setCurrentIndex(max(0, self.cmb_format.findData(m.spectrum_format)))

            mws, specs = m.microwindows(), m.spectra()
            self.tbl_mw.setRowCount(len(mws))
            self.cmb_format.setMinimumContentsLength(20)
            for i, (lo, hi) in enumerate(mws):
                self.tbl_mw.setItem(i, 0, self._cell(str(i + 1)))
                self.tbl_mw.setItem(i, 1, self._cell(fmt_g(lo, 8), True))
                self.tbl_mw.setItem(i, 2, self._cell(fmt_g(hi, 8), True))
                it = self._cell(specs[i] if i < len(specs) else "", True, mono=True,
                                align=Qt.AlignVCenter | Qt.AlignLeft)
                it.setToolTip(it.text()); self.tbl_mw.setItem(i, 3, it)
            self._fit_table_height(self.tbl_mw, 6)

            sp = m.species(); lls = m.linelists()
            self.tbl_sp.setRowCount(len(sp))
            for i, d in enumerate(sp):
                name = os.path.basename(lls[i]) if i < len(lls) else ""
                it = self._cell(str(i + 1)); it.setToolTip(name)
                self.tbl_sp.setItem(i, 0, it)
                self.tbl_sp.setItem(i, 1, self._cell(fmt_g(d["T"]), True))
                self.tbl_sp.setItem(i, 2, self._check_cell(d["fitT"]))
                self.tbl_sp.setItem(i, 3, self._cell(fmt_g(d["ptot"]), True))
                self.tbl_sp.setItem(i, 4, self._check_cell(d["fitP"]))
                self.tbl_sp.setItem(i, 5, self._cell(fmt_g(d["ppart"]), True))
                self.tbl_sp.setItem(i, 6, self._cell("%.5g" % path_from_column(d["column"], d["ppart"], d["T"]), True))
                self.tbl_sp.setItem(i, 7, self._cell("%.4e" % d["column"], True))
            self._fit_table_height(self.tbl_sp, 5)

            ins = m.instrument()
            self.cmb_apod.setCurrentIndex(max(0, self.cmb_apod.findData(ins["apod"])))
            self.spin_mopd.setValue(ins["mopd"]); self.spin_fov.setText(fmt_g(ins["fov"]))
            self.chk_selfapo.setChecked(ins["selfapo"])
            self.spin_iter.setValue(m.iterations)
            rm, rp = m.regularisation()
            self.ed_regmod.setText(fmt_g(rm)); self.ed_regph.setText(fmt_g(rp))

            pairs = m.ils_parameters()
            if pairs:
                self._manual_ils = (pairs[0][0], pairs[0][1])
            # a mode-4 template carries its known ILS; use it until this session retrieves one
            if m.mode == MODE_KNOWN and not self._last_retrieved_ils and self._known_src() == "last":
                self._known_actions["template"].setChecked(True)
        finally:
            self._syncing = False
        self._on_task_changed(); self._on_model_changed()
        self._refresh_input_preview()

    def _float_cell(self, t, r, c, what):
        it = t.item(r, c)
        try:
            return ffloat(it.text())
        except (ValueError, AttributeError):
            raise ValueError("%s, row %d: '%s' is not a number" % (what, r + 1, it.text() if it else ""))

    def _form_to_model(self):
        """A fresh copy of the template with the form written into it."""
        if self._model is None:
            raise ValueError("no template loaded")
        m = self._model.copy()
        m.mode = self._task()
        m.ils_model = self._ils_model()
        m.spectrum_format = self.cmb_format.currentData()
        for i in range(self.tbl_mw.rowCount()):
            lo = self._float_cell(self.tbl_mw, i, 1, "Microwindow"); hi = self._float_cell(self.tbl_mw, i, 2, "Microwindow")
            if hi <= lo:
                raise ValueError("Microwindow %d: 'To' must be above 'From'" % (i + 1))
            m.set_microwindow(i, lo, hi)
            spec = self.tbl_mw.item(i, 3).text().strip()
            if not spec:
                raise ValueError("Microwindow %d has no spectrum" % (i + 1))
            m.set_spectrum(i, spec)
        base = m.species()
        for i in range(self.tbl_sp.rowCount()):
            d = dict(base[i])
            d["T"] = self._float_cell(self.tbl_sp, i, 1, "Gas T")
            d["fitT"] = self.tbl_sp.item(i, 2).checkState() == Qt.Checked
            d["ptot"] = self._float_cell(self.tbl_sp, i, 3, "Gas p tot")
            d["fitP"] = self.tbl_sp.item(i, 4).checkState() == Qt.Checked
            d["ppart"] = self._float_cell(self.tbl_sp, i, 5, "Gas p part")
            d["column"] = self._float_cell(self.tbl_sp, i, 7, "Gas column")
            m.set_species(i, d)
        m.set_instrument({"apod": self.cmb_apod.currentData(), "mopd": self.spin_mopd.value(),
                          "selfapo": self.chk_selfapo.isChecked(), "fov": ffloat(self.spin_fov.text())})
        m.iterations = self.spin_iter.value()
        m.set_regularisation(ffloat(self.ed_regmod.text()), ffloat(self.ed_regph.text()))
        if m.mode == MODE_KNOWN:
            pairs = self._known_pairs()
            if pairs is None:
                raise ValueError("Known ILS: no ILS available from '%s' (Linefit → Known ILS)"
                                 % dict(KNOWN_SOURCES)[self._known_src()])
            if self._ils_model() == 3 and len(pairs) < 20:
                raise ValueError("Known ILS has %d value pair(s) but the extended model needs 20.\n"
                                 "Use the simple model, or an ilsparms.dat from an extended retrieval." % len(pairs))
            if self._ils_model() == 1:
                pairs = pairs[:1]
            m.set_ils_parameters(pairs)
        return m

    # ------------------------------------------------------ form reactions --
    def _task(self):
        a = self._task_group.checkedAction()
        return a.data() if a is not None else MODE_RETRIEVE

    def _set_task(self, code):
        self._task_actions[code].setChecked(True)

    def _ils_model(self): return self._checked(self._model_actions, 1)
    def _known_src(self): return self._checked(self._known_actions, "last")
    def _solve_for(self): return self._checked(self._solve_actions, SOLVE_PATH)

    def _on_task_changed(self, *_):
        known = self._task() == MODE_KNOWN
        self.menu_known.setEnabled(known)
        self.btn_run.setText("▶ Run Known-ILS Fit (column && path length)" if known else "▶ Run ILS Retrieval")
        self._refresh_setup_summary()

    def _on_model_changed(self, *_):
        ext = self._ils_model() == 3
        self.ed_regmod.setEnabled(ext); self.ed_regph.setEnabled(ext)
        self._refresh_setup_summary()

    def _on_solve_changed(self, *_):
        self._save_settings(); self._refresh_setup_summary()

    def _on_known_source_changed(self, action=None):
        # picking "file" or "manual" from the menu opens what fills it
        if isinstance(action, QAction) and not self._syncing:
            if self._known_src() == "file" and self._known_file_ils is None:
                QTimer.singleShot(0, self.browse_known_ils)
            elif self._known_src() == "manual":
                QTimer.singleShot(0, self.edit_manual_ils)
        self._refresh_setup_summary()

    def browse_known_ils(self):
        p, _ = QFileDialog.getOpenFileName(self, "Known ILS (ilsparms.dat)", self._erg_path(),
                                           "ILS parameters (ilsparms*.dat);;All files (*)")
        if p:
            pairs = read_ilsparms(p)
            if not pairs:
                QMessageBox.warning(self, APP_TITLE, "No modulation/phase pairs found in\n%s" % p)
            else:
                self._known_file_ils = (p, pairs)
                self._known_actions["file"].setChecked(True)
                self.log("known ILS: %d pair(s) from %s" % (len(pairs), p))
        if self._known_src() == "file" and self._known_file_ils is None:
            self._known_actions["last"].setChecked(True)          # cancelled with nothing to fall back on
        self._refresh_setup_summary()

    def _small_dialog(self, title, box_title):
        dlg = QDialog(self); dlg.setWindowTitle(title); dlg.setStyleSheet(STYLESHEET)
        v = QVBoxLayout(dlg); v.setContentsMargins(14, 14, 14, 12); v.setSpacing(10)
        box = QGroupBox(box_title); f = QFormLayout(box); f.setContentsMargins(12, 16, 12, 10)
        f.setHorizontalSpacing(10); f.setVerticalSpacing(8)
        v.addWidget(box)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Cancel).setObjectName("secondary")
        bb.accepted.connect(dlg.accept); bb.rejected.connect(dlg.reject); v.addWidget(bb)
        return dlg, f

    def edit_manual_ils(self):
        dlg, f = self._small_dialog("Manual ILS Values", "Simple ILS model")
        me = QDoubleSpinBox(); me.setRange(0.5, 1.5); me.setDecimals(4); me.setSingleStep(0.001)
        me.setValue(self._manual_ils[0])
        me.setToolTip("Modulation efficiency at MOPD (linear decrease from 1 at ZPD).")
        ph = QDoubleSpinBox(); ph.setRange(-1.0, 1.0); ph.setDecimals(5); ph.setSingleStep(0.0005)
        ph.setValue(self._manual_ils[1]); ph.setToolTip("Constant phase error.")
        f.addRow("Modulation efficiency", me); f.addRow("Phase (rad)", ph)
        if dlg.exec_() == QDialog.Accepted:
            self._manual_ils = (me.value(), ph.value())
            self._known_actions["manual"].setChecked(True)
            self.log("known ILS: manual, modulation %.4f, phase %.5g rad" % self._manual_ils)
        self._refresh_setup_summary()

    def edit_iteration(self):
        s = self._settings
        dlg, f = self._small_dialog("Column Iteration", "Column iteration")
        chk = QCheckBox("Iterate until the column scale converges"); chk.setChecked(bool(s["iterate"]))
        chk.setToolTip("Write the scaled column (and p_part, when solving for it) back into the\n"
                       "input and rerun linefit until the column scale is within the tolerance of 1.")
        n = QSpinBox(); n.setRange(1, 20); n.setValue(int(s["max_iter"]))
        tol = QLineEdit("%g" % s["tolerance"])
        tol.setToolTip("Stop when |column scale − 1| is below this for every species.")
        chk.toggled.connect(n.setEnabled); chk.toggled.connect(tol.setEnabled)
        n.setEnabled(chk.isChecked()); tol.setEnabled(chk.isChecked())
        f.addRow(chk); f.addRow("Max. linefit runs", n); f.addRow("Tolerance", tol)
        if dlg.exec_() != QDialog.Accepted:
            return
        try:
            t = float(tol.text())
            if t <= 0:
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, APP_TITLE, "Tolerance must be a positive number."); return
        s["iterate"] = chk.isChecked(); s["max_iter"] = n.value(); s["tolerance"] = t
        self._save_settings(); self._refresh_setup_summary()

    def _known_pairs(self):
        src = self._known_src()
        if src == "template":
            return self._model.ils_parameters() if self._model else None
        if src == "last":
            return self._last_retrieved_ils
        if src == "file":
            return self._known_file_ils[1] if self._known_file_ils else None
        return [tuple(self._manual_ils)]

    def _known_summary(self):
        """(text, warn) describing the known ILS the next run would use."""
        pairs = self._known_pairs()
        src = self._known_src()
        if not pairs:
            return ({"last": "no retrieval yet in this session — run the ILS retrieval first",
                     "file": "no ilsparms.dat chosen"}.get(src, "no ILS values"), True)
        where = (" from %s" % os.path.basename(self._known_file_ils[0])
                 if src == "file" and self._known_file_ils else "")
        txt = "%d pair(s)%s, ME %.4f, phase %.4g rad" % (len(pairs), where, pairs[0][0], pairs[0][1])
        model = self._ils_model()
        if model == 1 and len(pairs) > 1:
            return txt + " — the simple model uses only the first pair; use the model it was retrieved with", True
        if model == 3 and len(pairs) < 20:
            return txt + " — the extended model needs 20 pairs", True
        return txt, False

    def _refresh_setup_summary(self, *_):
        """One line over Run saying what the Linefit menu is set to."""
        if not hasattr(self, "lbl_setup"):
            return
        s = self._settings
        known = self._task() == MODE_KNOWN
        parts = ["<b>%s</b>" % ("Known ILS → column &amp; path length" if known else "Retrieve ILS"),
                 "ILS model %d" % self._ils_model()]
        warn = False
        txt, w = self._known_summary()
        self.act_known_info.setText(txt)
        if known:
            warn = w
            parts.append("ILS: %s, %s" % (dict(KNOWN_SOURCES)[self._known_src()].rstrip("…").lower(), txt))
        parts.append("solve for %s" % ("p_part" if self._solve_for() == SOLVE_PPART else "path length"))
        parts.append("iterate ≤ %d runs, tol %g" % (s["max_iter"], s["tolerance"]) if s["iterate"]
                     else "no iteration")
        tmpl = ("%s — %s" % (os.path.basename(s["template"]), self._model.summary()) if self._model
                else "no template — File → Open Input Template")
        self.lbl_setup.setText("%s<br><span style='color:#64748b'>%s · change in the Linefit menu</span>"
                               % (" · ".join(parts), tmpl))
        fg, bg, bd = ("#92400e", "#fffbeb", "#fcd34d") if warn else ("#334155", "#ffffff", "#dde3ea")
        self.lbl_setup.setStyleSheet("color:%s; font-size:12px; background:%s; border:1px solid %s; "
                                     "border-radius:8px; padding:6px 10px;" % (fg, bg, bd))

    def _on_species_item_changed(self, item):
        if self._syncing:
            return
        r, c = item.row(), item.column()
        if c not in (1, 5, 6, 7):
            return
        try:
            T = ffloat(self.tbl_sp.item(r, 1).text()); pp = ffloat(self.tbl_sp.item(r, 5).text())
            L = ffloat(self.tbl_sp.item(r, 6).text()); col = ffloat(self.tbl_sp.item(r, 7).text())
        except (ValueError, AttributeError):
            return
        self._syncing = True
        try:
            if c == 6:                                             # path edited -> column
                self.tbl_sp.item(r, 7).setText("%.4e" % column_from_path(L, pp, T))
            elif c == 7 or c == 1:                                 # column or T edited -> path
                self.tbl_sp.item(r, 6).setText("%.5g" % path_from_column(col, pp, T))
            elif c == 5:                                           # p_part edited: keep the known one fixed
                if self._solve_for() == SOLVE_PPART:
                    self.tbl_sp.item(r, 7).setText("%.4e" % column_from_path(L, pp, T))
                else:
                    self.tbl_sp.item(r, 6).setText("%.5g" % path_from_column(col, pp, T))
        finally:
            self._syncing = False

    def browse_spectrum_all(self):
        self._browse_spectrum(None)

    def _on_mw_double_clicked(self, row, col):
        if col == 3:
            self._browse_spectrum(row)

    def _browse_spectrum(self, row):
        start = self._settings.get("last_spectrum_dir") or os.path.join(self._settings["workdir"], "spectra")
        p, _ = QFileDialog.getOpenFileName(self, "Measured spectrum", start, "All files (*)")
        if not p:
            return
        self._settings["last_spectrum_dir"] = os.path.dirname(p); self._save_settings()
        rel = self._rel_to_workdir(p)
        rows = range(self.tbl_mw.rowCount()) if row is None else [row]
        for r in rows:
            self.tbl_mw.item(r, 3).setText(rel); self.tbl_mw.item(r, 3).setToolTip(rel)
        if " " in rel:
            self.log("note: the spectrum path contains spaces; if linefit cannot read it, move or rename it.")

    def _on_tab_changed(self, idx):
        if self._tabs.tabText(idx) == "Input file":
            self._refresh_input_preview()

    def _refresh_input_preview(self):
        try:
            text = self._form_to_model().text()
        except Exception as e:
            text = "# cannot build the input file from the form:\n# %s\n" % e
        self.txt_input.setPlainText(text)

    def _apply_raw_text(self):
        try:
            m = LftInput(self.txt_input.toPlainText(), self._model.crlf if self._model else True)
            m.species(); m.microwindows(); m.instrument()
        except Exception as e:
            QMessageBox.warning(self, APP_TITLE, "The text is not a valid lft14.inp:\n%s" % e); return
        self._model = m
        self._model_to_form(m)
        self.log("input text applied to the form — %s" % m.summary())
        self._set_status("Raw input applied: %s" % m.summary())

    # ------------------------------------------------------------------ run --
    def run_linefit(self):
        if self._worker is not None:
            return
        exe = self._settings["exe"]; wd = self._settings["workdir"]
        if not os.path.isfile(exe):
            QMessageBox.warning(self, APP_TITLE, "Linefit executable not found:\n%s" % exe); return
        if not os.path.isdir(wd):
            QMessageBox.warning(self, APP_TITLE, "Working folder not found:\n%s" % wd); return
        try:
            m = self._form_to_model()
            tol = float(self._settings["tolerance"])
        except Exception as e:
            QMessageBox.warning(self, APP_TITLE, str(e)); return
        missing = [s for s in m.spectra()[:m.n_mw] if not os.path.isfile(os.path.join(wd, s))]
        if missing:
            QMessageBox.warning(self, APP_TITLE, "Spectrum not found (relative to the working folder):\n%s"
                                % "\n".join(sorted(set(missing)))); return
        os.makedirs(os.path.join(wd, m.erg_dir), exist_ok=True)
        os.makedirs(os.path.join(wd, m.block(S_OUT)[1]), exist_ok=True)

        inp = os.path.join(wd, "lft14.inp")
        # The backup is the lft14.inp from before this window first wrote one, so it is
        # made once and never replaced: a later session would otherwise back up a file
        # this window had already rewritten, and the original would be lost.
        if not self._backed_up and os.path.isfile(inp):
            if os.path.exists(inp + ".bak"):
                self._backed_up = True
            else:
                try:
                    shutil.copy2(inp, inp + ".bak"); self._backed_up = True
                    self.log("existing lft14.inp kept as lft14.inp.bak")
                except Exception as e:
                    self.log("could not back up lft14.inp: %s" % e)

        self._save_settings()
        known = m.mode == MODE_KNOWN
        iterate = bool(self._settings["iterate"])
        self._job = {"mode": m.mode, "solve_for": self._solve_for(), "iterate": iterate, "spectra": m.spectra()[:m.n_mw],
                     "started": datetime.now().isoformat(timespec="seconds"), "ils_model": m.ils_model}
        self.log("run: %s, ILS model %d, %d MW, spectrum %s%s" % (
            "known ILS (mode 4)" if known else "ILS retrieval (mode 3)", m.ils_model, m.n_mw,
            m.spectra()[0] if m.spectra() else "?", ", iterating column" if iterate else ""))
        self._worker = LinefitWorker(exe, wd, m, self._solve_for(), iterate,
                                     int(self._settings["max_iter"]), tol, self)
        self._worker.line.connect(self.txt_log.append)
        self._worker.progress.connect(lambda s: self._set_status(s, "#1d4ed8"))
        self._worker.done.connect(self._on_done)
        self._set_busy(True)
        self._worker.start()

    def stop_linefit(self):
        if self._worker is not None:
            self._worker.stop(); self._set_status("Stopping…", "#b45309")

    def _set_busy(self, busy):
        self.btn_run.setEnabled(not busy); self.act_run.setEnabled(not busy)
        self.btn_stop.setEnabled(busy); self.act_stop.setEnabled(busy)

    def _on_done(self, res):
        self._worker.wait(); self._worker = None
        self._set_busy(False)
        if not res.get("ok"):
            err = res.get("error") or "unknown failure"
            self._set_status("linefit failed: %s" % err.splitlines()[0], "#b91c1c")
            self.log("FAILED: %s" % err)
            if err != "stopped":
                QMessageBox.warning(self, APP_TITLE, "linefit failed.\n\n%s\n\nSee the Log tab for its output." % err)
            return
        res["job"] = self._job
        res["inp_text"] = res["model"].text() if res.get("model") else ""
        if res.get("error") == "stopped":
            self.log("stopped after %d run(s); showing the last completed one" % len(res["history"]))
        self._show_results(res)
        n = len(res["history"])
        conv = res.get("converged")
        msg = "Done in %.1f s, %d run%s" % (res["elapsed"], n, "s" if n > 1 else "")
        iterated = res["job"].get("iterate")
        if iterated:
            msg += " — column converged" if conv else " — column NOT converged within %d runs" % n
        if res.get("warnings"):
            msg += " — linefit warned: %s" % ", ".join(res["warnings"])
        self._set_status(msg, "#15803d" if (conv or not iterated) and not res.get("warnings")
                         else "#b45309")
        self.log(msg)
        if res["job"]["mode"] == MODE_RETRIEVE and res.get("ilsparms"):
            self._last_retrieved_ils = res["ilsparms"]
            self.btn_use_ils.setEnabled(True)
            self._refresh_setup_summary()
        self._tabs.setCurrentIndex(2 if res["job"]["mode"] == MODE_KNOWN else 0)

    def _show_results(self, res):
        if self._results is not None:
            self._prev_results = self._results
        self._results = res
        for a in (self.act_save, self.act_save_ils, self.act_save_fit):
            a.setEnabled(True)
        self.btn_apply_col.setEnabled(bool(res.get("history")))

        # ILS tab
        mod = res.get("modulat")
        if mod is not None and mod.size:
            self.lbl_ils["Mod. eff. @ MOPD"].setText("%.4f" % mod[-1, 1])
            self.lbl_ils["Phase @ MOPD (rad)"].setText("%.4g" % mod[-1, 2])
        else:
            for k in ("Mod. eff. @ MOPD", "Phase @ MOPD (rad)"): self.lbl_ils[k].setText("—")
        sp = res.get("spectra") or []
        if sp:
            allres = np.concatenate([s["res"] for s in sp]); allmeas = np.concatenate([s["meas"] for s in sp])
            rms = 100.0 * float(np.sqrt(np.mean(allres ** 2))) / (float(np.mean(np.abs(allmeas))) or 1.0)
            self.lbl_ils["RMS residual (%)"].setText("%.4f" % rms)
        else:
            self.lbl_ils["RMS residual (%)"].setText("—")
        n = len(res.get("history", []))
        self.lbl_ils["Runs"].setText("%d%s" % (n, " ✓" if res.get("converged") else "") if n else "—")
        job = res.get("job", {})
        what = "fixed (known ILS, mode 4)" if job.get("mode") == MODE_KNOWN else "retrieved (mode 3)"
        self.lbl_ils_note.setText("ILS %s, model %s.%s" % (
            what, job.get("ils_model", "?"), "  Grey dashed: previous run." if self._prev_results else ""))
        self.plot_ils.set_data(res, self._prev_results)

        # fit tab
        self.cmb_fit_mw.blockSignals(True)
        cur = self.cmb_fit_mw.currentIndex()
        self.cmb_fit_mw.clear()
        for i, s in enumerate(sp):
            self.cmb_fit_mw.addItem("MW %d  (%.1f–%.1f cm⁻¹, RMS %.3f %%)" % (i + 1, s["wn"].min(), s["wn"].max(),
                                                                          s["rms_pct"]))
        self.cmb_fit_mw.setCurrentIndex(min(max(cur, 0), len(sp) - 1) if sp else -1)
        self.cmb_fit_mw.blockSignals(False)
        self._redraw_fit()

        # path tab
        hist = res.get("history") or []
        last = hist[-1]["species"] if hist else []
        solve = job.get("solve_for", SOLVE_PATH)
        if last:
            s0 = last[0]
            self.lbl_path["Column scale"].setText("%.5f" % s0["scale"])
            self.lbl_path["Column (m⁻²)"].setText("%.4e" % s0["column"])
            self.lbl_path["T used (K)"].setText("%.2f" % s0["T"])
        ppart = solve == SOLVE_PPART
        self.cap_path["Result"].setText("Partial p (mbar)" if ppart else "Path length (m)")
        self.lbl_path["Result"].setToolTip("p_part = column · T / (7.243e24 · L)" if ppart
                                           else "L = column · T / (7.243e24 · p_part)")
        self.lbl_path["Result"].setText("%.5g" % (s0["ppart"] if ppart else s0["path"]) if last else "—")
        if solve == SOLVE_PPART:
            self.lbl_path_mode.setText("Solving for the partial pressure with the path length held at the first-guess "
                                       "value:  p_part = column · T / (7.243e24 · L).")
        else:
            self.lbl_path_mode.setText("Solving for the path length with the partial pressure as given:  "
                                       "L = column · T / (7.243e24 · p_part).")
        if job.get("mode") == MODE_RETRIEVE:
            self.lbl_path_mode.setText(self.lbl_path_mode.text() + "  The ILS was fitted in this run; for a "
                                       "path length with a characterised ILS use the known-ILS task.")
        self.tbl_path.setRowCount(len(last))
        for i, s in enumerate(last):
            vals = [str(i + 1), "%.5f" % s["scale"], "%.4e" % s["column"], "%.2f" % s["T"],
                    "%.5g" % s["ppart"], "%.5g" % s["path"]]
            for c, v in enumerate(vals):
                self.tbl_path.setItem(i, c, self._cell(v))
            if len(s["scales"]) > 1:
                self.tbl_path.item(i, 1).setToolTip("per MW: " + ", ".join("%.5f" % x for x in s["scales"]))
        self._fit_table_height(self.tbl_path, 5)
        rows = [(h["iter"], i + 1, s) for h in hist for i, s in enumerate(h["species"])]
        self.tbl_hist.setRowCount(len(rows))
        for r, (it, spn, s) in enumerate(rows):
            for c, v in enumerate([str(it), str(spn), "%.6f" % s["scale"], "%.4e" % s["column"],
                                   "%.5g" % s["ppart"], "%.5g" % s["path"]]):
                self.tbl_hist.setItem(r, c, self._cell(v))
        self._fit_table_height(self.tbl_hist, 8)

    def _redraw_fit(self, *_):
        if self._results is None:
            return
        self.plot_fit.set_data(self._results, max(0, self.cmb_fit_mw.currentIndex()))

    def use_last_ils(self):
        if not self._last_retrieved_ils:
            return
        self._set_task(MODE_KNOWN); self._on_task_changed()
        self._known_actions["last"].setChecked(True); self._on_known_source_changed()
        self._set_status("Known ILS set from the last retrieval. Choose the spectrum to analyse and Run.")

    def apply_fitted_column(self):
        if not self._results or not self._results.get("history"):
            return
        last = self._results["history"][-1]["species"]
        solve = self._results.get("job", {}).get("solve_for", SOLVE_PATH)
        self._syncing = True
        try:
            for i, s in enumerate(last[:self.tbl_sp.rowCount()]):
                if not np.isfinite(s["scale"]):
                    continue
                self.tbl_sp.item(i, 7).setText("%.4e" % s["column"])
                if solve == SOLVE_PPART and np.isfinite(s["ppart"]):
                    self.tbl_sp.item(i, 5).setText(fmt_g(s["ppart"]))
                T = ffloat(self.tbl_sp.item(i, 1).text()); pp = ffloat(self.tbl_sp.item(i, 5).text())
                self.tbl_sp.item(i, 6).setText("%.5g" % path_from_column(s["column"], pp, T))
        finally:
            self._syncing = False
        self.log("fitted column written into the Gas table")

    # --------------------------------------------------------------- files --
    def load_ergs(self):
        p = QFileDialog.getExistingDirectory(self, "linefit output folder (ergs)", self._erg_path())
        if not p:
            return
        try:
            r = read_results(p)
        except Exception as e:
            QMessageBox.warning(self, APP_TITLE, "Could not read %s:\n%s" % (p, e)); return
        if r["ils"] is None and not r["spectra"]:
            QMessageBox.warning(self, APP_TITLE, "No linefit outputs in\n%s" % p); return
        # path numbers need the input that produced them: use the one saved beside them, else the form
        m = None
        for cand in (os.path.join(p, "lft14.inp"), os.path.join(os.path.dirname(p), "lft14.inp")):
            if os.path.isfile(cand):
                try: m = LftInput.from_file(cand); break
                except Exception: pass
        if m is None:
            try: m = self._form_to_model()
            except Exception: m = self._model
        hist = []
        if m is not None and r["colparms"]:
            step = {"iter": 1, "species": []}
            for i, d in enumerate(m.species()):
                scales = r["colparms"].get(i + 1, [])
                scale = float(np.mean(scales)) if scales else float("nan")
                T = r["tparms"].get(i + 1, d["T"]) if d["fitT"] else d["T"]
                col = d["column"] * scale
                step["species"].append({"scale": scale, "scales": scales, "column0": d["column"], "column": col,
                                        "T": T, "ppart": d["ppart"], "path": path_from_column(col, d["ppart"], T)})
            hist.append(step)
        r.update({"ok": True, "history": hist, "converged": None, "model": m,
                  "job": {"mode": m.mode if m else MODE_RETRIEVE, "solve_for": SOLVE_PATH,
                          "ils_model": m.ils_model if m else "?", "spectra": m.spectra() if m else []},
                  "inp_text": m.text() if m else ""})
        self._show_results(r)
        if r["ilsparms"]:
            self._last_retrieved_ils = r["ilsparms"]; self.btn_use_ils.setEnabled(True)
            self._refresh_setup_summary()
        self.log("loaded results from %s" % p)
        self._set_status("Showing results from %s" % p)

    def save_input_as(self):
        try:
            m = self._form_to_model()
        except Exception as e:
            QMessageBox.warning(self, APP_TITLE, str(e)); return
        p, _ = QFileDialog.getSaveFileName(self, "Save input file", self._settings["workdir"],
                                           "Linefit input (*.inp);;All files (*)")
        if p:
            m.write(p); self.log("input saved: %s" % p)

    def save_results(self):
        if not self._results:
            return
        job = self._results.get("job", {})
        spec = os.path.basename(job.get("spectra", ["run"])[0]) if job.get("spectra") else "run"
        name = "%s_%s_%s" % (datetime.now().strftime("%y%m%d_%H%M%S"), spec.replace(".", "_"),
                             "knownILS" if job.get("mode") == MODE_KNOWN else "ILS")
        dest = QFileDialog.getExistingDirectory(self, "Save results under", results_dir())
        if not dest:
            return
        out = ensure_dir(os.path.join(dest, name))
        erg = self._results.get("erg")
        if erg and os.path.isdir(erg):
            for f in os.listdir(erg):
                src = os.path.join(erg, f)
                if os.path.isfile(src): shutil.copy2(src, out)
        with open(os.path.join(out, "lft14.inp"), "w", encoding="latin-1") as f:
            f.write(self._results.get("inp_text", ""))
        hist = self._results.get("history") or []
        summary = {"saved": datetime.now().isoformat(timespec="seconds"), "job": job,
                   "converged": self._results.get("converged"), "warnings": self._results.get("warnings", []),
                   "ilsparms": self._results.get("ilsparms"),
                   "history": [{"iter": h["iter"], "species": [{k: (float(v) if isinstance(v, (float, np.floating))
                                                                   else v) for k, v in s.items()}
                                                              for s in h["species"]]} for h in hist]}
        with open(os.path.join(out, "summary.json"), "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
        with open(os.path.join(out, "log.txt"), "w", encoding="utf-8") as f:
            f.write(self.txt_log.toPlainText())
        for plot, fname in ((self.plot_ils, "ILS.png"), (self.plot_fit, "fit.png")):
            fig = plot.figure(7.0, 6.0, 200)
            if fig is not None:
                fig.savefig(os.path.join(out, fname), facecolor=SURFACE)
        self.log("results saved: %s" % out)
        self._set_status("Results saved to %s" % out, "#15803d")

    def save_plot(self, plot, stem):
        fig = plot.figure(7.0, 6.0, 300)
        if fig is None:
            return
        p, _ = QFileDialog.getSaveFileName(self, "Save %s plot" % stem, os.path.join(results_dir(), stem + ".png"),
                                           "PNG (*.png);;SVG (*.svg);;PDF (*.pdf)")
        if p:
            fig.savefig(p, facecolor=SURFACE); self.log("plot saved: %s" % p)

    # ---------------------------------------------------------------- help --
    def show_about(self):
        QMessageBox.about(self, APP_TITLE,
                          "<b>%s</b><br>A front end for linefit 14.x (F. Hase, KIT): ILS retrieval from gas-cell "
                          "or open-path spectra, and column / path-length fits with a known ILS.<br><br>"
                          "Hase, Blumenstock &amp; Paton-Walsh, Appl. Opt. 38, 3417 (1999)." % APP_TITLE)

    def show_conventions(self):
        QMessageBox.information(self, "Path length & conventions",
            "Column and path length\n"
            "    column [m⁻²] = 7.243e24 · p_part [mbar] · L [m] / T [K]\n"
            "    (the relation in the lft14.inp species header)\n\n"
            "linefit fits a column SCALING FACTOR (ergs/colparms.dat); the fitted column is the first guess "
            "times its mean over the microwindows. T is the fitted gas T (ergs/Tparms.dat) when 'Fit T' is on.\n\n"
            "Solve for path length: p_part is taken as known (e.g. a cell fill pressure, or a hygrometer for "
            "ambient H2O).\nSolve for partial pressure: L is held at the first-guess path; p_part is updated "
            "together with the column when iterating, as in the COCCON open-path recipe.\n\n"
            "Known ILS: linefit mode 4 keeps the 'Parameter apo, Parameter Phase' block fixed. The simple model "
            "uses one pair (modulation efficiency at MOPD, phase); the extended model 20 pairs, as written "
            "to ergs/ilsparms.dat by an extended retrieval. Use the same ILS model the ILS was retrieved with.\n\n"
            "Iterate: the scaled column (and p_part if solved for) is written back and linefit rerun until "
            "|scale − 1| < tol.")

    def closeEvent(self, e):
        if self._worker is not None:
            self._worker.stop(); self._worker.wait(3000)
        self._save_settings()
        super().closeEvent(e)


# =============================================================================
# self test
# =============================================================================
def self_test(verbose=True):
    files = sorted(set(glob.glob(os.path.join(HERE, "*.inp"))
                       + glob.glob(os.path.join(HERE, "examples-win", "**", "lft14.inp"), recursive=True)
                       + glob.glob(os.path.join(HERE, "input files compilation", "*.inp"))))
    bad = 0
    for p in files:
        try:
            m = LftInput.from_file(p)
            with open(p, "r", encoding="latin-1", newline="") as f:
                raw = f.read()
            assert m.text("\r\n" if m.crlf else "\n").rstrip("\r\n") == raw.rstrip("\r\n"), "round trip differs"
            sp, mw, ins = m.species(), m.microwindows(), m.instrument()
            m2 = m.copy()
            m2.mode = 4; m2.set_ils_parameters([(0.95, -0.003)])
            for i, d in enumerate(sp): m2.set_species(i, d)
            for i, (lo, hi) in enumerate(mw): m2.set_microwindow(i, lo, hi)
            m2.set_instrument(ins)
            m3 = LftInput(m2.text())
            assert m3.mode == 4 and abs(m3.ils_parameters()[0][0] - 0.95) < 1e-12
            for a, b in zip(m3.species(), sp):
                for k in ("T", "ptot", "ppart"):
                    assert abs(a[k] - b[k]) <= 1e-5 * max(1.0, abs(b[k])), k
                assert abs(a["column"] - b["column"]) <= 1e-4 * b["column"]
            assert len(m3.lines) == len(m.lines), "line count changed"
            if verbose:
                print("ok   %-90s %s" % (os.path.relpath(p, HERE), m.summary()))
        except Exception as e:
            bad += 1
            print("FAIL %-90s %s" % (os.path.relpath(p, HERE), e))
    L = path_from_column(column_from_path(4.01, 8.77, 295.35), 8.77, 295.35)
    assert abs(L - 4.01) < 1e-12
    print("%d file(s), %d failed" % (len(files), bad))
    return bad == 0


def main():
    if "--selftest" in sys.argv:
        sys.exit(0 if self_test() else 1)
    app = QApplication(sys.argv)
    w = IlsWindow(); w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
