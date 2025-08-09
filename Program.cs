using System;

namespace GameServerApp
{
    class Program
    {
        static void Main(string[] args)
        {
            int port = 8888; // 默认端口
            if (args.Length > 0)
            {
                int.TryParse(args[0], out port);
            }

            GameServer server = new GameServer(port);
            server.Start();
        }
    }
}

