import asyncio
import json
import os
import unittest
from unittest.mock import patch

from fairvenue_schema6 import AgentError, HttpTransport, transport


class ContextHttpTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_worker_classifies_context_only_and_discards_remote_text(self):
        async def handler(reader, writer):
            headers = await reader.readuntil(b"\r\n\r\n")
            self.assertNotIn(b"Proxy-Authorization", headers)
            body = json.dumps({"error": _message + " PRIVATE-ECHO"}).encode()
            writer.write(
                f"HTTP/1.1 {status} refused\r\nContent-Type: application/json\r\n"
                f"Content-Length: {len(body)}\r\n\r\n".encode()
                + body
            )
            await writer.drain()
            writer.close()

        async with await asyncio.start_server(handler, "127.0.0.1", 0) as server:
            port = server.sockets[0].getsockname()[1]
            http = HttpTransport(f"http://127.0.0.1:{port}")
            for status, _message, code in (
                (400, "Wrong agent context domain.", "context_wrong_domain"),
                (400, "Invalid request", "context_bad_request"),
                (401, "Invalid agent key or signature.", "context_bad_signature"),
                (401, "No active delegation for this signing key", "context_no_delegation"),
                (401, "Other", "context_unauthorized"),
                (429, "", "context_rate_limit"),
                (503, "", "context_service"),
                (302, "", "context_http_error"),
            ):
                with self.subTest(status=status, code=code), self.assertRaises(AgentError) as err:
                    await http.post("/v1/agent/context", b"{}", 5)
                self.assertEqual(err.exception.code, code)
                self.assertNotIn("PRIVATE-ECHO", str(err.exception))
            status = 400
            with self.assertRaises(AgentError) as err:
                await http.post("/v1/agent/admit", b"{}", 5)
            self.assertEqual(err.exception.code, "unavailable")

    async def test_bad_proxy_rejected_before_io(self):
        with patch.dict(os.environ, {"FAIRVENUE_HTTPS_PROXY": "http://secret@proxy:3128"}):
            with self.assertRaises(AgentError) as err:
                await HttpTransport("https://example.test").post("/v1/agent/context", b"{}", 5)
        self.assertEqual(err.exception.code, "invalid_proxy")
        self.assertNotIn("secret", str(err.exception))

    def test_explicit_proxy_tunnels_to_original_host(self):
        with patch("http.client.HTTPSConnection") as ctor:
            conn = ctor.return_value
            reply = conn.getresponse.return_value
            reply.status = 200
            reply.getheader.return_value = "application/json"
            reply.read1.side_effect = [b"{}", b""]
            self.assertEqual(
                transport._http(
                    "https://example.test", "/v1/agent/context", b"{}", 2, "http://proxy.test:3128"
                ),
                (0, b"{}"),
            )
            self.assertEqual(ctor.call_args.args, ("proxy.test", 3128))
            self.assertTrue(ctor.call_args.kwargs["context"].check_hostname)
            conn.set_tunnel.assert_called_once_with("example.test", 443)
