Set WshShell = CreateObject("WScript.Shell")
WshShell.Run chr(34) & "f:\UGI_AI\venv\Scripts\pythonw.exe" & Chr(34) & " " & chr(34) & "f:\UGI_AI\windows_hotkey.pyw" & chr(34), 0
Set WshShell = Nothing
