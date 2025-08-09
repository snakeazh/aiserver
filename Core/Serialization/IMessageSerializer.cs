using System;
using System.Collections;
using Newtonsoft.Json.Linq;

namespace GameServerApp
{
    public interface IMessageSerializer
    {
        string Name();
        JObject Deserialize(byte[] bytes);
        byte[] Serialize<T>(T obj);
        T Deserialize<T>(byte[] bytes);
    }
}




