using System.Collections;

namespace GameServerApp
{
    public static class SerializerRegistry
    {
        private static Hashtable _serializers = new Hashtable();
        private static IMessageSerializer _default;

        static SerializerRegistry()
        {
            Register(new JsonMessageSerializer());
            _default = Get("json");
        }

        public static void Register(IMessageSerializer serializer)
        {
            if (serializer == null) return;
            _serializers[serializer.Name()] = serializer;
        }

        public static IMessageSerializer Get(string name)
        {
            return (IMessageSerializer)_serializers[name];
        }

        public static IMessageSerializer Default()
        {
            return _default;
        }
    }
}




