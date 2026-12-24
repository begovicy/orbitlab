# ORBITLAB

A dependency-free Python research prototype comparing fourth-order Runge–Kutta and velocity Verlet on the normalized planar two-body problem. Track conservation of energy and angular momentum, compare against a Kepler-equation reference along the entire trajectory, measure observed convergence order and export data for independent analysis.

## Spatial three-body dynamics (0.4)

Propagate catalog periodic orbits in the circular restricted three-body problem. The new spatial solver integrates the six-dimensional state and the 36-component state transition matrix using adaptive Dormand-Prince 5(4), with analytical derivatives, conservation and symplectic diagnostics.

![Computed spatial periodic orbit projections](docs/cr3bp-catalog.svg)

The included cases use initial conditions and periods from the published examples in [NASA/JPL's Three-Body Periodic Orbits API documentation](https://ssd-api.jpl.nasa.gov/doc/periodic_orbits.html). They are computed catalog records, not measured spacecraft trajectories.

| Catalog case | Position closure (normalized) | Max Jacobi drift |
| --- | ---: | ---: |
| Earth?Moon halo | 4.26e-10 | 3.66e-11 |
| Saturn?Titan butterfly | 2.39e-12 | 1.62e-13 |

These are local results at rtol=1e-10, atol=1e-12, over one supplied period. See [method, reproduction and limitations](docs/cr3bp.md) and the raw [benchmark reports](benchmarks/).

```sh
python cr3bp.py examples/jpl-earth-moon.json --output orbit.json
python cr3bp.py examples/jpl-saturn-titan.json --output butterfly.json
python -m unittest -v
```

### Spatial orbit explorer

![Running Earth?Moon catalog viewer](assets/spatial-earth-moon.png)

Start `python webapp.py` and open http://127.0.0.1:8765/spatial. Switch between the Earth?Moon halo and Saturn?Titan butterfly catalog reports. Rotate the orthographic 3D projection by dragging, using arrow keys or camera sliders. Select XY, XZ or YZ views, adjust zoom, replay or scrub the 257 sampled states, inspect state components and Jacobi drift, and download the complete numerical report.

[Saturn?Titan screenshot](assets/spatial-saturn-titan.png). The catalog selection replays the checked-in solver outputs. Open **Run a custom trajectory experiment** to edit all six initial-state components, duration, numerical tolerance and sampling intervals, then compute a fresh trajectory and state transition matrix locally. Download the result with the exact normalized inputs, parameter digest and catalog-source digest. Changing the camera or playback position does not rerun the integrator. Custom trajectories are not assumed periodic. Primary markers are symbolic, not physical sizes. Neither module is certified for operational flight.

Custom runs are bounded to 10 normalized time units, 1,024 sample intervals, 12,000 integration attempts and a cooperative 12-second solver budget. One custom computation is admitted at a time. The local JSON endpoint validates request origin and inputs; it is not a production server.

![Custom trajectory calculation](assets/spatial-experiment.png)

The optional browser test `python tools/test_spatial_browser.py` requires Playwright and Chromium and captures both running views.

## Interactive browser workbench

![Actual ORBITLAB workbench after a completed RK4 run](assets/workbench.png)

Start the local workbench:

```sh
python webapp.py
```

Open http://127.0.0.1:8765 in your browser. Select an integrator, eccentricity, step count and number of periods; run the simulation and inspect the numerical trajectory, analytical reference, position error, energy and angular momentum drift. Scrub or play the sampled trajectory to inspect the numerical state and position error at the same time. Export the sampled trajectory and full-run summary as JSON. [Velocity Verlet screenshot](assets/workbench-verlet.png).

The application binds only to loopback and uses Python's standard library; no external web service, runtime package or account is required. Stop with Ctrl+C. It is not a production web server. Screenshots were captured from the real application with the optional Playwright script in tools/capture_workbench.py; Python and Playwright plus Chromium are required only to reproduce the screenshots.

## Run

Python 3.10+.

```sh
python -m unittest -v
python orbitlab.py benchmark --eccentricity 0.3
python orbitlab.py simulate --method verlet --eccentricity 0.3 --steps 2048 --csv trajectory.csv
```

## Mathematical model

The relative position satisfies r'' = -r / |r|^3, with gravitational parameter and semimajor axis normalized to 1. The initial state is at periapsis and the analytical period is 2π. Both algorithms use fixed steps; the benchmark compares return-to-start position error for integer periods and maximum relative invariant drift.

The benchmark is deterministic and produces JSON. The CSV output contains normalized time, position, velocity and diagnostics. The included benchmark results are numerical experiments, not real satellite observations.

## Validation results

For eccentricity 0.3 over one normalized period, the maximum position errors measured against the analytical reference were:

| Steps | Velocity Verlet | RK4 |
| ---: | ---: | ---: |
| 128 | 1.99949e-2 | 8.95916e-6 |
| 256 | 4.98723e-3 | 4.71483e-7 |
| 512 | 1.24606e-3 | 2.68678e-8 |
| 1024 | 3.11467e-4 | 1.60159e-9 |

The last refinement gives observed orders 2.0002 and 4.0683, respectively. These are measured local numerical results, not external verification. See [validation methodology](docs/validation.md) and the [benchmark data](benchmarks/).

## Limitations

The original browser and two-body module use idealized 2D point-mass dynamics; the spatial CR3BP module adds two circularly orbiting point-mass primaries. No real spacecraft, atmosphere, perturbations, maneuver planning, collision prediction or operational guidance. High eccentricity requires finer step sizes; conservation diagnostics alone do not establish trajectory accuracy. No safety-critical certification. Not affiliated with any space agency.

## Reproduce the results

```sh
python orbitlab.py benchmark --eccentricity 0.3 > results.json
```

Compare values within numerical tolerances across Python and hardware platforms. See the tests for the exact assertions. MIT licensed.

## Source and security

The source code, tests and MIT license are publicly available in this repository. No separate executable installer is required for the documented source-based workflow. Review [SECURITY.md](SECURITY.md) for the program's access and security limitations. Run the test suite locally before use; independent security review has not been established.

## Computational demonstration

[Watch the simulation GIF](assets/demo.gif)

Normalized orbital trajectory, RK4, eccentricity 0.3. This animation is generated from the implementation and its documented example, not a measured physical or clinical experiment. [MP4 video](assets/demo.mp4) | [Result still](assets/result.png) | [Open media generation source](https://github.com/begovicy/begovicy/blob/main/tools/render_media.py).

## Example output

[Captured CLI output](assets/cli-output.txt) from the documented example. [Reproduction script](https://github.com/begovicy/begovicy/blob/main/tools/capture_cli.py).

### Additional diagnostics

The compare_tolerances API compares independent CR3BP propagations at rtol and rtol/10 on identical sample times. Position and velocity differences quantify numerical self-agreement, not absolute accuracy or flight validation.

![Computed diagnostic walkthrough](docs/diagnostics.gif)

[MP4](docs/diagnostics.mp4) | [Result still](docs/diagnostics.png)

Reproduce with Python, Pillow and FFmpeg and the project runtime: python tools/render_diagnostics.py. All numbers are generated from the implementation and bundled or temporary synthetic example data.

## Periodic-orbit differential correction

A new symmetric shooting solver uses the analytic STM to correct a perturbed Earth-Moon halo seed. A separate SciPy DOP853/HYBR implementation verifies full-period closure and the corrected variables. The example improves independent position closure from 3.36e-2 to 8.51e-11 normalized length units in three accepted Newton updates. These are numerical results, not measured flight accuracy.

![Computed shooting experiment](docs/shooting.png)

[Method, exact reproduction, limitations and raw data](docs/shooting.md) | [GIF](docs/shooting.gif) | [MP4](docs/shooting.mp4)
