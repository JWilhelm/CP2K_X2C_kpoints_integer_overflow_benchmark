#!/usr/bin/env python3
"""table.py <results.csv> <README.md>: replaces @TABLE@ by the table of the crystals."""
import csv, sys
lines = ["| Crystal and basis functions | Nodes, ranks, threads | Version | Result | SCF steps | Energy (eV) | Routine (s) | X2C correction (s) | Run time (s) | Largest memory of one rank (GiB) |", "|" + "---|"*10]
number = lambda text, digits: f"{float(text):.{digits}f}" if text else ""
for r in csv.DictReader(open(sys.argv[1])):
    kind, system, version = r["run"].split("/")
    if kind != "crystals":
        continue
    name = system.replace("_3steps", "").replace("_", ", "); layout = version.split("_n")[1].replace("_r", ", ").replace("_t", ", ")
    energy = f"{float(r['energy [hartree]'])*27.211386245988:.4f}" if r["energy [hartree]"] else ""
    lines.append(f"| {name} | {layout} | {'Current CP2K master' if version.startswith('current') else 'Pull request'} | {r['result']} | {r['SCF steps'] if r['result'] == 'finished' else ''} | {energy} | {number(r['add_x2c_matrix_to_scf_cells [s]'], 2)} | {number(r['X2C [s]'], 1)} | {number(r['run time [s]'], 0)} | {number(r['memory of the largest rank [GiB]'], 1) if r['result'] == 'finished' else ''} |")
text = open(sys.argv[2]).read(); assert text.count("@TABLE@") == 1
open(sys.argv[2], "w").write(text.replace("@TABLE@", "\n".join(lines).replace("-", "−").replace("−−−", "---")))
