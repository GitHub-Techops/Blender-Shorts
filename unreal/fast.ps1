# Windows 11 puts programs without a window on the 4 slow cores of the i7-12700F. This asks for full speed, only for our own Unreal project's programs (no Windows setting is changed).
# fast.ps1 [seconds]: keeps doing it for new helper programs until Unreal closes
param([int]$Seconds = 0)
Add-Type @'
using System;using System.Runtime.InteropServices;
public class Q{[StructLayout(LayoutKind.Sequential)]public struct PT{public uint V;public uint C;public uint S;}
[DllImport("kernel32.dll")]static extern IntPtr OpenProcess(uint a,bool b,int p);[DllImport("kernel32.dll")]static extern bool CloseHandle(IntPtr h);[DllImport("kernel32.dll",SetLastError=true)]static extern bool SetProcessInformation(IntPtr p,int c,ref PT i,int l);
public static bool Fast(int id){var h=OpenProcess(0x0200,false,id);if(h==IntPtr.Zero)return false;var t=new PT{V=1,C=1,S=0};bool r=SetProcessInformation(h,4,ref t,12);CloseHandle(h);return r;}}
'@
$done = @{}; $end = (Get-Date).AddSeconds($Seconds); $gone = 0
do {
  $ed = @(Get-CimInstance Win32_Process -Filter "Name='UnrealEditor-Cmd.exe' or Name='UnrealEditor.exe'" | ? { $_.CommandLine -match 'WhyInside' } | % { [int]$_.ProcessId })
  $all = $ed + @(Get-CimInstance Win32_Process -Filter "Name='ShaderCompileWorker.exe'" | ? { $ed -contains [int]$_.ParentProcessId } | % { [int]$_.ProcessId })
  foreach ($p in $all) { if (-not $done[$p]) { $done[$p] = 1; "fast $p $([Q]::Fast($p))" } }
  if ($ed.Count) { $gone = 0 } else { $gone++ }
  if ($Seconds) { Start-Sleep 3 }
} while ($Seconds -and (Get-Date) -lt $end -and $gone -lt 8)
