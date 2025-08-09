namespace GameServerApp
{
    [MessageContract(MessageId.Login)]
    public class LoginReq { public int reqId { get; set; } public string user { get; set; } public string pass { get; set; } }

    [MessageContract(MessageId.Login)]
    public class LoginResp { public int reqId { get; set; } public string token { get; set; } public string user { get; set; } }
}




