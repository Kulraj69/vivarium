import io, os, json, unittest
from unittest.mock import patch
from server import decision

class Decisions(unittest.TestCase):
    @patch.dict(os.environ, {"VIVARIUM_API_URL":"https://example.invalid/v1/chat/completions", "VIVARIUM_API_KEY":"mock"})
    def test_providers(self):
        for provider in ("ollama","api"):
            for action in ("farm","invalid"):
                local=provider=="ollama"
                def send(req,timeout):
                    self.assertEqual(req.get_header("Authorization"),None if local else "Bearer mock")
                    request=json.loads(req.data)
                    self.assertIn("apples",request["messages"][1]["content"])
                    self.assertEqual("format" in request,local)
                    msg={"content":json.dumps({"action":action,"reason":"We need food."})}
                    data={"message":msg} if local else {"choices":[{"message":msg}]}
                    return io.BytesIO(json.dumps(data).encode())
                args={"state":{"actions":["farm","eat"],"recent":["picked apples"]},"type":provider,"model":"model:8b"}
                if action=="invalid":
                    self.assertRaises(ValueError,decision,args,send)
                else:
                    self.assertEqual(decision(args,send)["action"],action)
if __name__=="__main__":
    unittest.main()
