# X2C with k-points: integer overflow for large basis sets

Inputs, outputs and scripts for the pull request to CP2K that repairs `add_x2c_matrix_to_scf_cells` (`src/x2c_relativistic_hamiltonian.F`).

In the CP2K master of 30 December 2026 the routine wrote a full block of the atomic orbitals of both atoms into an MPI send buffer for every pair of exponent ranges and every lattice cell. The positions in the buffer are default integers. When the buffer reaches 2³¹ numbers, they overflow and the calculation stops with a segmentation fault. The pull request adds blocks of the same MPI rank directly and sends the others through a DBCSR matrix, one lattice cell at a time.

![Time of the routine, largest memory of one MPI rank, run time on 1, 4 and 16 cores](figure.png)

(a) Time of the routine and (b) largest memory of one MPI rank for three SCF steps on one node with 16 MPI ranks and 8 threads. (c) Run time of LiCl with 3×3×3 k-points, one thread per MPI rank. The current CP2K master has no timer for this routine: its time is estimated by the time that the calling routine spends outside of all routines with a timer, which also contains other small steps.

| Crystal and basis functions | Nodes, ranks, threads | Version | Result | SCF steps | Energy (eV) | Routine (s) | X2C correction (s) | Run time (s) | Largest memory of one rank (GiB) |
|---|---|---|---|---|---|---|---|---|---|
| Cu, 270 | 1, 16, 8 | Current CP2K master | finished | 3 | −45021.0302 | 16.58 | 94.0 | 180 | 18.7 |
| Cu, 270 | 1, 16, 8 | Pull request | finished | 3 | −45021.0302 | 1.43 | 78.8 | 163 | 12.3 |
| Cu, 471 | 1, 16, 8 | Current CP2K master | segmentation fault |  |  |  |  |  |  |
| Cu, 471 | 1, 16, 8 | Pull request | finished | 59 | −45027.6872 | 3.50 | 165.9 | 7716 | 37.7 |
| FeNbSb, 707 | 1, 16, 8 | Current CP2K master | finished | 3 | −315317.7060 | 19.30 | 880.0 | 1085 | 21.0 |
| FeNbSb, 707 | 4, 64, 8 | Current CP2K master | finished | 3 | −315317.7059 | 19.19 | 252.4 | 480 | 18.8 |
| FeNbSb, 707 | 1, 16, 8 | Pull request | finished | 3 | −315317.7060 | 1.28 | 856.9 | 1060 | 21.0 |
| FeNbSb, 707 | 4, 64, 8 | Pull request | finished | 3 | −315317.7059 | 1.30 | 234.5 | 444 | 18.7 |
| Fe, 309 | 1, 16, 8 | Current CP2K master | finished | 3 | −34614.9127 | 13.06 | 95.1 | 292 | 24.2 |
| Fe, 309 | 1, 16, 8 | Pull request | finished | 3 | −34614.9127 | 1.47 | 83.8 | 279 | 24.2 |
| Fe, 468 | 1, 8, 16 | Current CP2K master | segmentation fault |  |  |  |  |  |  |
| Fe, 468 | 2, 8, 32 | Pull request | out of memory |  |  |  |  |  |  |
| Fe, 468 | 1, 8, 24 | Pull request | finished | 47 | −34629.3853 | 7.05 | 410.4 | 8036 | 183.8 |
| LiCl | 1, 16, 1 | Current CP2K master | finished | 12 | −12755.4060 | 0.04 | 6.6 | 18 | 0.3 |
| LiCl | 1, 1, 1 | Current CP2K master | finished | 12 | −12755.4060 | 0.04 | 90.4 | 155 | 0.5 |
| LiCl | 1, 4, 1 | Current CP2K master | finished | 12 | −12755.4060 | 0.04 | 24.0 | 45 | 0.4 |
| LiCl | 1, 16, 1 | Pull request | finished | 12 | −12755.4060 | 0.10 | 6.7 | 19 | 0.3 |
| LiCl | 1, 1, 1 | Pull request | finished | 12 | −12755.4060 | 0.08 | 89.8 | 155 | 0.5 |
| LiCl | 1, 4, 1 | Pull request | finished | 12 | −12755.4060 | 0.08 | 24.5 | 46 | 0.4 |

The X2C correction is the timer `add_x2c_correction_to_kinetic_matrix`. Fe with 468 functions: with the pull request the X2C correction finished on two nodes with 240 GB each, but the first SCF step ran out of memory. On one node with 1.5 TB (192 cores) the calculation converged; the largest memory of the node was 540 GiB. Cu with 471 functions and FeNbSb ran with a version of the pull request that differs only in how the arrays are passed to `dgemm`.

The memory only falls if this routine caused the largest memory (Cu with 270 functions). In Fe and FeNbSb another step needs more. For small basis sets the routine takes a little longer than before (LiCl: about 0.1 s instead of 0.04 s of 18 to 155 s run time), because it now does one exchange per lattice cell. On four nodes instead of one it does not become faster (FeNbSb: 1.3 s on both).

## Folders

- `runs/crystals/`: Cu (fcc) and Fe (bcc) with one atom per cell, FeNbSb with three atoms, LiCl with two atoms. The names of the folders give the number of nodes (n), MPI ranks (r) and threads per rank (t).
- `runs/number_of_ranks/`: small test inputs of CP2K and forces and stress of LiCl on 1, 2, 4 and 8 MPI ranks. The energy and the trace of the stress tensor agree between both versions and all numbers of ranks (energy within 2·10⁻¹⁰ hartree). They ran on computers used by others at the same time, so `results.csv` does not contain their run times.
- `results.csv`: all runs. `scripts/assemble.py` copies the outputs and writes this table, `scripts/figure.py` draws the figure.

## What is not contained

The basis sets of Cu, Fe and FeNbSb are not published yet. Their exponents and coefficients are taken out of the outputs, and the inputs name `BASIS_SET_NOT_CONTAINED` as the file. These runs cannot be repeated without them.

Forces and stress (`x2c_forces_and_virial`) have a similar limit of 2³¹ numbers, which the pull request does not change.
