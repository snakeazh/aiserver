namespace GameServerApp
{
    // 使用 ushort 对应现有二进制协议 messageId 宽度
    public enum MessageId : ushort
    {
        Ping = 1,
        Echo = 2,
        Who = 3,
        Broadcast = 4,
        Quit = 5,
        Login = 6
    }
}


