@echo off
rem Fighting Vipers 2 with this port's shadows: the fighters' real models lit by
rem the stage's light, in place of the simplified pieces the ROM flattens onto the
rem floor. See docs\fv2-ombres.md. Pepsiman, Kumachan and Dreamcast's training
rem stage come with it when their files are there (play-fv2-custom.cmd,
rem play-fv2-kumachan.cmd).
rem
rem Only the GPU renderer draws them (Display > 3D renderer: GPU or Auto). The
rem first seconds are the game's picture as it is: they come on once the GPU's
rem start-up check has passed.
rem
rem This launcher turns them on for this run only (VF3_SHADOWS=1). To keep them
rem on: Display > Quality > Enhanced shadows in the menu (settings.ini:
rem enhanced_shadows = 1).
rem
rem   play-fv2-shadows.cmd log    writes in log.txt, at each change of stage, its
rem                               number and what the shadows do there: how many
rem                               maps, the light's direction, which layers take
rem                               them. To name a stage where something is wrong.
setlocal
set PATH=C:\msys64\mingw64\bin;%PATH%
rem The game's own zip: change this line if it is elsewhere.
set ROM=%~dp0..\SOURCES\fvipers2.zip
rem Dreamcast's training stage, when its folder is there (docs\DECOR-TRAINING-DREAMCAST.md)
if not defined VF3_SCENE if exist "%~dp0..\MODS\DECOR-TRAINING-DREAMCAST\donnees" set "VF3_SCENE=%~dp0..\MODS\DECOR-TRAINING-DREAMCAST\donnees"
if defined VF3_DATA goto data_named
set "VF3_DATA=%~dp0"
if "%VF3_DATA:~-1%"=="\" set "VF3_DATA=%VF3_DATA:~0,-1%"
:data_named
set VF3_SHADOWS=1
if /i "%~1"=="log" set VF3_SHADOW_WHY=1
cd /d "%~dp0"
if not exist "build\bin\fv2.exe" (
  echo build\bin\fv2.exe is missing: install SDL 3 then run construire.cmd.
  pause
  exit /b 1
)
"build\bin\fv2.exe" "%ROM%" --game fvipers2 --custom-fighter --kumachan
