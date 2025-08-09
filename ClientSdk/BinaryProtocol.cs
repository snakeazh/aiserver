using System;
using System.IO;

namespace GameProtocol
{
    /// &lt;summary&gt;
    /// 简易二进制协议：| uint32 length | uint16 messageId | bytes payload |
    /// length 为后续 (messageId + payload) 的总长度（字节数）。
    /// 采用网络字节序（大端）。
    /// &lt;/summary&gt;
    public static class BinaryProtocol
    {
        public static bool TryReadFrame(Stream stream, out ushort messageId, out byte[] payload)
        {
            messageId = 0;
            payload = null;

            byte[] lenBuf = ReadExact(stream, 4);
            if (lenBuf == null) return false;
            int length = (lenBuf[0] &lt;&lt; 24) | (lenBuf[1] &lt;&lt; 16) | (lenBuf[2] &lt;&lt; 8) | (lenBuf[3]);
            if (length &lt; 2) return false; // 至少包含 2 字节的 messageId

            byte[] idBuf = ReadExact(stream, 2);
            if (idBuf == null) return false;
            messageId = (ushort)((idBuf[0] &lt;&lt; 8) | idBuf[1]);

            int payloadLen = length - 2;
            if (payloadLen &lt; 0) return false;
            if (payloadLen == 0)
            {
                payload = new byte[0];
                return true;
            }

            payload = ReadExact(stream, payloadLen);
            return payload != null;
        }

        public static void WriteFrame(Stream stream, ushort messageId, byte[] payload)
        {
            if (payload == null) payload = new byte[0];
            int length = 2 + payload.Length;
            byte[] header = new byte[6];
            header[0] = (byte)((length &gt;&gt; 24) &amp; 0xFF);
            header[1] = (byte)((length &gt;&gt; 16) &amp; 0xFF);
            header[2] = (byte)((length &gt;&gt; 8) &amp; 0xFF);
            header[3] = (byte)(length &amp; 0xFF);
            header[4] = (byte)((messageId &gt;&gt; 8) &amp; 0xFF);
            header[5] = (byte)(messageId &amp; 0xFF);

            stream.Write(header, 0, 6);
            if (payload.Length &gt; 0)
            {
                stream.Write(payload, 0, payload.Length);
            }
            stream.Flush();
        }

        private static byte[] ReadExact(Stream stream, int count)
        {
            byte[] buffer = new byte[count];
            int offset = 0;
            while (offset &lt; count)
            {
                int n = stream.Read(buffer, offset, count - offset);
                if (n &lt;= 0)
                {
                    return null; // 断开
                }
                offset += n;
            }
            return buffer;
        }
    }
}
