import math
import os

class KPathGenerator:
    """零依赖晶体结构解析与高对称 K 点路径（Line-mode KPOINTS）生成器"""

    KPATH_TEMPLATES = {
        "2D_HEX": [
            ("Gamma", (0.0, 0.0, 0.0)),
            ("M",     (0.5, 0.0, 0.0)),
            ("K",     (1.0/3.0, 1.0/3.0, 0.0)),
            ("Gamma", (0.0, 0.0, 0.0)),
        ],
        "2D_SQUARE": [
            ("Gamma", (0.0, 0.0, 0.0)),
            ("X",     (0.5, 0.0, 0.0)),
            ("M",     (0.5, 0.5, 0.0)),
            ("Gamma", (0.0, 0.0, 0.0)),
        ],
        "3D_CUBIC": [
            ("Gamma", (0.0, 0.0, 0.0)),
            ("X",     (0.5, 0.0, 0.0)),
            ("M",     (0.5, 0.5, 0.0)),
            ("Gamma", (0.0, 0.0, 0.0)),
            ("R",     (0.5, 0.5, 0.5)),
        ],
    }

    @staticmethod
    def _norm(v):
        return math.sqrt(sum(x * x for x in v))

    @staticmethod
    def _angle_deg(v1, v2):
        dot = sum(a * b for a, b in zip(v1, v2))
        cos_theta = max(-1.0, min(1.0, dot / (KPathGenerator._norm(v1) * KPathGenerator._norm(v2))))
        return math.degrees(math.acos(cos_theta))

    @classmethod
    def parse_lattice(cls, poscar_path):
        if not os.path.exists(poscar_path):
            raise FileNotFoundError(f"未找到结构文件: {poscar_path}")
        with open(poscar_path, "r", encoding="utf-8", errors="ignore") as f:
            lines = [line.strip() for line in f if line.strip()]
        scale = float(lines[1].split()[0])
        vecs = [[float(x) * scale for x in lines[i].split()[:3]] for i in (2, 3, 4)]
        a, b, c = cls._norm(vecs[0]), cls._norm(vecs[1]), cls._norm(vecs[2])
        alpha = cls._angle_deg(vecs[1], vecs[2])
        beta = cls._angle_deg(vecs[0], vecs[2])
        gamma = cls._angle_deg(vecs[0], vecs[1])
        return {"vecs": vecs, "lengths": (a, b, c), "angles": (alpha, beta, gamma)}

    @classmethod
    def detect_crystal_system(cls, lattice_info, vacuum_threshold=12.0):
        a, b, c = lattice_info["lengths"]
        alpha, beta, gamma = lattice_info["angles"]
        is_2d = (c >= vacuum_threshold) and (c > 1.8 * max(a, b))
        if is_2d:
            if abs(a - b) < 1e-2 and abs(gamma - 120.0) < 0.5:
                return "2D_HEX"
            if abs(a - b) < 1e-2 and abs(gamma - 90.0) < 0.5:
                return "2D_SQUARE"
        if abs(a - b) < 1e-2 and abs(b - c) < 1e-2 and all(abs(ang - 90.0) < 0.5 for ang in (alpha, beta, gamma)):
            return "3D_CUBIC"
        return "2D_HEX" if is_2d else "3D_CUBIC"

    @classmethod
    def generate_kpoints(cls, poscar_path, output_kpoints="KPOINTS", npoints=40, system_override=None):
        lat = cls.parse_lattice(poscar_path)
        sys_type = system_override or cls.detect_crystal_system(lat)
        path = cls.KPATH_TEMPLATES[sys_type]

        lines = [
            f"Auto-generated High-Symmetry K-Path ({sys_type}) by vasp-band-engine",
            f"  {npoints}",
            "Line-mode",
            "Reciprocal",
        ]
        for i in range(len(path) - 1):
            lbl1, k1 = path[i]
            lbl2, k2 = path[i + 1]
            lines.append(f"  {k1[0]:.6f}  {k1[1]:.6f}  {k1[2]:.6f}   ! {lbl1}")
            lines.append(f"  {k2[0]:.6f}  {k2[1]:.6f}  {k2[2]:.6f}   ! {lbl2}")
            lines.append("")

        with open(output_kpoints, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return {"system": sys_type, "kpath": [p[0] for p in path], "output": output_kpoints}
