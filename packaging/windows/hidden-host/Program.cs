using System;
using System.Diagnostics;
using System.IO;
using System.Text;

namespace KidsGalaxyHidden
{
    internal static class Program
    {
        [STAThread]
        private static int Main(string[] args)
        {
            bool wait = false;
            bool sta = false;
            bool nonInteractive = false;
            string? file = null;
            var extra = new StringBuilder();

            for (int i = 0; i < args.Length; i++)
            {
                string arg = args[i];
                if (string.Equals(arg, "-Wait", StringComparison.OrdinalIgnoreCase))
                {
                    wait = true;
                    continue;
                }
                if (string.Equals(arg, "-STA", StringComparison.OrdinalIgnoreCase))
                {
                    sta = true;
                    continue;
                }
                if (string.Equals(arg, "-NonInteractive", StringComparison.OrdinalIgnoreCase))
                {
                    nonInteractive = true;
                    continue;
                }
                if (string.Equals(arg, "-File", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                {
                    file = args[++i];
                    continue;
                }
                if (extra.Length > 0)
                {
                    extra.Append(' ');
                }
                extra.Append(Quote(arg));
            }

            if (string.IsNullOrEmpty(file) || !File.Exists(file))
            {
                return 2;
            }

            string powershell = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.System),
                "WindowsPowerShell",
                "v1.0",
                "powershell.exe");
            var arguments = new StringBuilder();
            arguments.Append("-NoProfile ");
            if (sta)
            {
                arguments.Append("-STA ");
            }
            if (nonInteractive)
            {
                arguments.Append("-NonInteractive ");
            }
            arguments.Append("-ExecutionPolicy Bypass -File ");
            arguments.Append(Quote(file));
            if (extra.Length > 0)
            {
                arguments.Append(' ');
                arguments.Append(extra);
            }

            var start = new ProcessStartInfo
            {
                FileName = powershell,
                Arguments = arguments.ToString(),
                UseShellExecute = false,
                CreateNoWindow = true,
                WorkingDirectory = Path.GetDirectoryName(file) ?? Environment.CurrentDirectory,
            };

            using (Process? process = Process.Start(start))
            {
                if (process == null)
                {
                    return 1;
                }
                if (!wait)
                {
                    return 0;
                }
                process.WaitForExit();
                return process.ExitCode;
            }
        }

        private static string Quote(string value)
        {
            if (value.IndexOfAny(new[] { ' ', '\t', '"' }) < 0)
            {
                return value;
            }
            return "\"" + value.Replace("\"", "\\\"") + "\"";
        }
    }
}
