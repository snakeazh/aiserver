using System;

namespace GameServerApp
{
    /// <summary>
    /// 泛型端点接口：强类型请求/响应。
    /// </summary>
    public interface IMessageEndpoint<TRequest, TResponse>
    {
        TResponse Handle(TRequest request, Session session);
    }
}


