@echo off
rem Fighting Vipers 2 : capture passive des textures du moteur 3D. Rien a
rem presser : on traverse les ecrans, et chaque texture qu'un polygone
rem echantillonne est ecrite une fois, en PNG, nommee par le hachage de son
rem contenu. Voir docs\fv2-hd-3d.md.
rem
rem Sortie : Textures3D-dump\fvipers2 a cote de ce fichier, avec un
rem textures.csv qui dit ou chaque texture a ete trouvee (il s'ajoute d'une
rem seance a l'autre, il ne se reecrit pas).
rem
rem Ce qui n'est pas affiche n'est pas capture : pour avoir les textures d'un
rem combat il faut aller jusqu'au combat. Les textures unies ne sont ecrites que
rem si un jeu de couleurs de Kuhn est installe (son armure en est une) : dans un
rem pack, une image unie remplace TOUT aplat de meme taille et de meme couleur.
setlocal
set PATH=C:\msys64\mingw64\bin;%PATH%
set ROM=C:\Users\frede\Documents\SEGA Model 3\ROMs\fvipers2.zip
cd /d "%~dp0"
set "VF3_DATA=%~dp0"
if "%VF3_DATA:~-1%"=="\" set "VF3_DATA=%VF3_DATA:~0,-1%"
if not exist "build\bin\fv2.exe" (
  echo build\bin\fv2.exe manque : installer SDL 3 puis lancer construire.cmd.
  pause
  exit /b 1
)
"build\bin\fv2.exe" "%ROM%" --game fvipers2 --hd-3d-dump %*
