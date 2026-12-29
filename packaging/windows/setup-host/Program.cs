using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

namespace KidsGalaxySetupHost
{
    internal static class Program
    {
        internal const string SetupUrl = "http://127.0.0.1:8000/setup";

        [STAThread]
        private static void Main()
        {
            if (OpenWindow.BringToFront())
            {
                return;
            }

            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new SetupWindow());
        }

        internal static void OpenSetupInDefaultBrowser()
        {
            OpenInWindows(SetupUrl);
        }

        internal static void OpenInWindows(string address)
        {
            Process.Start(new ProcessStartInfo
            {
                FileName = address,
                UseShellExecute = true,
            });
        }
    }

    internal sealed class SetupWindow : Form
    {
        private const float UsualDpi = 96f;

        private static readonly Size WantedSize = new Size(1040, 820);
        private static readonly Size SmallestSize = new Size(720, 560);

        private readonly WebView2 view = new WebView2();

        public SetupWindow()
        {
            Text = "Kids Galaxy";
            Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
            StartPosition = FormStartPosition.Manual;
            view.Dock = DockStyle.Fill;
            Controls.Add(view);
        }

        // WebView2 keeps its files beside the program when nobody says otherwise. Nobody
        // may write in Program Files, so the window could never open there.
        private static string BrowserFolder
        {
            get
            {
                return Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "KidsGalaxySetup");
            }
        }

        protected override async void OnLoad(EventArgs e)
        {
            base.OnLoad(e);
            FitTheScreen();
            try
            {
                CoreWebView2Environment environment =
                    await CoreWebView2Environment.CreateAsync(null, BrowserFolder);
                await view.EnsureCoreWebView2Async(environment);
            }
            catch (Exception)
            {
                Program.OpenSetupInDefaultBrowser();
                Close();
                return;
            }

            view.CoreWebView2.Settings.AreDefaultContextMenusEnabled = false;
            view.CoreWebView2.Settings.AreDevToolsEnabled = false;
            view.CoreWebView2.DocumentTitleChanged += OnDocumentTitleChanged;
            view.CoreWebView2.NavigationStarting += OnNavigationStarting;
            view.CoreWebView2.NewWindowRequested += OnNewWindowRequested;
            view.CoreWebView2.Navigate(Program.SetupUrl);
        }

        /// <summary>In the middle of the screen, and never larger than the free part of it.</summary>
        private void FitTheScreen()
        {
            float scale = DeviceDpi / UsualDpi;
            Rectangle free = Screen.FromControl(this).WorkingArea;
            int width = Math.Min((int)(WantedSize.Width * scale), free.Width);
            int height = Math.Min((int)(WantedSize.Height * scale), free.Height);
            MinimumSize = new Size(
                Math.Min((int)(SmallestSize.Width * scale), width),
                Math.Min((int)(SmallestSize.Height * scale), height));
            SetBounds(
                free.X + ((free.Width - width) / 2),
                free.Y + ((free.Height - height) / 2),
                width,
                height);
        }

        /// <summary>The window has the name of the page, in the language of the page.</summary>
        private void OnDocumentTitleChanged(object? sender, object e)
        {
            Text = view.CoreWebView2.DocumentTitle;
        }

        private static void OnNavigationStarting(object? sender, CoreWebView2NavigationStartingEventArgs e)
        {
            RoomLink link = RoomLinks.Of(e.Uri);
            if (link == RoomLink.SetupPage)
            {
                return;
            }

            e.Cancel = true;
            OpenOutside(link, e.Uri);
        }

        private static void OnNewWindowRequested(object? sender, CoreWebView2NewWindowRequestedEventArgs e)
        {
            e.Handled = true;
            OpenOutside(RoomLinks.Of(e.Uri), e.Uri);
        }

        /// <summary>The wall belongs on the projector, and the settings belong to Windows.</summary>
        private static void OpenOutside(RoomLink link, string address)
        {
            switch (link)
            {
                case RoomLink.Wall:
                    RunRoomScript("kids-galaxy-houston-open-wall.ps1");
                    break;
                case RoomLink.ManagerPage:
                    RunRoomScript("kids-galaxy-houston-open-manager.ps1");
                    break;
                case RoomLink.NetworkSettings:
                    Program.OpenInWindows(address);
                    break;
            }
        }

        private static void RunRoomScript(string name)
        {
            string host = Path.GetDirectoryName(Application.ExecutablePath) ?? string.Empty;
            string script = Path.Combine(host, "..", "scripts", name);
            Process.Start(new ProcessStartInfo
            {
                FileName = Path.Combine(host, "KidsGalaxyHidden.exe"),
                Arguments = "-File \"" + Path.GetFullPath(script) + "\"",
                UseShellExecute = false,
            });
        }
    }
}
