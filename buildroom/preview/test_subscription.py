"""Offline regression checks. No sign-in, model requests, or customer data."""
import io
import time
import unittest
from unittest.mock import Mock, patch
from zipfile import ZipFile

import library
import subscription as sub


class PreviewTests(unittest.TestCase):
    def test_complete_skill_packages(self):
        self.assertEqual(50, len(library.TOOLS))
        with ZipFile(io.BytesIO(library.workspace_zip())) as z:
            for name in z.namelist():
                self.assertTrue(name.startswith("Build-Room-Private/"))
                self.assertNotIn("..", name.split("/"))
                self.assertNotIn("/.env", name)
                self.assertNotIn("/connector/", name)
            for slug, folder in library.FOLDERS.items():
                skill = (folder / "SKILL.md").read_bytes()
                self.assertIn(skill.decode(), library.instructions(slug))
                for root in (".agents", ".claude"):
                    path = f"Build-Room-Private/{root}/skills/{folder.name}/SKILL.md"
                    self.assertEqual(z.read(path), skill)

    def test_login_checks_provider_and_account(self):
        c = Mock()
        response = dict(type="chatgptDeviceCode", userCode="FAKE-ONLY", loginId="one",
                        verificationUrl="https://auth.openai.com/codex/device")
        c.rpc.return_value = response
        c.event.return_value = dict(method="account/login/completed", params=dict(success=True,loginId="one"))
        c.account.return_value = {"type":"chatgpt"}
        update = Mock()
        sub.Client.login(c, update)
        c.rpc.assert_called_once_with("account/login/start", {"type":"chatgptDeviceCode"})
        update.assert_called_once_with(state="waiting", url=response["verificationUrl"], code="FAKE-ONLY")
        c.account.return_value = {"type":"apiKey"}
        with self.assertRaises(sub.Problem):
            sub.Client.login(c, Mock())
        response["verificationUrl"] = "https://auth.openai.com.example.org/device"
        with self.assertRaises(sub.Problem):
            sub.Client.login(c, Mock())

    def test_no_api_key_fallback(self):
        c = Mock()
        for account in (None, {"type":"apiKey"}, {"type":"unknown"}):
            c.account.return_value = account
            with self.assertRaises(sub.Problem):
                sub.Client.turn(c, "os", None, "fixture")
        c.rpc.assert_not_called()

    def test_turn_and_followup(self):
        c = Mock(cwd="/empty")
        c.account.return_value = {"type":"chatgpt"}
        c.rpc.side_effect = [{"thread":{"id":"room"}},{"turn":{"id":"a"}},{"turn":{"id":"b"}}]
        def done(turn):
            return dict(method="turn/completed",params=dict(threadId="room",turn=dict(
                id=turn,status="completed",items=[dict(type="agentMessage",id="end",text="done")])))
        c.event.side_effect = [dict(method="item/completed",params=dict(
            threadId="room",turnId="a",item=dict(id="note",type="agentMessage",text="ignore",phase="commentary"))),
            done("a"), done("b")]
        self.assertEqual(sub.Client.turn(c,"os",None,"hello"),("room","done"))
        self.assertEqual(sub.Client.turn(c,"os","room","next"),("room","done"))
        first,second,third = [call.args for call in c.rpc.call_args_list]
        self.assertEqual(first[0], "thread/start")
        self.assertTrue(first[1]["ephemeral"])
        self.assertEqual(first[1]["sandbox"], "read-only")
        self.assertEqual(first[1]["approvalPolicy"], "never")
        self.assertEqual(first[1]["baseInstructions"], library.instructions("os"))
        self.assertEqual(second[0], "turn/start")
        self.assertEqual(third[1]["threadId"], "room")
        self.assertEqual(third[1]["input"][0]["text"], "next")

    @patch.dict(sub.sessions, clear=True)
    @patch.object(sub.Session, "start", lambda *args: None)
    def test_separate_sessions_and_expiry(self):
        a,b = [sub.request({"action":"connect"})["session"] for _ in range(2)]
        self.assertNotEqual(a,b)
        def send(key,slug="os"):
            return sub.request(dict(action="send",session=key,prompt="fixture",slug=slug))
        with self.assertRaises(sub.Problem):
            send(a)
        sub.sessions[a].set(state="ready")
        with self.assertRaises(sub.Problem):
            send(a,"../connector")
        self.assertEqual(send(a)["state"],"thinking")
        with self.assertRaises(sub.Problem):
            send(a)
        self.assertEqual(sub.request(dict(action="status",session=b)), {"state":"connecting"})
        client = sub.sessions[a].client = Mock()
        sub.sessions[a].used = time.monotonic()-sub.IDLE-1
        sub.prune()
        client.close.assert_called_once()
        self.assertEqual(sub.request(dict(action="status",session=a)),{"state":"closed"})
        self.assertEqual(sub.request(dict(action="disconnect",session=b)),{"state":"closed"})
        self.assertFalse(sub.sessions)


if __name__ == "__main__":
    unittest.main()
