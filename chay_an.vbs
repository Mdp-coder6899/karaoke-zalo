' Bat may chu Karaoke an (khong hien cua so den). Duoc dat trong thu muc Startup cua Windows.
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
folder = fso.GetParentFolderName(WScript.ScriptFullName)

' Neu may chu dang chay roi thi thoi, tranh bat 2 lan
Set wmi = GetObject("winmgmts:\\.\root\cimv2")
Set procs = wmi.ExecQuery("SELECT * FROM Win32_Process WHERE Name = 'cmd.exe' AND CommandLine LIKE '%chay_may_chu.bat%'")
If procs.Count > 0 Then WScript.Quit

sh.Run "cmd /c """ & folder & "\chay_may_chu.bat""", 0, False
