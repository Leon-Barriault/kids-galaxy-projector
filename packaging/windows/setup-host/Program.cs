using System;
using System.Drawing;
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
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new SetupWindow());
        }
    }

    internal sealed class SetupWindow : Form
    {
        private readonly WebView2 view = new WebView2();

        public SetupWindow()
        {
            Text = "Kids Galaxy";
            Width = 980;
            Height = 760;
            StartPosition = FormStartPosition.CenterScreen;
            MinimumSize = new Size(720, 560);
            view.Dock = DockStyle.Fill;
            Controls.Add(view);
            Load += OnLoad;
        }

        private async void OnLoad(object sender, EventArgs e)
        {
            try
            {
                await view.EnsureCoreWebView2Async();
            }
            catch (Exception)
            {
                MessageBox.Show(
                    this,
                    "The setup window needs Microsoft Edge WebView2. The wizard will open in a browser instead.",
                    "Kids Galaxy",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Information);
                DialogResult = DialogResult.Cancel;
                Close();
                Environment.Exit(2);
                return;
            }

            view.CoreWebView2.Settings.AreDefaultContextMenusEnabled = false;
            view.CoreWebView2.Settings.AreDevToolsEnabled = false;
            view.CoreWebView2.NavigationStarting += OnNavigationStarting;
            view.CoreWebView2.NewWindowRequested += OnNewWindowRequested;
            view.CoreWebView2.Navigate(Program.SetupUrl);
        }

        private static void OnNavigationStarting(object sender, CoreWebView2NavigationStartingEventArgs e)
        {
            if (!IsLoopbackRoomPage(e.Uri))
            {
                e.Cancel = true;
            }
        }

        private static void OnNewWindowRequested(object sender, CoreWebView2NewWindowRequestedEventArgs e)
        {
            e.Handled = true;
        }

        internal static bool IsLoopbackRoomPage(string uri)
        {
            if (!Uri.TryCreate(uri, UriKind.Absolute, out Uri parsed))
            {
                return false;
            }

            if (!string.Equals(parsed.Scheme, Uri.UriSchemeHttp, StringComparison.OrdinalIgnoreCase))
            {
                return false;
            }

            if (parsed.Port != 8000)
            {
                return false;
            }

            return string.Equals(parsed.Host, "127.0.0.1", StringComparison.OrdinalIgnoreCase)
                || string.Equals(parsed.Host, "localhost", StringComparison.OrdinalIgnoreCase);
        }
    }
}
