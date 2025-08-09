namespace GameServerApp
{
    public class ResponseEnvelope
    {
        public int code { get; set; }
        public string msg { get; set; }
        public object data { get; set; }
        public int reqId { get; set; }

        public static ResponseEnvelope Ok(object data, int reqId)
        {
            return new ResponseEnvelope { code = 0, msg = "OK", data = data, reqId = reqId };
        }

        public static ResponseEnvelope Error(int code, string msg, int reqId, object data = null)
        {
            return new ResponseEnvelope { code = code, msg = msg, data = data, reqId = reqId };
        }
    }
}





