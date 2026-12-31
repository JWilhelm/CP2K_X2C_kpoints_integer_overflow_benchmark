#!/usr/bin/env python3
"""assemble.py <runs folder> <repository> <words that must not occur in the files>: copies inputs, outputs and error messages without cluster paths, user and node names and without the exponents and
coefficients of the basis sets that are not published, and writes results.csv."""
import csv, glob, os, re, sys
RUNS, REPO = sys.argv[1], sys.argv[2]
VERSION = {"master": "current_master", "master_fix2": "pull_request", "master_fix3": "pull_request"}
PUBLIC = ("LiCl", "HBr", "Ar")
HEADER = re.compile(r"PROGRAM (STARTED|RAN|STOPPED) (ON|BY|IN) |PROGRAM PROCESS ID|CP2K\| +(Program compiled in|Program executable|Data directory path)|GLOBAL\| (Basis set|Potential) file name")

def clean_output(text, public):
    out, continuation, orbitals = [], False, False
    for line in text.split("\n"):
        if HEADER.search(line):
            continuation = True
            continue
        if continuation and re.match(r"^( {30,}| CP2K\| {15,})\S", line):
            continue
        continuation = False
        if orbitals and (not line.strip() or re.match(r"^ {20,}\S", line)):
            continue
        orbitals = False
        out.append(line)
        if "Normalised Cartesian orbitals" in line and not public:
            out.append("         (exponents and coefficients taken out: basis set not yet published)")
            orbitals = True
    return "\n".join(out)

def clean_text(text):
    text = re.sub(r"/scratch/\S*/source_\w+/", "<cp2k>/", text)
    text = re.sub(r"BASIS_SET_FILE_NAME +/\S+", "BASIS_SET_FILE_NAME BASIS_SET_NOT_CONTAINED", text)
    text = re.sub(r"POTENTIAL_FILE_NAME +/\S+/", "POTENTIAL_FILE_NAME ", text)
    text = re.sub(r"\b(n2|l)?cn\d+\b", "<node>", text)
    return re.sub(r"StepId=[\d.]+|STEP [\d.]+", "STEP", text)

def last(pattern, text, group=1):
    found = re.findall(pattern, text, re.M)
    return found[-1] if found else ""

def total_time(routine, text):
    m = re.findall(rf"^ {re.escape(routine)}\S* +\d+ +[\d.]+ +[\d.]+ +([\d.]+) +[\d.]+ +([\d.]+)$", text, re.M)
    return m[-1] if m else ("", "")

rows = []
folders = sorted(f for v in VERSION for f in glob.glob(f"{RUNS}/*__{v}__*") + glob.glob(f"{RUNS}/ranks/*__{v}__*"))
# master_fix3 passes the arrays to dgemm as sections, otherwise it is master_fix2: where a run with master_fix3 exists, it is the one of the repository
folders = [f for f in folders if not ("__master_fix2__" in f and os.path.exists(f.replace("master_fix2", "master_fix3") + "/end"))]
for folder in folders:
    parts = os.path.basename(folder).split("__")
    system, version, layout = parts[0], VERSION[parts[1]], parts[2]
    if system.startswith("LiCl_2x2x2") or not system or not os.path.exists(f"{folder}/end"):
        continue
    kind = "number_of_ranks" if "/ranks/" in folder else "crystals"
    public = system.startswith(PUBLIC)
    target = f"{REPO}/runs/{kind}/{system}/{version}_{layout}"
    os.makedirs(target, exist_ok=True)
    output = open(f"{folder}/run.out", errors="replace").read()
    cleaned = clean_output(output, public)
    if not public:  # no table of exponents and coefficients is left
        assert not re.search(r"Exponent +Coefficient|^ {40,}\d+\.\d{6} +-?\d+\.\d{6}$", cleaned, re.M), folder
    files = {"run.inp": open(f"{folder}/run.inp").read(), "run.out": cleaned, "run.log": open(f"{folder}/run.log", errors="replace").read()}
    for name, text in files.items():
        text = clean_text(text)
        for word in sys.argv[3:]:
            assert word not in text, (folder, name, word)
        if text.strip():
            open(f"{target}/{name}", "w").write(text)
    memory = [int(line.split()[0]) for f in glob.glob(f"{folder}/mem.*") for line in open(f) if re.match(r"^\d+ [\d.]+$", line)]
    crashed = "SIGSEGV" in files["run.log"]
    shared = kind == "number_of_ranks"  # these runs were on login nodes used by others: their times say nothing
    out_of_memory = "oom_kill" in files["run.log"] or "Out Of Memory" in files["run.log"]
    routine = total_time("add_x2c_matrix_to_scf_cells", output)[1] if version == "pull_request" else total_time("add_x2c_correction_to_kinetic_", output)[0]
    rows.append({"run": f"{kind}/{system}/{version}_{layout}", "result": "segmentation fault" if crashed else ("finished" if "PROGRAM ENDED" in output else "out of memory" if out_of_memory else "not finished"),
                 "energy [hartree]": last(r"Total FORCE_EVAL.*?(-\d+\.\d+)$", output), "1/3 trace of the stress": last(r"STRESS\| 1/3 Trace +(\S+)$", output),
                 "SCF steps": len(re.findall(r"^ +\d+ .*(?:/Diag\.)", output, re.M)), "run time [s]": "" if shared else last(r"^ CP2K +1 .* ([\d.]+)$", output),
                 "add_x2c_matrix_to_scf_cells [s]": "" if shared else routine, "X2C [s]": "" if shared else total_time("add_x2c_correction_to_kinetic_", output)[1],
                 "memory of the largest rank [GiB]": f"{max(memory)/1048576:.2f}" if memory and not crashed else "",
                 "sum over the ranks [GiB]": f"{sum(memory)/1048576:.1f}" if memory and not crashed and not out_of_memory else ""})
with open(f"{REPO}/results.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, rows[0].keys()); writer.writeheader(); writer.writerows(rows)
print(len(rows), "runs")
