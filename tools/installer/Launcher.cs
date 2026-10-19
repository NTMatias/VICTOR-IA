using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

[assembly: System.Reflection.AssemblyTitle("VICTOR.IA")]
[assembly: System.Reflection.AssemblyDescription("Iniciar VICTOR.IA")]
[assembly: System.Reflection.AssemblyVersion("8.0.0.0")]
[assembly: System.Reflection.AssemblyFileVersion("8.0.0.1")]

internal static class Launcher {
    [STAThread]
    private static int Main(string[] args) {
        try {
            string root = AppDomain.CurrentDomain.BaseDirectory;
            string engine = Path.Combine(root, "victor-desktop.exe");
            string browser = Path.Combine(root, "runtime", "webview2");
            foreach (string file in new string[] { engine, Path.Combine(root,"python","python.exe"),
                     Path.Combine(root,"desktop_backend.py"), Path.Combine(browser,"msedgewebview2.exe") }) {
                if (!File.Exists(file)) throw new InvalidOperationException("Faltan componentes de VICTOR.IA. Vuelve a ejecutar el instalador.");
            }
            if (args.Length == 1 && args[0] == "--verify-install") return 0;
            if (args.Length != 0) throw new InvalidOperationException("Abre VICTOR desde su acceso directo.");
            var start = new ProcessStartInfo(engine);
            start.WorkingDirectory = root;
            start.UseShellExecute = false;
            start.CreateNoWindow = true;
            start.EnvironmentVariables["WEBVIEW2_BROWSER_EXECUTABLE_FOLDER"] = browser;
            start.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
            Process.Start(start);
            return 0;
        } catch (Exception error) {
            if (args.Length == 1 && args[0] == "--verify-install") return 1;
            string message = error is InvalidOperationException ? error.Message : "No se pudo abrir VICTOR.IA. Repite la instalación o consulta el registro de Windows.";
            MessageBox.Show(message, "VICTOR.IA", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
