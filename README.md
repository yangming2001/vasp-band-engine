# vasp-band-engine

[English](#english) | [中文](#chinese)

---

## English

A zero-dependency Python engine for automated VASP electronic structure workflows (`RELAX -> SCF -> BAND`), cross-stage parameter consistency validation, high-symmetry $k$-path generation, and band-edge physical feature extraction.

### Core Capabilities

- **Cross-Stage Physics Consistency Validator (`validator.py`)**: Enforces parameter alignment (`ENCUT`, `ISPIN`, `IVDW`, `GGA`, `LDIPOL`) across `RELAX`, `SCF`, and `BAND` stages, catching common VASP pitfalls (e.g., `ISMEAR = -5` under `Line-mode` $k$-paths or missing `ICHARG = 11`).
- **Zero-Dependency Symmetry & K-Path Generator (`kpath.py`)**: Parses direct lattice vectors from `POSCAR`/`CONTCAR` to classify 2D hexagonal, 2D square, and 3D cubic lattices and generates `Line-mode` `KPOINTS` without heavy external libraries.
- **Band-Edge & Effective Mass Feature Extractor (`extractor.py`)**: Parses `EIGENVAL` to locate exact VBM/CBM coordinates, classifies `DIRECT` / `INDIRECT` / `METAL` behavior, and computes electron/hole effective masses ($m^*/m_0$) via non-uniform second-order finite differences in reciprocal space.
- **Automated Workflow Derivation (`workflow.py`)**: Clones converged `CONTCAR` structures and derives standardized `02_scf` and `03_band` working directories from a completed `RELAX` run.

### Quick Start

bash
# 1. Run unit test suite
python3 -m unittest discover -s tests -v

# 2. Extract band gap, VBM/CBM, and carrier effective masses
python3 band_engine.py extract -p examples/MoS2_2D/POSCAR -e examples/MoS2_2D/EIGENVAL

# 3. Generate high-symmetry KPOINTS from POSCAR
python3 band_engine.py kpath -p examples/MoS2_2D/POSCAR -o KPOINTS_band

---

<a id="chinese"></a>

## 中文

零第三方依赖的 VASP 电子结构高通量计算与物理特征提取引擎，覆盖 `RELAX -> SCF -> BAND` 跨步物理参数一致性校验、高对称 $k$ 路径自动生成及能带边带物理特征自动化提取。

### 核心模块

- **跨步物理一致性校验器（`validator.py`）**：自动校验结构优化（`RELAX`）、静态自洽（`SCF`）与能带计算（`BAND`）三阶段 `INCAR` 中 `ENCUT`、`ISPIN`、`IVDW`、`GGA`、`LDIPOL` 等关键物理参数的一致性，自动拦截线模式 `ISMEAR = -5` 或缺失 `ICHARG = 11` 等常见错误。
- **零依赖晶格解析与高对称 $k$ 路径生成器（`kpath.py`）**：直接解析 `POSCAR`/`CONTCAR` 正格子基矢与晶角，自动识别二维六角、二维四方及三维立方晶系并派生标准 `Line-mode` 格式 `KPOINTS`。
- **带边特征与载流子有效质量提取器（`extractor.py`）**：解析 `EIGENVAL` 精确定位价带顶（VBM）与导带底（CBM）坐标，自动判定直接带隙（`DIRECT`）、间接带隙（`INDIRECT`）或金属性（`METAL`），并在倒空间采用非均匀网格二阶有限差分计算电子与空穴有效质量（$m^*/m_0$）。
- **标准化工作流目录派生器（`workflow.py`）**：自动继承优化收敛后的 `CONTCAR` 结构并派生规范化的 `02_scf` 与 `03_band` 计算目录。

### 快速上手

bash
# 1. 运行标准库单元测试套件
python3 -m unittest discover -s tests -v

# 2. 提取带隙类型、VBM/CBM 位置及载流子有效质量 (输出 JSON/CSV)
python3 band_engine.py extract -p examples/MoS2_2D/POSCAR -e examples/MoS2_2D/EIGENVAL

# 3. 根据 POSCAR 晶格对称性自动生成高对称路径 KPOINTS
python3 band_engine.py kpath -p examples/MoS2_2D/POSCAR -o KPOINTS_band

```
