using System;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using GameProtocol;

namespace GameClientSdk
{
    public enum MessageId : ushort { Ping = 1, Echo = 2, Who = 3, Broadcast = 4, Quit = 5, Heartbeat = 6 }

    public class ResponseEnvelope
    {
        public int code { get; set; }
        public string msg { get; set; }
        public JToken data { get; set; }
        public int reqId { get; set; }
    }

    public class GameClient : IDisposable
    {
        private TcpClient _client;
        private NetworkStream _stream;
        private int _nextReqId;
        private Thread _heartbeatThread;
        private bool _running;

        public void Connect(string host, int port)
        {
            _client = new TcpClient();
            _client.Connect(host, port);
            _stream = _client.GetStream();
            _nextReqId = 1;
            _running = true;
            _heartbeatThread = new Thread(HeartbeatLoop);
            _heartbeatThread.Start();
        }

        public void Dispose()
        {
            _running = false;
            try { _stream?.Close(); } catch { }
            try { _client?.Close(); } catch { }
        }

        public int NewReqId()
        {
            int id = _nextReqId;
            _nextReqId++;
            if (_nextReqId > int.MaxValue - 1) _nextReqId = 1;
            return id;
        }

        public ResponseEnvelope Send<TReq>(MessageId msgId, TReq request)
        {
            byte[] bytes = Encoding.UTF8.GetBytes(JsonConvert.SerializeObject(request));
            BinaryProtocol.WriteFrame(_stream, (ushort)msgId, bytes);
            ushort respId;
            byte[] payload;
            if (!BinaryProtocol.TryReadFrame(_stream, out respId, out payload)) return null;
            string json = Encoding.UTF8.GetString(payload);
            return JsonConvert.DeserializeObject<ResponseEnvelope>(json);
        }

        public void SendOneWay<TReq>(MessageId msgId, TReq request)
        {
            byte[] bytes = Encoding.UTF8.GetBytes(JsonConvert.SerializeObject(request));
            BinaryProtocol.WriteFrame(_stream, (ushort)msgId, bytes);
        }

        private void HeartbeatLoop()
        {
            while (_running)
            {
                SendOneWay(MessageId.Heartbeat, null);
                Thread.Sleep(30000); // 每 30 秒发送心跳
            }
        }
    }
}




