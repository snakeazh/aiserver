using System;
using System.IO;
using System.Net.Sockets;
using GameProtocol; // 添加此 using

namespace GameServerApp
{
    /// <summary>
    /// 会话：与单个客户端的连接与交互。
    /// </summary>
    public class Session
    {
        private TcpClient _client;
        private StreamReader _reader;
        private StreamWriter _writer;
        private DateTime _lastHeartbeatUtc;
        private NetworkStream _netStream;
        private IMessageSerializer _serializer;

        public Session(TcpClient client)
        {
            _client = client;
            _netStream = _client.GetStream();
            _reader = new StreamReader(_netStream);
            _writer = new StreamWriter(_netStream);
            _writer.AutoFlush = true;
            _lastHeartbeatUtc = DateTime.UtcNow;
            _serializer = SerializerRegistry.Default();

            ConnectionManager.Add(this);
        }

        public void Run()
        {
            try
            {
                while (true)
                {
                    ushort messageId;
                    byte[] payload;
                    bool ok = BinaryProtocol.TryReadFrame(_netStream, out messageId, out payload);
                    if (!ok)
                    {
                        Console.WriteLine("客户端断开连接。");
                        break;
                    }

                    if (messageId == (ushort)GameClientSdk.MessageId.Heartbeat)
                    {
                        MarkHeartbeat();
                        SendPayload(messageId, null); // 发送空响应
                        continue;
                    }

                    // 先尝试模块式处理器（特性绑定）
                    var invoker = BinaryHandlerRegistry.GetModuleInvoker(messageId);
                    if (invoker != null)
                    {
                        byte[] bytes = invoker.Invoke(this, payload, _serializer);
                        if (bytes != null && bytes.Length > 0)
                        {
                            BinaryProtocol.WriteFrame(_netStream, messageId, bytes);
                        }
                    }
                    else
                    {
                        // 退回旧的处理器（兼容）
                        IBinaryMessageHandler binHandler = BinaryHandlerRegistry.GetHandler(messageId);
                        if (binHandler != null)
                        {
                            binHandler.Handle(this, messageId, payload);
                        }
                    }

                    TimeSpan idle = DateTime.UtcNow - _lastHeartbeatUtc;
                    if (idle.TotalSeconds > 60)
                    {
                        break;
                    }
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine("客户端错误: " + ex.Message);
            }
            finally
            {
                Close();
            }
        }

        public void Send(string message)
        {
            try { _writer.WriteLine(message); } catch { }
        }

        public void Close()
        {
            try { _reader.Close(); } catch { }
            try { _writer.Close(); } catch { }
            try { _client.Close(); } catch { }
            ConnectionManager.Remove(this);
        }

        public void MarkHeartbeat()
        {
            _lastHeartbeatUtc = DateTime.UtcNow;
        }

        public Stream GetStream()
        {
            return _netStream;
        }

        public IMessageSerializer GetSerializer()
        {
            return _serializer;
        }

        public void SetSerializer(IMessageSerializer serializer)
        {
            if (serializer != null) _serializer = serializer;
        }

        // 统一二进制发送：原样 payload
        public void SendPayload(ushort messageId, byte[] payload)
        {
            try { BinaryProtocol.WriteFrame(_netStream, messageId, payload); } catch { }
        }

        public void SendPayload(MessageId messageId, byte[] payload)
        {
            SendPayload((ushort)messageId, payload);
        }

        // 统一对象发送：按会话序列化器序列化
        public void SendObject(ushort messageId, object response)
        {
            byte[] bytes = _serializer.Serialize<object>(response);
            SendPayload(messageId, bytes);
        }

        public void SendObject(MessageId messageId, object response)
        {
            SendObject((ushort)messageId, response);
        }

        public void SendObject<T>(ushort messageId, T response)
        {
            byte[] bytes = _serializer.Serialize<T>(response);
            SendPayload(messageId, bytes);
        }

        public void SendObject<T>(MessageId messageId, T response)
        {
            SendObject<T>((ushort)messageId, response);
        }
    }
}




