using System;
using System.Collections;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

namespace GameServerApp
{
    /// <summary>
    /// 二进制消息处理器注册表（使用 Hashtable）。
    /// </summary>
    public static class BinaryHandlerRegistry
    {
        private static Hashtable _handlers = new Hashtable(); // 兼容保留，不再使用
        private static Hashtable _modules = new Hashtable(); // messageId -> ModuleInvoker

        static BinaryHandlerRegistry()
        {
        }

        public static void Register(ushort messageId, IBinaryMessageHandler handler)
        {
            _handlers[messageId] = handler;
        }

        public static IBinaryMessageHandler GetHandler(ushort messageId) { return null; }

        // 基于特性的模块注册
        public static void RegisterModule(object moduleInstance)
        {
            if (moduleInstance == null) return;
            Type t = moduleInstance.GetType();
            System.Reflection.MethodInfo[] methods = t.GetMethods(System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.DeclaredOnly);
            for (int i = 0; i < methods.Length; i++)
            {
                System.Reflection.MethodInfo m = methods[i];
                object[] attrs = m.GetCustomAttributes(typeof(MessageHandlerAttribute), false);
                if (attrs != null && attrs.Length > 0)
                {
                    MessageHandlerAttribute attr = (MessageHandlerAttribute)attrs[0];
                    _modules[attr.MessageId] = new ModuleInvoker(attr.MessageId, moduleInstance, m, null, null);
                }
            }

            object[] classAttrs = t.GetCustomAttributes(typeof(MessageHandlerAttribute), false);
            if (classAttrs != null && classAttrs.Length > 0)
            {
                var interfaces = t.GetInterfaces();
                for (int k = 0; k < interfaces.Length; k++)
                {
                    var iface = interfaces[k];
                    if (iface.IsGenericType && iface.GetGenericTypeDefinition().Name.StartsWith("IMessageEndpoint"))
                    {
                        MessageHandlerAttribute attr = (MessageHandlerAttribute)classAttrs[0];
                        Type reqType = iface.GetGenericArguments()[0];
                        Type respType = iface.GetGenericArguments()[1];
                        _modules[attr.MessageId] = new GenericEndpointInvoker(moduleInstance, reqType, respType);
                        break;
                    }
                }
            }
        }

        public static ModuleInvoker GetModuleInvoker(ushort messageId)
        {
            return (ModuleInvoker)_modules[messageId];
        }

        public class ModuleInvoker
        {
            private ushort _messageId;
            private object _target;
            private System.Reflection.MethodInfo _method;
            private Type _reqType;
            private Type _respType;

            public ModuleInvoker(ushort messageId, object target, System.Reflection.MethodInfo method, Type reqType, Type respType)
            {
                _messageId = messageId;
                _target = target;
                _method = method;
                _reqType = reqType;
                _respType = respType;
            }

            public byte[] Invoke(Session session, byte[] payload, IMessageSerializer serializer)
            {
                object reqObj = null;
                try { reqObj = serializer.Deserialize(payload); } catch { reqObj = null; }

                object respObj = null;
                if (_method.IsGenericMethodDefinition)
                {
                    Type inferredReq = MessageContractTypeRegistry.ResolveRequestType(_messageId);
                    System.Reflection.MethodInfo call = _method;
                    if (inferredReq != null)
                    {
                        call = _method.MakeGenericMethod(new Type[] { inferredReq });
                        try { reqObj = Newtonsoft.Json.JsonConvert.DeserializeObject(System.Text.Encoding.UTF8.GetString(payload), inferredReq); } catch { }
                    }
                    respObj = call.Invoke(_target, new object[] { reqObj, session });
                }
                else
                {
                    var ps = _method.GetParameters();
                    if (ps != null && ps.Length >= 2)
                    {
                        Type declaredReqType = ps[0].ParameterType;
                        if (declaredReqType == typeof(object) || declaredReqType == typeof(Newtonsoft.Json.Linq.JObject))
                        {
                            try { reqObj = serializer.Deserialize(payload); } catch { reqObj = null; }
                        }
                        else
                        {
                            object[] cattrs = declaredReqType.GetCustomAttributes(typeof(MessageContractAttribute), false);
                            if (cattrs != null && cattrs.Length > 0)
                            {
                                var ca = (MessageContractAttribute)cattrs[0];
                                if (ca.MessageId != _messageId)
                                {
                                }
                            }
                            try { reqObj = Newtonsoft.Json.JsonConvert.DeserializeObject(System.Text.Encoding.UTF8.GetString(payload), declaredReqType); } catch { reqObj = null; }
                        }
                    }
                    // 调用前做认证检查（若标注了 RequireAuth）
                    var requireAuth = _method.GetCustomAttributes(typeof(RequireAuthAttribute), false);
                    if (requireAuth != null && requireAuth.Length > 0)
                    {
                        // 从 reqObj 提取 token 字段（强类型或 JObject）
                        string token = null;
                        if (reqObj != null)
                        {
                            var prop = reqObj.GetType().GetProperty("token");
                            if (prop != null)
                            {
                                object v = prop.GetValue(reqObj, null);
                                if (v != null) token = v.ToString();
                            }
                            else
                            {
                                var jo = reqObj as JObject;
                                if (jo != null && jo["token"] != null) token = jo["token"].ToString();
                            }
                        }
                        if (string.IsNullOrEmpty(token) || GameServerApp.Handlers.InMemoryAuthStore.GetUserByToken(token) == null)
                        {
                            // 未认证或过期：直接返回错误包
                            var env = ResponseEnvelope.Error(403, "forbidden", 0);
                            return serializer.Serialize(env);
                        }
                        // 可选：刷新 TTL
                        GameServerApp.Handlers.InMemoryAuthStore.RefreshToken(token);
                    }

                    respObj = _method.Invoke(_target, new object[] { reqObj, session });
                }
                if (_method.ReturnType == typeof(void) || respObj == null)
                {
                    return new byte[0];
                }
                return serializer.Serialize(respObj);
            }
        }

        public class GenericEndpointInvoker : ModuleInvoker
        {
            private object _endpoint;
            private Type _reqType;
            private Type _respType;
            private System.Reflection.MethodInfo _handleMethod;

            public GenericEndpointInvoker(object endpoint, Type reqType, Type respType) : base(0, null, null, null, null)
            {
                _endpoint = endpoint;
                _reqType = reqType;
                _respType = respType;
                _handleMethod = endpoint.GetType().GetMethod("Handle", new Type[] { _reqType, typeof(Session) });
            }

            public new byte[] Invoke(Session session, byte[] payload, IMessageSerializer serializer)
            {
                object reqObj = null;
                try
                {
                    reqObj = Newtonsoft.Json.JsonConvert.DeserializeObject(System.Text.Encoding.UTF8.GetString(payload), _reqType);
                }
                catch { }
                object respObj = _handleMethod.Invoke(_endpoint, new object[] { reqObj, session });
                if (respObj == null) return new byte[0];
                return serializer.Serialize(respObj);
            }
        }
    }
}



