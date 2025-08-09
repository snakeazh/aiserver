using System;

namespace GameServerApp
{
    [AttributeUsage(AttributeTargets.Method | AttributeTargets.Class, AllowMultiple = false, Inherited = false)]
    public sealed class MessageHandlerAttribute : Attribute
    {
        public ushort MessageId { get; private set; }

        public MessageHandlerAttribute(MessageId id)
        {
            MessageId = (ushort)id;
        }

        public MessageHandlerAttribute(ushort id)
        {
            MessageId = id;
        }
    }
}


