Set WshShell = CreateObject("WScript.Shell")
' 0 means hidden window
WshShell.Run chr(34) & "f:\UGI_AI\start.bat" & Chr(34), 0
Set WshShell = Nothing
