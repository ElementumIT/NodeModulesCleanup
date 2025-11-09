## Running NodeModulesCleanup

From the project root run:

```powershell
python NodeModulesCleanup.py "D:\Users\bolges\Documents\HydroGear\Code2007" "11/12/2019"
```

Replace the first argument with the directory you want to scan and the second argument with your cutoff date (MM/DD/YYYY). Any `node_modules` directories that contain only files older than the cutoff will be printed to the console.

For each qualifying directory, the script also shows the most recent file date it found and prompts `Delete this directory (y/n)`. Answer `y` to remove it immediately (`rd /s /q` on Windows for speed) or press Enter/`n` to skip.
