using System;

namespace GameServerApp
{
    [AttributeUsage(AttributeTargets.Class, AllowMultiple = false, Inherited = false)]
    public sealed class MessageContractAttribute : Attribute
    {
        public ushort MessageId { get; private set; }

        public MessageContractAttribute(MessageId id)
        {
            MessageId = (ushort)id;
        }

        public MessageContractAttribute(ushort id)
        {
            MessageId = id;
        }
    }
}





