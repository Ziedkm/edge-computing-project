<!-- Purpose: complete beginner-friendly guide to download, install, test, simulate, validate, and regenerate all project results on Windows. -->
# How to Download, Test, Simulate, and Get Results

This guide is for anyone who receives this project and wants to reproduce it from
scratch on a Windows computer.

You do **not** need to activate the virtual environment. Use the full path to the
project's Python executable:

```text
.\.venv\Scripts\python.exe
```

---

## 1. What you need

Install:

1. **Python 3.12 or newer**
2. **Git**
3. A code editor such as **Zed** or VS Code

Check them in PowerShell:

```powershell
python --version
git --version
```

If `python` does not work but `py` does, use `py` for creating the environment.

---

## 2. Download the project

### Option A: Git clone

```powershell
git clone https://github.com/Ziedkm/edge-computing-project.git
```

Then go into the folder:

```powershell
cd "edge-computing-project"
```

### Option B: GitHub ZIP

On the GitHub page:

```text
Code → Download ZIP
```

Extract the ZIP, then open PowerShell in the extracted folder.

### If the folder path contains spaces or accented characters

The project folder may be something like:

```text
D:\dossier zied\master 1\OPTIMISATION POUR LES SYSTÈMES CONNECTÉS\project edge computing\edge-computing-project
```

Do **not** type that accented path manually. Let PowerShell find it:

```powershell
$project = Get-ChildItem "D:\dossier zied" -Directory -Recurse -Filter "edge-computing-project" -ErrorAction Stop | Select-Object -First 1
Set-Location $project.FullName
```

After this, use relative commands such as:

```powershell
.\run-tests.cmd
```

---

## 3. Install the Python environment

