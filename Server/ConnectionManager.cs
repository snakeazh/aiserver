using System.Collections;
using GameProtocol; // 添加此 using

namespace GameServerApp
{
    /// <summary>
    /// 全局连接管理：维护在线连接并支持广播。
    /// 使用非泛型集合与简单锁，避免高级特性。
    /// </summary>
    public static class ConnectionManager
    {
        private static readonly ArrayList _clients = new ArrayList();
        private static readonly object _syncRoot = new object();

        public static void Add(Session client)
        {
            lock (_syncRoot)
            {
                _clients.Add(client);
            }
        }

        public static void Remove(Session client)
        {
            lock (_syncRoot)
            {
                _clients.Remove(client);
            }
        }

        public static int Count()
        {
            lock (_syncRoot)
            {
                return _clients.Count;
            }
        }

        public static void Broadcast(string message)
        {
            ArrayList snapshot;
            lock (_syncRoot)
            {
                snapshot = new ArrayList(_clients);
            }

            for (int i = 0; i < snapshot.Count; i++)
            {
                Session client = snapshot[i] as Session;
                if (client != null)
                {
                    client.Send(message);
                }
            }
        }

        public static void BroadcastBinary(ushort messageId, byte[] payload)
        {
            ArrayList snapshot;
            lock (_syncRoot)
            {
                snapshot = new ArrayList(_clients);
            }

            for (int i = 0; i < snapshot.Count; i++)
            {
                Session client = snapshot[i] as Session;
                if (client != null)
                {
                    try
                    {
                        BinaryProtocol.WriteFrame(client.GetStream(), messageId, payload);
                    }
                    catch
                    {
                        // 忽略单个连接写入失败
                    }
                }
            }
        }

        public static void BroadcastObject(ushort messageId, System.Collections.Hashtable obj)
        {
            ArrayList snapshot;
            lock (_syncRoot)
            {
                snapshot = new ArrayList(_clients);
            }

            for (int i = 0; i < snapshot.Count; i++)
            {
                Session client = snapshot[i] as Session;
                if (client != null)
                {
                    try
                    {
                        byte[] payload = client.GetSerializer().Serialize<Hashtable>(obj);
                        BinaryProtocol.WriteFrame(client.GetStream(), messageId, payload);
                    }
                    catch
                    {
                        // 忽略单个连接写入失败
                    }
                }
            }
        }
    }
}




