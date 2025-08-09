using System;
using System.Collections;

namespace GameServerApp
{
    /// <summary>
    /// 维护 消息Id -> 请求类型 的映射，来自标注了 MessageContractAttribute 的类型。
    /// </summary>
    public static class MessageContractTypeRegistry
    {
        private static Hashtable _idToReqType = new Hashtable();

        public static void RegisterType(Type t)
        {
            if (t == null) return;
            object[] attrs = t.GetCustomAttributes(typeof(MessageContractAttribute), false);
            if (attrs == null || attrs.Length == 0) return;
            MessageContractAttribute attr = (MessageContractAttribute)attrs[0];
            _idToReqType[attr.MessageId] = t;
        }

        public static void RegisterFromAssembly(Type anyTypeInAssembly)
        {
            if (anyTypeInAssembly == null) return;
            var asm = anyTypeInAssembly.Assembly;
            Type[] types = asm.GetTypes();
            for (int i = 0; i < types.Length; i++)
            {
                RegisterType(types[i]);
            }
        }

        public static Type ResolveRequestType(ushort messageId)
        {
            return (Type)_idToReqType[messageId];
        }
    }
}





