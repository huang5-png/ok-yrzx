using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyTitle("ok-yrzx launcher")]
[assembly: AssemblyDescription("Thin launcher for ok-yrzx (unofficial ok-script project)")]
[assembly: AssemblyCompany("ok-yrzx contributors")]
[assembly: AssemblyProduct("ok-yrzx")]
[assembly: AssemblyVersion("0.5.0.0")]
[assembly: AssemblyFileVersion("0.5.0.0")]
[assembly: AssemblyInformationalVersion("0.5.0")]

internal static class Program
{
    [STAThread]
    private static int Main(string[] args)
    {
        string exePath = Assembly.GetExecutingAssembly().Location;
        string dir = Path.GetDirectoryName(Path.GetFullPath(exePath));
        string selfName = Path.GetFileNameWithoutExtension(exePath).ToLowerInvariant();
        bool daily = selfName.Contains("daily");
        foreach (string a in args)
        {
            string lower = a.ToLowerInvariant();
            if (lower == "daily" || lower == "--daily") daily = true;
            if (lower == "gui" || lower == "--gui") daily = false;
        }

        string script = Path.Combine(dir, daily ? "run_daily.py" : "start_gui.py");
        string pythonw = Path.Combine(dir, Path.Combine(".venv", Path.Combine("Scripts", "pythonw.exe")));
        if (!File.Exists(pythonw) || !File.Exists(script))
        {
            MessageBox.Show(
                "找不到运行环境或脚本：\n" + pythonw + "\n" + script +
                "\n\n请确认 .venv 已按 README 安装，且本 exe 位于项目根目录。",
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
