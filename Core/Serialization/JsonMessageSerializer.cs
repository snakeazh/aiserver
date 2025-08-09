using System;
using System.Collections;
using System.Text;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

namespace GameServerApp
{
    public class JsonMessageSerializer : IMessageSerializer
    {
        public string Name() { return "json"; }

        public JObject Deserialize(byte[] bytes)
        {
            if (bytes == null || bytes.Length == 0) return new JObject();
            string json = Encoding.UTF8.GetString(bytes);
            try { return JObject.Parse(json); }
            catch { return new JObject(); }
        }

        public byte[] Serialize<T>(T obj)
        {
            string json = JsonConvert.SerializeObject(obj, Formatting.None);
            return Encoding.UTF8.GetBytes(json);
        }

        public T Deserialize<T>(byte[] bytes)
        {
            if (bytes == null || bytes.Length == 0) return default(T);
            string json = Encoding.UTF8.GetString(bytes);
            try { return JsonConvert.DeserializeObject<T>(json); }
            catch { return default(T); }
        }
    }
}




