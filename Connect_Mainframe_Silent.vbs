' Silent shortcut to open the 3270 Emulator connected to the Server
Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

strPath = fso.GetParentFolderName(WScript.ScriptFullName)
strPort = "2323"

' Reads the automatically saved server IP
strIpFile = fso.BuildPath(strPath, "data\server_ip.txt")
If fso.FileExists(strIpFile) Then
    Set f = fso.OpenTextFile(strIpFile, 1)
    strHost = Trim(f.ReadLine())
    f.Close
Else
    strHost = "127.0.0.1"
End If

' Checks standard pw3270 locations
progFiles   = WshShell.ExpandEnvironmentStrings("%ProgramFiles%") & "\pw3270\pw3270.exe"
progFiles86 = WshShell.ExpandEnvironmentStrings("%ProgramFiles(x86)%") & "\pw3270\pw3270.exe"
localApp    = WshShell.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\pw3270\pw3270.exe"

If fso.FileExists(progFiles) Then
    WshShell.Run """" & progFiles & """ " & strHost & ":" & strPort, 1, False
ElseIf fso.FileExists(progFiles86) Then
    WshShell.Run """" & progFiles86 & """ " & strHost & ":" & strPort, 1, False
ElseIf fso.FileExists(localApp) Then
    WshShell.Run """" & localApp & """ " & strHost & ":" & strPort, 1, False
Else
    ' Runs the connection bat if standard path is not found
    WshShell.CurrentDirectory = strPath
    WshShell.Run "cmd /c Connect_Mainframe.bat", 1, False
End If
