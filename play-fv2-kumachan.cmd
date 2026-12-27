@echo off
rem Fighting Vipers 2 with Kumachan, the bear of the first game: one more cell
rem at the end of the select row. See docs\fv2-kumachan.md.
rem
rem He is made of one file, to be put in this folder: fv2-kumachan.dat. Without
rem it he isn't there. The custom fighter's cell is before his, if that one is on
rem (play-fv2-custom.cmd, or --custom-fighter here).
rem
rem The setting is kept in settings.ini (kumachan = 1). To remove it: run
rem jouer-fv2.cmd once with --no-kumachan, or Versus, KUMACHAN in the menu.
setlocal
set PATH=C:\msys64\mingw64\bin;%PATH%
rem The game's own zip: change this line if it is elsewhere.
set ROM=%~dp0..\SOURCES\fvipers2.zip
rem What belongs to this port -- settings, NVRAM, log, and the file above --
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
"build\bin\fv2.exe" "%ROM%" --game fvipers2 --kumachan %*
