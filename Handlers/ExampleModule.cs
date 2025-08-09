using System;

namespace GameServerApp.Handlers
{
    public class ExampleModule
    {
        [MessageHandler(MessageId.Echo)]
        public ResponseEnvelope Echo(EchoReq req, Session session)
        {
            int reqId = req != null ? req.reqId : 0;
            EchoResp payload = new EchoResp();
            payload.reqId = reqId;
            payload.text = req != null ? req.text : string.Empty;
            return ResponseEnvelope.Ok(payload, reqId);
        }
    }
}




