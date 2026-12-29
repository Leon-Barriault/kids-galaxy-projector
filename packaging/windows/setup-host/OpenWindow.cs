using System;
using System.Diagnostics;
using System.Runtime.InteropServices;

namespace KidsGalaxySetupHost
{
    /// <summary>One setup window is enough. A second start shows the first one again.</summary>
    internal static class OpenWindow
    {
        private const int Restore = 9;

        public static bool BringToFront()
        {
            using (Process own = Process.GetCurrentProcess())
            {
                foreach (Process other in Process.GetProcessesByName(own.ProcessName))
                {
                    IntPtr window = other.Id == own.Id || other.SessionId != own.SessionId
                        ? IntPtr.Zero
                        : other.MainWindowHandle;
                    if (window == IntPtr.Zero)
                    {
                        continue;
                    }

                    if (IsIconic(window))
                    {
                        ShowWindow(window, Restore);
                    }

                    SetForegroundWindow(window);
                    return true;
                }
            }

            return false;
        }

        [DllImport("user32.dll")]
        [return: MarshalAs(UnmanagedType.Bool)]
        private static extern bool IsIconic(IntPtr window);

        [DllImport("user32.dll")]
        [return: MarshalAs(UnmanagedType.Bool)]
        private static extern bool ShowWindow(IntPtr window, int command);

        [DllImport("user32.dll")]
        [return: MarshalAs(UnmanagedType.Bool)]
        private static extern bool SetForegroundWindow(IntPtr window);
    }
}
