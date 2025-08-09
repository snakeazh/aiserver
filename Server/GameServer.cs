using System;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Threading;

namespace GameServerApp
{
    /// <summary>
    /// 基础 TCP 游戏服务器，带简易命令处理框架。
    /// 避免使用异步/泛型/LINQ 等高级特性。
    /// </summary>
    class GameServer
    {
        private TcpListener _listener;
        private bool _isRunning;

        public GameServer(int port)
        {
            _listener = new TcpListener(IPAddress.Any, port);
        }

        /// <summary>
        /// 启动服务器主循环。
        /// </summary>
        public void Start()
        {
            _listener.Start();
            _isRunning = true;
            Console.WriteLine("服务器已启动，等待客户端连接...");

            // 示例：注册一个模块（如后续存在）
            try
            {
                // 扫描并注册带 MessageContract 的类型，便于泛型方法推断
                MessageContractTypeRegistry.RegisterFromAssembly(typeof(Handlers.ExampleModule));
                BinaryHandlerRegistry.RegisterModule(new Handlers.ExampleModule());
                // 注册认证模块
                MessageContractTypeRegistry.RegisterFromAssembly(typeof(Handlers.AuthModule));
                BinaryHandlerRegistry.RegisterModule(new Handlers.AuthModule());
            }
            catch { }

            while (_isRunning)
            {
                if (!_listener.Pending())
                {
                    Thread.Sleep(100);
                    continue;
                }

                TcpClient client = _listener.AcceptTcpClient();
                Console.WriteLine("客户端已连接。");

                Session handler = new Session(client);
                Thread clientThread = new Thread(new ThreadStart(handler.Run));
                clientThread.Start();
            }
        }

        public void Stop()
        {
            _isRunning = false;
            _listener.Stop();
        }
    }
}


