import math
import os

class BandFeatureExtractor:
    """EIGENVAL 电子结构解析、VBM/CBM 精确定位与载流子有效质量计算引擎"""

    # 物理常数转换系数: hbar^2 / (m_0 * eV * Angstrom^2) = 7.619964
    HBAR2_OVER_M0 = 7.61996423

    @staticmethod
    def _cross(a, b):
        return [
            a[1]*b[2] - a[2]*b[1],
            a[2]*b[0] - a[0]*b[2],
            a[0]*b[1] - a[1]*b[0],
        ]

    @staticmethod
    def _dot(a, b):
        return sum(x * y for x, y in zip(a, b))

    @classmethod
    def get_reciprocal_lattice(cls, direct_vecs):
        """由正格子基矢 (Angstrom) 计算倒格子基矢 (Angstrom^-1, 含 2*pi 因子)"""
        a1, a2, a3 = direct_vecs
        vol = cls._dot(a1, cls._cross(a2, a3))
        factor = 2.0 * math.pi / vol
        b1 = [x * factor for x in cls._cross(a2, a3)]
        b2 = [x * factor for x in cls._cross(a3, a1)]
        b3 = [x * factor for x in cls._cross(a1, a2)]
        return [b1, b2, b3]

    @staticmethod
    def parse_eigenval(eigenval_path):
        if not os.path.exists(eigenval_path):
            raise FileNotFoundError(f"未找到 EIGENVAL 文件: {eigenval_path}")
        with open(eigenval_path, "r", encoding="utf-8", errors="ignore") as f:
            lines = [line.strip() for line in f if line.strip()]

        ispin = int(lines[0].split()[3])
        nelect, nkpts, nbands = map(int, lines[5].split()[:3])

        kpoints = []
        energies_up, occs_up = [], []
        idx = 6
        for _ in range(nkpts):
            k_parts = list(map(float, lines[idx].split()[:3]))
            kpoints.append(k_parts)
            idx += 1
            e_k, o_k = [], []
            for _ in range(nbands):
                parts = list(map(float, lines[idx].split()))
                e_k.append(parts[1])
                o_k.append(parts[2] if ispin == 1 else parts[3])
                idx += 1
            energies_up.append(e_k)
            occs_up.append(o_k)

        return {
            "ispin": ispin, "nelect": nelect, "nkpts": nkpts,
            "nbands": nbands, "kpoints": kpoints,
            "energies": energies_up, "occupations": occs_up
        }

    @classmethod
    def _calc_effective_mass(cls, kpoints, band_energies, ext_idx, b_vecs):
        """在极值点附近采用三点非均匀网格二阶有限差分计算有效质量 (m*/m0)"""
        nk = len(kpoints)
        if ext_idx <= 0 or ext_idx >= nk - 1:
            return None

        def k_dist(k1, k2):
            dk_frac = [k2[i] - k1[i] for i in range(3)]
            dk_cart = [sum(dk_frac[j] * b_vecs[j][i] for j in range(3)) for i in range(3)]
            return math.sqrt(sum(x * x for x in dk_cart))

        h1 = k_dist(kpoints[ext_idx - 1], kpoints[ext_idx])
        h2 = k_dist(kpoints[ext_idx], kpoints[ext_idx + 1])
        if h1 < 1e-6 or h2 < 1e-6:
            return None

        e_prev, e_0, e_next = band_energies[ext_idx - 1], band_energies[ext_idx], band_energies[ext_idx + 1]
        d2e_dk2 = 2.0 * (h2 * e_prev - (h1 + h2) * e_0 + h1 * e_next) / (h1 * h2 * (h1 + h2))
        if abs(d2e_dk2) < 1e-6:
            return None
        return round(abs(cls.HBAR2_OVER_M0 / d2e_dk2), 4)

    @classmethod
    def extract_features(cls, eigenval_path, direct_vecs):
        data = cls.parse_eigenval(eigenval_path)
        b_vecs = cls.get_reciprocal_lattice(direct_vecs)
        energies = data["energies"]
        occs = data["occupations"]
        nk, nb = data["nkpts"], data["nbands"]

        vbm_e, vbm_k, vbm_b = -1e9, -1, -1
        cbm_e, cbm_k, cbm_b = 1e9, -1, -1
        is_metal = False

        for k in range(nk):
            for b in range(nb):
                occ = occs[k][b]
                eng = energies[k][b]
                if 0.05 < occ < 0.95:
                    is_metal = True
                if occ >= 0.5 and eng > vbm_e:
                    vbm_e, vbm_k, vbm_b = eng, k, b
                if occ < 0.5 and eng < cbm_e:
                    cbm_e, cbm_k, cbm_b = eng, k, b

        band_gap = round(max(0.0, cbm_e - vbm_e), 4)
        if is_metal or band_gap < 1e-3:
            gap_type = "METAL"
            m_e, m_h = None, None
        else:
            gap_type = "DIRECT" if vbm_k == cbm_k else "INDIRECT"
            cb_curve = [energies[k][cbm_b] for k in range(nk)]
            vb_curve = [energies[k][vbm_b] for k in range(nk)]
            m_e = cls._calc_effective_mass(data["kpoints"], cb_curve, cbm_k, b_vecs)
            m_h = cls._calc_effective_mass(data["kpoints"], vb_curve, vbm_k, b_vecs)

        return {
            "gap_type": gap_type,
            "band_gap_ev": band_gap,
            "vbm_ev": round(vbm_e, 4),
            "cbm_ev": round(cbm_e, 4),
            "vbm_kcoord": [round(x, 4) for x in data["kpoints"][vbm_k]],
            "cbm_kcoord": [round(x, 4) for x in data["kpoints"][cbm_k]],
            "electron_eff_mass_m0": m_e,
            "hole_eff_mass_m0": m_h,
        }
