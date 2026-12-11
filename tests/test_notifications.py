import contextlib
import importlib
import io
import sys
import types
import unittest
from unittest.mock import Mock, patch


class NotificationTests(unittest.TestCase):
    def setUp(self):
        requests = types.ModuleType("requests")
        requests.RequestException = type("RequestException", (Exception,), {})
        requests.Response = type("Response", (), {})
        self.error = requests.RequestException
        with patch.dict(sys.modules, {"requests": requests, "whois": types.ModuleType("whois")}):
            self.monitor = importlib.import_module("check_domains")

    def test_provider_output(self):
        handlers = (
            ("Telegram", self.monitor.send_telegram_message),
            ("Discord", self.monitor.send_discord_webhook),
            ("Slack", self.monitor.send_slack_webhook),
        )
        with patch.multiple(
            self.monitor,
            TELEGRAM_BOT_TOKEN="test",
            TELEGRAM_CHAT_ID="test",
            DISCORD_WEBHOOK_URL="https://example.test/discord",
            SLACK_WEBHOOK_URL="https://example.test/slack",
        ):
            for name, handler in handlers:
                with self.subTest(provider=name, outcome="failed"):
                    output = io.StringIO()
                    with patch.object(self.monitor, "post_json", side_effect=self.error("connection failed")) as post:
                        with contextlib.redirect_stdout(output):
                            handler("Scheduled expiry test")
                    post.assert_called_once()
                    self.assertEqual(output.getvalue(), f"Failed to send {name} message.\n")
                with self.subTest(provider=name, outcome="sent"):
                    output = io.StringIO()
                    response = Mock()
                    with patch.object(self.monitor, "post_json", return_value=response):
                        with contextlib.redirect_stdout(output):
                            handler("Scheduled expiry test")
                    response.raise_for_status.assert_called_once()
                    self.assertEqual(output.getvalue(), f"{name} message sent successfully.\n")
