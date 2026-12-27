@echo off
rem Fighting Vipers 2 with the custom fighter: one more cell at the end of the
rem select row, cursor 14, with Del Sol, Kuhn and BM before it.
rem See docs\fv2-custom-fighter.md.
rem
rem He is made of two files, to be put in this folder: fv2-custom-body.dat, without
rem which he isn't there, and fv2-custom-fighter.dat, his moves and noises.
rem
rem The setting is kept in settings.ini (custom_fighter = 1). To remove it: run
rem jouer-fv2.cmd once with --no-custom-fighter, or Versus, CUSTOM FIGHTER in
rem the menu.
setlocal
set PATH=C:\msys64\mingw64\bin;%PATH%
rem The game's own zip: change this line if it is elsewhere.
set ROM=%~dp0..\SOURCES\fvipers2.zip
rem What belongs to this port -- settings, NVRAM, log, and the two files above --
rem is looked for in the project's folder, the one this launcher sits in, unless
rem VF3_DATA already names another.
if defined VF3_DATA goto data_named
set "VF3_DATA=%~dp0"
if "%VF3_DATA:~-1%"=="\" set "VF3_DATA=%VF3_DATA:~0,-1%"
:data_named
cd /d "%~dp0"
if not exist "build\bin\fv2.exe" (
  echo build\bin\fv2.exe is missing: install SDL 3 then run construire.cmd.
  pause
  exit /b 1
)
"build\bin\fv2.exe" "%ROM%" --game fvipers2 --custom-fighter %*
