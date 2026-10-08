# LINEFIT-GUI
A front end for linefit 14.x (F. Hase, KIT): ILS retrieval from gas-cell or open-path spectra, and column / path-length fits with a known ILS. "Hase, Blumenstock &amp;amp; Paton-Walsh, Appl. Opt. 38, 3417 (1999)"

## Running

```
python ILS_Retrieval_GUI.py
python ILS_Retrieval_GUI.py --selftest     # parse/round-trip every lft14.inp, no screen
```

Requires numpy, matplotlib (>= 3.6) and PyQt5. `gui_common.py` (the shared stylesheet and plot style) must sit next to `ILS_Retrieval_GUI.py`. Put `lft149.exe`, `lft14.inp`, `hit/` and `spectra/` in the same folder.

## Retrieval results

Below, the GUI shows a mode 3 ILS retrieval of an open-path H2O spectrum (COCCON SN206, `spectra/COCCON/SN206/240202_ILS_H2O-boxcar.0101`). The run uses one microwindow from 7000 to 7400 cm⁻¹, ILS model 1 (simple), boxcar apodisation and MOPD 1.8 cm. The results were loaded from `ergs/` with **File → Load Previous Results (ergs folder)…**.

### ILS tab

![ILS tab](docs/images/gui_ils_tab.png)

The badges summarise the retrieval:

| Quantity | Value | Meaning |
|---|---|---|
| Mod. eff. @ MOPD | 0.9491 | Modulation efficiency at the largest OPD (`modulat.dat`). 1 is an ideal instrument. |
| Phase @ MOPD | −0.003272 rad | Phase error at the largest OPD. |
| RMS residual | 0.1843 % | RMS of measured − calculated over all microwindows, relative to the mean signal. |
| Runs | 1 | linefit runs in the job. A ✓ marks a column that converged when iterating. |

- **Top panel:** the retrieved ILS (`ilsre.dat`) against wavenumber offset. The x range is trimmed to the part of the ILS that carries signal. After a second run, the previous ILS appears as a grey dashed line for comparison.
- **Bottom panel:** modulation efficiency (blue, left axis) and phase error (orange, right axis) against optical path difference. With the simple model, modulation falls linearly from 1 at ZPD to 0.949 at MOPD, and the phase is a constant −0.0033 rad. That is a small loss of modulation and a near-zero phase error.

**Use as known ILS →** switches to the known-ILS task (mode 4) with this ILS, so you can fit the column and path length of other spectra.

### Spectrum fit tab

![Spectrum fit tab](docs/images/gui_fit_tab.png)

- **Top panel:** measured (blue) and calculated (orange) transmittance for the microwindow chosen in the combo box (`specre*.dat`). The two curves lie on top of each other across the H2O lines.
- **Bottom panel:** the residual, measured − calculated. It is noise-like, within about ±0.003, with no systematic structure at the line centres, and its RMS is 0.1843 %. Structure at the lines (W-shapes or asymmetric features) would point to a wrong ILS width or phase.

### Path length tab

![Path length tab](docs/images/gui_path_tab.png)

linefit fits a column scaling factor (`colparms.dat`). The GUI converts the scaled column to a path length with the relation from the `lft14.inp` header:

```
column [molec/m²] = 7.243e24 · p_part [mbar] · L [m] / T [K]
```

| Quantity | Value |
|---|---|
| Column scale | 1.00004 |
| Column | 2.6004e23 molec/m² |
| T used (fitted gas T) | 301.33 K |
| p_part | 8.99 mbar |
| **Path length** | **1.2034 m** |

A scale this close to 1 means the first-guess column (and so the path length) was already consistent with the spectrum. The Iterations table lists every run when column iteration is on (**Linefit → Column Iteration…**). **Write fitted column into form** copies the result back into the gas table for the next run.

### Exported figures

**File → Save Results…** writes these figures in the same style:

| ILS | Spectrum fit |
|---|---|
| ![ILS](docs/images/ILS.png) | ![Fit](docs/images/fit.png) |
