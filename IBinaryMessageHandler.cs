using System;

namespace GameServerApp
{
    /// <summary>
    /// 二进制消息处理接口：处理 (messageId, payload) 形式的消息。
    /// </summary>
    public interface IBinaryMessageHandler
    {
        void Handle(Session client, ushort messageId, byte[] payload);
    }
}


