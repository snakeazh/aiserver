namespace GameServerApp
{
    [MessageContract(MessageId.Echo)]
    public class EchoReq
    {
        public int reqId { get; set; }
        public string text { get; set; }
    }

    [MessageContract(MessageId.Echo)]
    public class EchoResp
    {
        public int reqId { get; set; }
        public string text { get; set; }
    }
}




