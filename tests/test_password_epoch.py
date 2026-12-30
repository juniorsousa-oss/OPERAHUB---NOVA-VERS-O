import unittest
from unittest.mock import patch
import app as opera

HOST = {"Host": "setta.operahub.nexonlabs.com.br"}

class PasswordEpochTests(unittest.TestCase):
    def setUp(self):
        self.app = opera.app
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()
        self.org = {"id": 1, "slug": "setta", "name": "Setta", "mode": "client"}
        self.fixture = {"id": "fake-user", "username": "example", "full_name": "Example",
                        "role": "admin", "organization_id": 1, "organization_slug":"setta",
                        "organization_name": "Setta", "organization_mode":"client", "session_epoch":1}
    def seed(self, epoch=None):
        with self.client.session_transaction(headers=HOST) as session:
            session.update(user_id="fake-user", organization_slug="setta", user_role="admin")
            if epoch is not None:
                session["session_epoch"] = epoch
    def test_old_signed_cookie_rejected_after_rotation(self):
        self.seed()
        with patch.object(opera,"current_organization",return_value=self.org), patch.object(opera,"sb_rpc",return_value=1) as rpc:
            response=self.client.get("/configuracoes", headers=HOST)
            self.assertEqual(response.status_code,302)
            self.assertIn("/login", response.headers["Location"])
            rpc.assert_called_once_with("operahub_session_epoch_v1",{"p_user_id":"fake-user","p_organization_slug":"setta"})
        with self.client.session_transaction(headers=HOST) as session:
            self.assertNotIn("user_id",session)
    def test_failure_never_grants_access(self):
        self.seed(1)
        with patch.object(opera,"current_organization",return_value=self.org), patch.object(opera,"sb_rpc",side_effect=RuntimeError("offline")):
            self.assertEqual(self.client.get("/configuracoes", headers=HOST).status_code,503)
    def test_setta_login_uses_atomic_epoch(self):
        with patch.object(opera,"current_organization",return_value=self.org), patch.object(opera,"sb_rpc",return_value=[self.fixture]) as rpc:
            response=self.client.post("/login",headers=HOST,data={"login":"example","password":"fake-secret"})
            self.assertEqual(response.status_code,302)
            rpc.assert_called_once_with("operahub_auth_user_v4", {"p_organization_slug":"setta","p_login":"example","p_password":"fake-secret"})
        with self.client.session_transaction(headers=HOST) as session:
            self.assertEqual(session["session_epoch"],1)
            self.assertNotIn("password",session)

if __name__=="__main__":
    unittest.main()
