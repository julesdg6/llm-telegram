import json
import unittest

from aiohttp import web
from func import interactions


class ApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.requests = []

        async def models(request):
            self.requests.append((request.path, request.headers.get("Authorization")))
            return web.json_response({"data": [{"id": "local-model"}]})

        async def chat(request):
            self.requests.append((request.path, request.headers.get("Authorization"), await request.json()))
            response = web.StreamResponse(headers={"Content-Type": "text/event-stream"})
            await response.prepare(request)
            for index, part in enumerate((
                {"choices": [{"delta": {"content": "Hello"}}]},
                {"choices": [{"delta": {"content": " world"}}]},
            )):
                separator = " " if index else ""
                await response.write(f"data:{separator}{json.dumps(part)}\n\n".encode())
            await response.write(b"data: [DONE]\n\n")
            await response.write_eof()
            return response

        self.app = web.Application()
        self.app.router.add_get("/v1/models", models)
        self.app.router.add_post("/v1/chat/completions", chat)
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()
        self.site = web.TCPSite(self.runner, "127.0.0.1", 0)
        await self.site.start()
        self.old_url, self.old_key = interactions.api_base_url, interactions.api_key
        port = self.site._server.sockets[0].getsockname()[1]
        interactions.api_base_url = f"http://127.0.0.1:{port}/v1"
        interactions.api_key = "test-key"

    async def asyncTearDown(self):
        interactions.api_base_url, interactions.api_key = self.old_url, self.old_key
        await self.runner.cleanup()

    async def test_models_and_streaming_chat_with_image(self):
        self.assertEqual(await interactions.model_list(), ["local-model"])
        messages = [
            {"role": "user", "content": "Earlier", "images": []},
            {"role": "user", "content": "What is this?", "images": ["aGVsbG8="]},
        ]
        chunks = [part async for part in interactions.generate({"messages": messages}, "local-model")]
        self.assertEqual("".join(chunks), "Hello world")
        self.assertEqual(self.requests[0], ("/v1/models", "Bearer test-key"))
        path, authorization, body = self.requests[1]
        self.assertEqual(path, "/v1/chat/completions")
        self.assertEqual(authorization, "Bearer test-key")
        self.assertEqual(body["model"], "local-model")
        self.assertTrue(body["stream"])
        self.assertEqual(body["messages"][0]["content"], "Earlier")
        self.assertEqual(body["messages"][1]["content"][0], {"type": "text", "text": "What is this?"})
        self.assertEqual(
            body["messages"][1]["content"][1],
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,aGVsbG8="}},
        )


if __name__ == "__main__":
    unittest.main()
