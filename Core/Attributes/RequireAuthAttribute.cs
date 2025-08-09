using System;

namespace GameServerApp
{
    [AttributeUsage(AttributeTargets.Method, AllowMultiple = false, Inherited = false)]
    public sealed class RequireAuthAttribute : Attribute
    {
    }
}




