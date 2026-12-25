using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyTitle("ok-yrzx launcher")]
[assembly: AssemblyDescription("Thin launcher for ok-yrzx (unofficial ok-script project)")]
[assembly: AssemblyCompany("ok-yrzx contributors")]
[assembly: AssemblyProduct("ok-yrzx")]
[assembly: AssemblyVersion("0.7.1.0")]
[assembly: AssemblyFileVersion("0.7.1.0")]
[assembly: AssemblyInformationalVersion("0.7.1")]

internal static class Program
{
    [STAThread]
    private static int Main(string[] args)
    {
        string exePath = Assembly.GetExecutingAssembly().Location;
        string dir = Path.GetDirectoryName(Path.GetFullPath(exePath));
        // Public launcher is GUI-only. Headless daily runs remain available to
        // developers via run_daily.py, but no separate daily-launcher EXE ships.
        string script = Path.Combine(dir, "start_gui.py");
        string pythonw = Path.Combine(dir, Path.Combine(".venv", Path.Combine("Scripts", "pythonw.exe")));
        bool hasPython = File.Exists(pythonw);
        bool hasScript = File.Exists(script);
        if (!hasPython || !hasScript)
        {
            string cause;
            if (!hasPython && !hasScript)
                cause = "本目录既没有 .venv 运行环境，也没有 start_gui.py：可能只取出了单个 ok-yrzx.exe，或解压的源码包尚未安装 Python 依赖。";
            else if (!hasPython)
                cause = "缺少 .venv\\Scripts\\pythonw.exe：本 exe 是源码薄启动器，不含 Python 运行时。";
            else
                cause = "缺少 start_gui.py：请把本 exe 放回项目根目录（与 start_gui.py 同级）。";

            MessageBox.Show(
                "找不到运行环境或脚本：\n" + pythonw + "\n" + script +
                "\n\n" + cause +
                "\n\n普通用户请从 GitHub Releases 安装官方 PyAppify 包（内置 Python，不需要 .venv），" +
                "或完整解压 ok-yrzx-win32-Standard-full-*.zip 后运行 ok-yrzx.cmd。\n" +
                "想从源码运行，请在项目目录执行：\n" +
                "py -3.12 -m venv .venv\n" +
                ".venv\\Scripts\\python.exe -m pip install -r requirements.txt\n" +
                "然后重新双击本 exe（或运行 .venv\\Scripts\\pythonw.exe start_gui.py）。",
                "ok-yrzx", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }

        var psi = new ProcessStartInfo
        {
            FileName = pythonw,
            Arguments = "\"" + script + "\"",
            WorkingDirectory = dir,
            UseShellExecute = false,
            CreateNoWindow = true
        };
        try
        {
            Process.Start(psi);
            return 0;
        }
        catch (Exception ex)
        {
            MessageBox.Show("启动失败：\n" + ex.Message, "ok-yrzx", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
