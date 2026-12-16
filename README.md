# vasp-band-engine

Zero-dependency Python engine for automated VASP electronic structure workflows (`RELAX -> SCF -> BAND`), cross-stage parameter validation, high-symmetry $k$-path generation, and band-edge feature extraction.

## Core Capabilities

- **Cross-Stage Physics Consistency Validator (`validator.py`)**: Enforces parameter alignment (`ENCUT`, `ISPIN`, `IVDW`, `GGA`, `LDIPOL`) across `RELAX`, `SCF`, and `BAND` stages, and catches common VASP pitfalls (e.g., `ISMEAR = -5` under `Line-mode` $k$-paths or missing `ICHARG = 11`).
- **Zero-Dependency Symmetry & K-Path Generator (`kpath.py`)**: Parses direct lattice vectors from `POSCAR`/`CONTCAR` to classify 2D hexagonal, 2D square, and 3D cubic lattices and generates `Line-mode` `KPOINTS` without heavy external dependencies.
- **Band-Edge & Effective Mass Feature Extractor (`extractor.py`)**: Parses `EIGENVAL` to locate exact VBM/CBM coordinates, classifies `DIRECT` / `INDIRECT` / `METAL` behavior, and computes electron/hole effective masses ($m^*/m_0$) via non-uniform second-order finite differences in reciprocal space.
- **Automated Workflow Derivation (`workflow.py`)**: Clones converged `CONTCAR` and derives standardized `02_scf` and `03_band` working directories from a completed `RELAX` run.

## Quick Start

```bash
# 1. Run unit test suite
python3 -m unittest discover -s tests -v

# 2. Extract band gap, VBM/CBM, and carrier effective masses
python3 band_engine.py extract -p examples/MoS2_2D/POSCAR -e examples/MoS2_2D/EIGENVAL

# 3. Generate high-symmetry KPOINTS from POSCAR
python3 band_engine.py kpath -p examples/MoS2_2D/POSCAR -o KPOINTS_band
