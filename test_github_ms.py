import unittest
from unittest.mock import Mock, patch
from github_ms import GitHub, browse, manage

REPO = dict(id=1, full_name="me/demo", private=True, visibility="private",
            archived=False, html_url="https://github.com/me/demo")


@patch("builtins.print")
class Tests(unittest.TestCase):
    def test_changes(self, output):
        for action, extra, body in [
            ("archive", ["y"], {"archived": True}),
            ("unarchive", ["y"], {"archived": False}),
            ("rename", ["new", "y"], {"name": "new"}),
            ("public", ["PUBLIC me/demo"], {"private": False}),
            ("private", ["y"], {"private": True}),
            ("delete", ["DELETE me/demo"], None)
        ]:
            with self.subTest(action=action), patch("builtins.input", side_effect=[action]+extra):
                repo = dict(REPO, archived=action == "unarchive", private=action != "private",
                            visibility="public" if action == "private" else "private")
                api = Mock()
                api.request.return_value = repo
                self.assertTrue(manage(api, repo))
                api.request.assert_called_with("/repos/me/demo", "DELETE" if body is None else "PATCH", body)

    def test_cancel(self, output):
        api = Mock()
        for action in ["delete", "public", "archive", "rename"]:
            with patch("builtins.input", side_effect=[action, ""]):
                self.assertFalse(manage(api, REPO))
        api.request.assert_not_called()

    def test_replaced(self, output):
        api = Mock()
        api.request.return_value = dict(REPO, id=2)
        with patch("builtins.input", side_effect=["delete", "DELETE me/demo"]), self.assertRaises(RuntimeError):
            manage(api, REPO)
        api.request.assert_called_once_with("/repos/me/demo")

    def test_browse(self, output):
        api = GitHub("fake")
        api.request = Mock(side_effect=[[REPO]*100, [dict(REPO, full_name="me/unique")]])
        with patch("builtins.input", side_effect=["n", "/unique", "1", "back", "q"]):
            browse(api)
        self.assertIn("page=2", api.request.call_args.args[0])
        self.assertTrue(any("me/unique · private" in str(c) for c in output.call_args_list))
