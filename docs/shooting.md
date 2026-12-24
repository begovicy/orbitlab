# Symmetry-constrained periodic-orbit correction

The new solver fixes the initial z coordinate and corrects initial x, initial vy, and half-period using the analytic state transition matrix. The half-period residual is (y, vx, vz). A scaled partial-pivot linear solve and backtracking require residual reduction. Symmetry yields a candidate periodic orbit; full-period closure is independently checked.

## Reproduce

```sh
python -m unittest test_shooting -v
python shooting.py examples/jpl-earth-moon.json --output benchmarks/shooting-earth-moon.json
python -m venv .research-venv
# Activate the environment, then:
python -m pip install -r requirements-research.txt
python tools/verify_shooting.py
```

FFmpeg on PATH is required for media generation. The core solver remains dependency-free.

The Earth-Moon seed comes from the published NASA/JPL periodic-orbit API documentation, with deliberate perturbations of +1e-4 LU in x, -1e-4 LU/TU in vy and +1e-4 TU in period. This is a synthetic perturbation experiment, not observed spacecraft data.

## Local measured results

| Metric | Value |
| --- | ---: |
| Accepted Newton updates | 3 |
| Half-period residual before | 6.8434038e-2 |
| Half-period residual after | 2.1807920e-11 |
| Full-period position closure before (independent DOP853, LU) | 3.3627987e-2 |
| Full-period position closure after (independent DOP853, LU) | 8.5149282e-11 |
| Difference between corrected variables and independent HYBR solution (mixed normalized coordinates) | 2.4670417e-13 |

Independent verification uses separately implemented equations of motion, SciPy DOP853 and finite-difference HYBR. It verifies this numerical case, not all initial guesses or physical flight accuracy. No wall-clock performance superiority is asserted. The plotted orbit is an XY projection; orange is the perturbed seed trajectory, teal is the corrected trajectory.

![Computed correction and convergence](shooting.png)

[Animated convergence](shooting.gif) | [MP4](shooting.mp4) | [Raw correction report](../benchmarks/shooting-earth-moon.json) | [Independent numerical check](../benchmarks/shooting-verification.json)

## Limits

Local shooting method for nondegenerate spatial symmetry seeds, not a general periodic-orbit finder. No proof of first symmetry crossing, global convergence, family continuation, stability or collision avoidance. Idealized CR3BP only; normalized model, not mission planning or safety-critical software.

Sources: [NASA/JPL catalog format and published example](https://ssd-api.jpl.nasa.gov/doc/periodic_orbits.html); [Koon, Lo, Marsden & Ross, Dynamical Systems, the Three-Body Problem and Space Mission Design, section 6.7](https://www.cds.caltech.edu/~koon/book/KoLoMaRo_DMissionBook_2011-04-25.pdf).
