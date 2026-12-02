Set fs = CreateObject("Scripting.FileSystemObject")
folder = fs.GetParentFolderName(WScript.ScriptFullName)
workspace = fs.GetParentFolderName(fs.GetParentFolderName(folder))
python = workspace & "\work\zepeto\venv\Scripts\pythonw.exe"
Set shell = CreateObject("WScript.Shell")
shell.Run Chr(34) & python & Chr(34) & " " & Chr(34) & folder & "\launcher.py" & Chr(34), 0, False
