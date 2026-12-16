import os
import re

class IncarValidator:
    """解析 VASP INCAR 并执行 RELAX -> SCF -> BAND 跨步物理一致性防呆校验"""

    CRITICAL_CONSISTENCY_TAGS = ["ENCUT", "ISPIN", "IVDW", "GGA", "LDAU", "LDIPOL", "IDIPOL"]

    @staticmethod
    def parse_incar(filepath):
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"未找到 INCAR 文件: {filepath}")
        params = {}
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.split("#")[0].split("!")[0].strip()
                if not line or "=" not in line:
                    continue
                for item in line.split(";"):
                    if "=" in item:
                        k, v = item.split("=", 1)
                        params[k.strip().upper()] = v.strip().upper()
        return params

    @classmethod
    def check_stage_rules(cls, params, stage):
        """检查单步计算的必要参数规范"""
        errors = []
        stage = stage.upper()
        if stage == "SCF":
            if params.get("NSW", "0") != "0":
                errors.append("SCF 阶段必须设置 NSW = 0，避免发生离子步移动")
            if params.get("LCHARG", ".TRUE.") not in (".TRUE.", "T"):
                errors.append("SCF 阶段必须设置 LCHARG = .TRUE. 以输出 CHGCAR 供能带步读取")
        elif stage == "BAND":
            if params.get("ICHARG") != "11":
                errors.append("BAND 阶段必须设置 ICHARG = 11 以固定自洽电荷密度进行非自洽计算")
            if params.get("NSW", "0") != "0":
                errors.append("BAND 阶段必须设置 NSW = 0")
            if params.get("ISMEAR") == "-5":
                errors.append("BAND 线模式 K 点下严禁使用 ISMEAR = -5（四面体法会报错），建议改为 ISMEAR = 0")
        return errors

    @classmethod
    def validate_pipeline_consistency(cls, relax_incar, scf_incar, band_incar):
        """对比三步 INCAR 的核心物理参数是否严格对齐"""
        p_relax = cls.parse_incar(relax_incar)
        p_scf = cls.parse_incar(scf_incar)
        p_band = cls.parse_incar(band_incar)

        report = {"passed": True, "errors": [], "warnings": []}

        for stage_name, p in [("SCF", p_scf), ("BAND", p_band)]:
            errs = cls.check_stage_rules(p, stage_name)
            for e in errs:
                report["errors"].append(f"[{stage_name}] {e}")

        for tag in cls.CRITICAL_CONSISTENCY_TAGS:
            v_r, v_s, v_b = p_relax.get(tag), p_scf.get(tag), p_band.get(tag)
            if len({v_r, v_s, v_b}) > 1:
                report["errors"].append(
                    f"跨步参数不一致 [{tag}]: RELAX={v_r}, SCF={v_s}, BAND={v_b}"
                )

        if report["errors"]:
            report["passed"] = False
        return report
