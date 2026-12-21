@echo off
echo Adds the "hovernode-fleet" MCP server to the Claude desktop app config.
echo Make sure the Claude desktop app is fully QUIT (tray icon - Quit) before continuing.
pause
"C:\Python314\python.exe" "%~dp0register_fleet_mcp.py" > "%~dp0register_fleet_mcp.log" 2>&1
type "%~dp0register_fleet_mcp.log"
echo.
echo Done. Relaunch Claude; in a chat, ask it to run fleet_status.
pause
