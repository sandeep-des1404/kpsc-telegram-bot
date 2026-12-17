@echo off
rem Broadcast a video to Instagram Reels + YouTube.
rem Usage: broadcast.bat "<path>.mp4" "<caption>" [--at "HH:MM"] [--yt|--ig|--long]
cd /d "%~dp0"
py -m src.broadcast %*
pause
