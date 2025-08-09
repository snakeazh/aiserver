using System;

namespace GameServerApp.Handlers
{
    public static class InMemoryAuthStore
    {
        private static System.Collections.Hashtable _userPass = new System.Collections.Hashtable();
        private static System.Collections.Hashtable _tokenToUser = new System.Collections.Hashtable();
        private static System.Collections.Hashtable _tokenExpiry = new System.Collections.Hashtable();
        private static object _sync = new object();
        public static int TokenTtlSeconds = 3600; // 1 小时

        static InMemoryAuthStore()
        {
            _userPass["admin"] = "123456";
        }

        public static string TryLogin(string user, string pass)
        {
            lock (_sync)
            {
                string p = (string)_userPass[user];
                if (p != null && p == pass)
                {
                    string token = Guid.NewGuid().ToString("N");
                    _tokenToUser[token] = user;
                    _tokenExpiry[token] = DateTime.UtcNow.AddSeconds(TokenTtlSeconds);
                    return token;
                }
                return null;
            }
        }

        public static string GetUserByToken(string token)
        {
            lock (_sync)
            {
                DateTime? exp = _tokenExpiry[token] as DateTime?;
                if (exp.HasValue)
                {
                    if (DateTime.UtcNow > exp.Value)
                    {
                        _tokenToUser.Remove(token);
                        _tokenExpiry.Remove(token);
                        return null;
                    }
                }
                return (string)_tokenToUser[token];
            }
        }

        public static bool RefreshToken(string token)
        {
            lock (_sync)
            {
                if (_tokenToUser[token] == null) return false;
                _tokenExpiry[token] = DateTime.UtcNow.AddSeconds(TokenTtlSeconds);
                return true;
            }
        }
    }

    public class AuthModule
    {
        [MessageHandler(MessageId.Login)]
        public ResponseEnvelope Login(LoginReq req, Session session)
        {
            int reqId = req != null ? req.reqId : 0;
            if (req == null || string.IsNullOrEmpty(req.user) || string.IsNullOrEmpty(req.pass))
            {
                return ResponseEnvelope.Error(400, "bad request", reqId);
            }
            string token = InMemoryAuthStore.TryLogin(req.user, req.pass);
            if (token == null)
            {
                return ResponseEnvelope.Error(401, "invalid credentials", reqId);
            }
            LoginResp resp = new LoginResp();
            resp.reqId = reqId;
            resp.user = req.user;
            resp.token = token;
            return ResponseEnvelope.Ok(resp, reqId);
        }
    }
}


