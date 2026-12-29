using System;

namespace KidsGalaxySetupHost
{
    /// <summary>What a link on the setup page opens. Everything that is not listed stays closed.</summary>
    internal enum RoomLink
    {
        Refused,
        SetupPage,
        Wall,
        ManagerPage,
        NetworkSettings,
    }

    internal static class RoomLinks
    {
        private const int RoomPort = 8000;

        public static RoomLink Of(string address)
        {
            if (!Uri.TryCreate(address, UriKind.Absolute, out Uri? link))
            {
                return RoomLink.Refused;
            }

            // The page sends the adult there when Windows calls the network of the room Public.
            if (link.Scheme == "ms-settings")
            {
                return link.AbsoluteUri.StartsWith("ms-settings:network", StringComparison.Ordinal)
                    ? RoomLink.NetworkSettings
                    : RoomLink.Refused;
            }

            if (!IsThisComputer(link))
            {
                return RoomLink.Refused;
            }

            switch (link.AbsolutePath)
            {
                case "/setup":
                    return RoomLink.SetupPage;
                case "/":
                    return RoomLink.Wall;
                case "/manager":
                    return RoomLink.ManagerPage;
                default:
                    return RoomLink.Refused;
            }
        }

        private static bool IsThisComputer(Uri link)
        {
            return link.Scheme == Uri.UriSchemeHttp
                && link.Port == RoomPort
                && (link.Host == "127.0.0.1" || link.Host == "localhost");
        }
    }
}
