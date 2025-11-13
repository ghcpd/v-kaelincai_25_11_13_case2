# PowerShell wrapper to run run_all.sh
$cwd = Split-Path -Parent $MyInvocation.MyCommand.Definition
cd $cwd
bash run_all.sh
