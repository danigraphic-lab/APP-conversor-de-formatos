# Crea los accesos directos del Conversor (escritorio y menú Inicio) con su icono y su
# identificador de aplicación, para que Windows lo agrupe en un solo icono de la barra de tareas.
$ErrorActionPreference = 'Stop'
$code = @'
using System;
using System.Runtime.InteropServices;
using System.Text;

[ComImport, Guid("000214F9-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IShellLinkW {
    void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder f, int c, IntPtr d, uint fl);
    void GetIDList(out IntPtr p);
    void SetIDList(IntPtr p);
    void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int c);
    void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string s);
    void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int c);
    void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string s);
    void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int c);
    void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string s);
    void GetHotkey(out short h);
    void SetHotkey(short h);
    void GetShowCmd(out int i);
    void SetShowCmd(int i);
    void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int c, out int i);
    void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string s, int i);
    void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string s, uint r);
    void Resolve(IntPtr h, uint f);
    void SetPath([MarshalAs(UnmanagedType.LPWStr)] string s);
}

[ComImport, Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IPropertyStore {
    void GetCount(out uint c);
    void GetAt(uint i, out PropertyKey k);
    void GetValue(ref PropertyKey k, out PropVariant v);
    void SetValue(ref PropertyKey k, ref PropVariant v);
    void Commit();
}

[ComImport, Guid("0000010b-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IPersistFile {
    void GetClassID(out Guid g);
    [PreserveSig] int IsDirty();
    void Load([MarshalAs(UnmanagedType.LPWStr)] string f, uint m);
    void Save([MarshalAs(UnmanagedType.LPWStr)] string f, bool r);
    void SaveCompleted([MarshalAs(UnmanagedType.LPWStr)] string f);
    void GetCurFile([MarshalAs(UnmanagedType.LPWStr)] out string f);
}

[StructLayout(LayoutKind.Sequential, Pack = 4)]
public struct PropertyKey { public Guid fmtid; public uint pid; }

[StructLayout(LayoutKind.Explicit, Size = 24)]
public struct PropVariant { [FieldOffset(0)] public ushort vt; [FieldOffset(8)] public IntPtr p; }

[ComImport, Guid("00021401-0000-0000-C000-000000000046")]
class CShellLink { }

public static class Atajo {
    public static void Crear(string lnk, string target, string args, string dir, string icon, string appId, string desc) {
        IShellLinkW l = (IShellLinkW)new CShellLink();
        l.SetPath(target); l.SetArguments(args); l.SetWorkingDirectory(dir);
        l.SetIconLocation(icon, 0); l.SetDescription(desc);
        IPropertyStore ps = (IPropertyStore)l;
        PropertyKey k = new PropertyKey();
        k.fmtid = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"); k.pid = 5;
        PropVariant v = new PropVariant(); v.vt = 31; v.p = Marshal.StringToCoTaskMemUni(appId);
        try { ps.SetValue(ref k, ref v); ps.Commit(); } finally { Marshal.FreeCoTaskMem(v.p); }
        ((IPersistFile)l).Save(lnk, true);
    }
}
'@
try {
    $dir = $PSScriptRoot
    $pyw = Join-Path $dir 'venv\Scripts\pythonw.exe'
    $lanzador = Join-Path $dir 'Conversor.pyw'
    $ico = Join-Path $dir 'conversor.ico'
    $idApp = 'ConversorLocal.Conversor'
    $desc = 'Conversor de formatos de audio, vídeo e imágenes'
    if (-not (Test-Path $pyw)) { throw 'No existe el entorno de la app. Ejecuta instalar.bat.' }
    Add-Type -TypeDefinition $code -Language CSharp
    $nombre = 'Conversor de formatos.lnk'
    foreach ($d in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))) {
        [Atajo]::Crear((Join-Path $d $nombre), $pyw, ('"' + $lanzador + '"'), $dir, $ico, $idApp, $desc)
    }
    # Si la app ya estaba anclada en la barra de tareas, se actualiza ese icono para que no haga falta desanclarla.
    $anclados = Join-Path $env:APPDATA 'Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar'
    if (Test-Path $anclados) {
        $wsh = New-Object -ComObject WScript.Shell
        Get-ChildItem -Path $anclados -Filter *.lnk | ForEach-Object {
            $l = $wsh.CreateShortcut($_.FullName)
            if (($l.Arguments -like '*conversor.py*') -or ($_.Name -eq $nombre)) {
                [Atajo]::Crear($_.FullName, $pyw, ('"' + $lanzador + '"'), $dir, $ico, $idApp, $desc)
            }
        }
    }
    Write-Host '  Accesos directos creados en el escritorio y en el menú Inicio.'
    exit 0
} catch {
    Write-Host ('  ERROR: ' + $_.Exception.Message)
    exit 1
}
