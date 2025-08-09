using System;
using System.Net.Sockets;
using System.Text;
using GameClientSdk;
using GameProtocol; // 添加此 using，如果需要直接访问 BinaryProtocol

class Program
{
    static void Main(string[] args)
    {
        string host = args.Length > 0 ? args[0] : "127.0.0.1";
        int port = args.Length > 1 ? int.Parse(args[1]) : 8888;

        Console.WriteLine($"Connecting to {host}:{port} ...");
        using var client = new GameClient();
        client.Connect(host, port);

        // 发送 Echo
        var req = new { reqId = client.NewReqId(), text = "hello from client" };
        var env = client.Send(MessageId.Echo, req);
        Console.WriteLine($"Resp code={env?.code}, msg={env?.msg}, json={env?.data}");

        // 可选：发送 Who
        env = client.Send(MessageId.Who, new { reqId = client.NewReqId() });
        Console.WriteLine($"WHO: {env?.data}");
    }
}


