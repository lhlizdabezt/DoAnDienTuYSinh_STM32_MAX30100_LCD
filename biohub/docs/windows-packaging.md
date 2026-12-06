# Build the Windows installer

The Windows x64 recipe packages the BioHub desktop bridge for a per-user installation. Start from a fresh checkout of the release tag you intend to build. Use [Windows Python 3.12 x64](https://www.python.org/downloads/windows/) with Tcl/Tk, [Inno Setup](https://jrsoftware.org/inno-setup/downloads), and PowerShell. The examples use Inno Setup 6.7.4. The Python environment uses pySerial 3.5 from the project requirements and [PyInstaller 6.22.3](https://pyinstaller.org/en/stable/usage.html).

1. Open PowerShell in the repository root. Set the version to the GitHub release tag without its leading v. Adjust the compiler path to match your Inno Setup installation.

   ```powershell
   $version = '1.3.2'
   $compiler = 'C:\Program Files (x86)\Inno Setup 6\ISCC.exe'
   $build = Join-Path $env:TEMP ("BioHub-build-" + [guid]::NewGuid())
   New-Item -ItemType Directory -Path $build | Out-Null
   py -3.12 -m venv (Join-Path $build '.venv')
   $python = Join-Path $build '.venv\Scripts\python.exe'
   & $python -m pip install -r .\biohub\requirements.txt 'PyInstaller==6.22.3'
   if ($LASTEXITCODE) { throw 'BioHub build dependencies failed to install.' }
   ```

2. Check that Tkinter is available. Run the bridge test suite and build the application.

   ```powershell
   & $python -c 'import tkinter; print(tkinter.TkVersion)'
   Push-Location .\biohub
   try {
       & $python -m unittest -v
       if ($LASTEXITCODE) { throw 'BioHub bridge tests failed.' }
   } finally {
       Pop-Location
   }
   $dist = Join-Path $build 'dist'
   $work = Join-Path $build 'work'
   & $python -m PyInstaller --noconfirm --onedir --windowed --noupx --name BioHub --distpath $dist --workpath $work --specpath $build .\biohub\app.py
   if ($LASTEXITCODE) { throw 'BioHub application build failed.' }
   ```

3. Compile the Inno Setup recipe. The installer bundles the frozen application and its runtime.

   ```powershell
   $frozen = Join-Path $dist 'BioHub'
   $output = Join-Path $build 'installer'
   & $compiler "/DFreezeRoot=$frozen" "/DReleaseRoot=$output" "/DBioHubVersion=$version" .\biohub\release\BioHub.iss
   if ($LASTEXITCODE) { throw 'BioHub installer build failed.' }
   Get-FileHash -Algorithm SHA256 (Join-Path $output "BioHub-Setup-$version-Windows-x64.exe")
   ```

Use a separate Windows test account to check installation and removal when an earlier BioHub installation is in use. Start BioHub from the Start menu. Check that the desktop window opens and the port controls respond. For live data, program the boards using the [firmware setup and bench instructions](../README.md#hardware-and-firmware). The packaged bridge writes session CSV files to %LOCALAPPDATA%\BioHub\data.

The public release supplies the recipe and source. Download build tools separately from their publishers. Preserve the upstream license and notice requirements for the [Python runtime](https://docs.python.org/3/license.html), [Tcl/Tk](https://www.tcl-lang.org/software/tcltk/license.html), [pySerial](https://pypi.org/project/pyserial/), [PyInstaller](https://pyinstaller.org/en/stable/license.html), and [Inno Setup](https://jrsoftware.org/ishelp/topic_license.htm) if you redistribute a built package.
