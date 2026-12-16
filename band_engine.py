#!/usr/bin/env python3
import argparse
import csv
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
from band_engine.validator import IncarValidator
from band_engine.kpath import KPathGenerator
from band_engine.extractor import BandFeatureExtractor
from band_engine.workflow import BandWorkflowBuilder

def main():
    parser = argparse.ArgumentParser(description="VASP High-Throughput Electronic Structure & Band Feature Engine")
    sub = parser.add_subparsers(dest="cmd")
    sub.required = True

    p_chk = sub.add_parser("check", help="校验 RELAX/SCF/BAND 三步 INCAR 物理参数一致性")
    p_chk.add_argument("--relax", required=True)
    p_chk.add_argument("--scf", required=True)
    p_chk.add_argument("--band", required=True)

    p_kp = sub.add_parser("kpath", help="解析 POSCAR 晶格对称性并生成高对称路径 KPOINTS")
    p_kp.add_argument("-p", "--poscar", required=True)
    p_kp.add_argument("-o", "--output", default="KPOINTS")
    p_kp.add_argument("-n", "--npoints", type=int, default=40)

    p_bld = sub.add_parser("build", help="由 RELAX 目录自动派生 02_scf 与 03_band 标准计算目录")
    p_bld.add_argument("-r", "--relax-dir", required=True)
    p_bld.add_argument("-w", "--work-root", default=".")
    p_bld.add_argument("-n", "--npoints", type=int, default=40)

    p_ext = sub.add_parser("extract", help="提取 EIGENVAL 带隙类型、VBM/CBM 及载流子有效质量")
    p_ext.add_argument("-p", "--poscar", required=True)
    p_ext.add_argument("-e", "--eigenval", required=True)
    p_ext.add_argument("-o", "--out-prefix", default="band_features")

    args = parser.parse_args()
    if args.cmd == "check":
        res = IncarValidator.validate_pipeline_consistency(args.relax, args.scf, args.band)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        sys.exit(0 if res["passed"] else 1)
    elif args.cmd == "kpath":
        res = KPathGenerator.generate_kpoints(args.poscar, args.output, args.npoints)
        print(json.dumps(res, indent=2, ensure_ascii=False))
    elif args.cmd == "build":
        res = BandWorkflowBuilder.prepare_scf_and_band(args.relax_dir, args.work_root, args.npoints)
        print(json.dumps(res, indent=2, ensure_ascii=False))
    elif args.cmd == "extract":
        lat = KPathGenerator.parse_lattice(args.poscar)
        feats = BandFeatureExtractor.extract_features(args.eigenval, lat["vecs"])
        print(json.dumps(feats, indent=2, ensure_ascii=False))
        with open(f"{args.out_prefix}.json", "w", encoding="utf-8") as jf:
            json.dump(feats, jf, indent=2, ensure_ascii=False)
        with open(f"{args.out_prefix}.csv", "w", newline="", encoding="utf-8") as cf:
            w = csv.DictWriter(cf, fieldnames=list(feats.keys()))
            w.writeheader()
            w.writerow(feats)

if __name__ == "__main__":
    main()