Run these commands from the project folder:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install -e ".[dev]" --no-deps
```

If `py` is unavailable:

```powershell
python -m venv .venv
```

The lock file installs the exact tested dependency versions. The editable
install makes the `edge_sim` package importable.

---

## 4. Run the tests first

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Expected result:

```text
333 passed
```

Shortcut:

```powershell
.\run-tests.cmd
```

Run one test file:

```powershell
.\run-tests.cmd tests\test_workload.py -q
```

If PowerShell blocks `.ps1` files, use `run-tests.cmd`. You can also create a
desktop shortcut to `run-tests.cmd`.

---

## 5. Check the configurations

```powershell
.\.venv\Scripts\python.exe -m edge_sim check-config --config configs\experiment.yaml
.\.venv\Scripts\python.exe -m edge_sim check-config --config configs\validation.yaml
```

The experiment configuration defines:

- Arrival rates: 1, 2, 3, 4, 5 tasks/s
- Policies: RR, JSQ, P2C
- Replications: 5
- Warm-up: 10,000 arrivals
- Measured cohort: 50,000 arrivals
- Deadline: 1 second
- Percentile: 95

Change these values in `configs/experiment.yaml` only if the team agrees.

---

## 6. Show the single-cloudlet event demo

This is the classroom demo of arrival, queue, start, and completion events:

```powershell
.\.venv\Scripts\python.exe scripts\single_cloudlet_event_demo.py
```

It prints an event trace, a task table, and checks the finish times by hand.

---

## 7. Validate against M/M/1 theory

```powershell
.\.venv\Scripts\python.exe -m edge_sim validate --config configs\validation.yaml --output results\validation
```

This writes:

```text
results/validation/mm1_summary.csv
```

The validation uses one cloudlet, no transfers, FIFO ordering, and M/M/1
theoretical waiting/response times.

For a fast smoke validation:

```powershell
.\.venv\Scripts\python.exe -m edge_sim validate --config configs\validation.yaml --output results\validation-smoke --warmup-arrivals 100 --measured-arrivals 1000 --replications 1
```

Do not use smoke validation numbers in the final report.

---

## 8. Run a small simulation smoke test

This is not the final study. It is only a quick integration check:

```powershell
.\.venv\Scripts\python.exe -m edge_sim run --config configs\experiment.yaml --warmup-arrivals 100 --measured-arrivals 1000 --replications 1 --output results\smoke
```

Never report smoke results as final results.

---

## 9. Run the full required experiment

This runs:

```text
5 arrival rates × 3 policies × 5 replications = 75 runs
```

Command:

```powershell
.\.venv\Scripts\python.exe -m edge_sim run --config configs\experiment.yaml --output results\final
```

If `results\final` already exists, add:

```powershell
--overwrite
```

only when you intentionally want to replace it.

This may take several minutes.

---

## 10. Generate the figures and tables

```powershell
.\.venv\Scripts\python.exe -m edge_sim summarize --input results\final --output report
```

This regenerates:

```text
report/figures/mean_response_vs_arrival_rate.png
report/figures/mean_p95_response_vs_arrival_rate.png
report/figures/deadline_violations_vs_arrival_rate.png
report/tables/summary_metrics.csv
```

PDF versions of the figures are generated too.

---

## 11. Where to find the results

### Raw experiment outputs

```text
results/final/runs.csv        One row per rate, policy, replication
results/final/summary.csv     One row per rate and policy, with mean and sample SD
results/final/metadata.json   Configuration and task/routing seeds
```

### Validation output

```text
results/validation/mm1_summary.csv
```

### Report outputs

```text
report/report.md
report/figures/*.png
report/figures/*.pdf
report/tables/summary_metrics.csv
```

### What `is_measured` means

Each `TaskResult` has:

```python
result.is_measured
```

- Warm-up tasks: `False`
- Measured tasks: `True`
- Background tasks after the measured cohort: `False`

Only measured tasks enter the reported statistics. The statistics functions
filter on this flag automatically.

---

## 12. Reproduce on another computer

A clone does **not** include `results/final`, because generated results are
ignored by Git. To create your own results:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install -e ".[dev]" --no-deps
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m edge_sim run --config configs\experiment.yaml --output results\final
.\.venv\Scripts\python.exe -m edge_sim summarize --input results\final --output report
```

Expected tests:

```text
333 passed
```

---

## 13. Common errors

### `.\\.venv\\Scripts\\python.exe` is not recognized

You are not inside the project folder. Run:

```powershell
$project = Get-ChildItem "D:\dossier zied" -Directory -Recurse -Filter "edge-computing-project" -ErrorAction Stop | Select-Object -First 1
Set-Location $project.FullName
```

Then retry the command.

### `cd` says the path does not exist

The path contains accented characters and was copied in a different Unicode
form. Use the `$project` discovery command above instead of typing the path.

### PowerShell says running scripts is disabled

Use:

```powershell
.\run-tests.cmd
```

or:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ".\run-tests.ps1"
```

### `FileExistsError` when running the experiment

The output folder already has files. Use a new folder or add `--overwrite`:

```powershell
.\.venv\Scripts\python.exe -m edge_sim run --config configs\experiment.yaml --output results\final --overwrite
```

### `ModuleNotFoundError: edge_sim`

Install the local package:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]" --no-deps
```

### Tests fail after pulling

Run:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Do not edit generated result files to hide a failure. Fix the code or report the
failure with the exact command and error.

---

## 14. What not to do

- Do not commit `.venv/`.
- Do not commit `results/`.
- Do not mix smoke, pilot, and final outputs.
- Do not manually type table numbers into the report; regenerate from CSV.
- Do not claim a policy is better before looking at the measured results.
- Do not change the model, seeds, or warm-up sizes after seeing the results
  without rerunning the affected study.

---

## 15. Final check

```powershell
.\run-tests.cmd
.\.venv\Scripts\python.exe -m edge_sim check-config --config configs\experiment.yaml
.\.venv\Scripts\python.exe -m edge_sim check-config --config configs\validation.yaml
```

Then open:

```text
report/report.md
report/figures/
report/tables/summary_metrics.csv
```

The project is complete when the tests pass, the final run exists, the figures
and table are regenerated, and each contributor can repeat the workflow.
