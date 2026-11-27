<!-- Purpose: explain the shortest, path-safe ways to run tests and configuration checks from Windows. -->
# How to run the project

The Python environment is **inside this project folder**:

```text
edge-computing-project\
└── .venv\
    └── Scripts\python.exe
```

A command such as `.\.venv\Scripts\python.exe` only works when PowerShell is
already inside `edge-computing-project`.

## Do not type the accented folder path

The folder `OPTIMISATION POUR LES SYSTÈMES CONNECTÉS` contains accented
characters. Copying it between applications can change its Unicode form, so
PowerShell may say the path does not exist even though the folder is there.

Let PowerShell find the project instead:

```powershell
$project = Get-ChildItem "D:\dossier zied" -Directory -Recurse -Filter "edge-computing-project" -ErrorAction Stop | Select-Object -First 1
Set-Location $project.FullName
```

After that, use relative commands such as `.\run-tests.cmd`.

## Recommended: run all tests with the `.cmd` shortcut

The `.cmd` shortcut works from any folder and avoids PowerShell execution-policy
problems:

```powershell
$project = Get-ChildItem "D:\dossier zied" -Directory -Recurse -Filter "edge-computing-project" -ErrorAction Stop | Select-Object -First 1
Set-Location $project.FullName
.\run-tests.cmd
```

You can also double-click `run-tests.cmd` in File Explorer.

## Single-cloudlet event demo

Inside the project folder:

```powershell
.\.venv\Scripts\python.exe scripts\single_cloudlet_event_demo.py
```

This prints the arrival, queue, start, and completion events, followed by a
table of waiting and response times. It ends with a hand-calculation check.

## Run one test file

```powershell
.\run-tests.cmd tests\test_workload.py -q
```

## PowerShell alternative

If `.ps1` scripts are allowed:

```powershell
.\run-tests.ps1
.\run-tests.ps1 tests\test_workload.py -q
```

If PowerShell blocks it, use `run-tests.cmd` instead, or run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ".\run-tests.ps1"
```

## Make a reusable function

Open your PowerShell profile:

```powershell
notepad $PROFILE
```

Add this function:

```powershell
function Run-EdgeTests {
    $project = Get-ChildItem "D:\dossier zied" -Directory -Recurse -Filter "edge-computing-project" -ErrorAction Stop | Select-Object -First 1
    Push-Location $project.FullName
    try {
        .\run-tests.cmd @args
    }
    finally {
        Pop-Location
    }
}
```

Restart PowerShell, then from anywhere:

```powershell
Run-EdgeTests
Run-EdgeTests tests\test_workload.py -q
```

## Configuration check

Inside the project folder:

```powershell
.\.venv\Scripts\python.exe -m edge_sim check-config configs\experiment.yaml
```

## Create a desktop shortcut

```powershell
explorer.exe $project.FullName
```

Right-click `run-tests.cmd`, choose **Send to → Desktop (create shortcut)**, and
use the shortcut from anywhere.
