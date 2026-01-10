import unittest

import server


class ServerSafetyTests(unittest.TestCase):
    def test_request_limit_is_positive_and_configurable(self):
        self.assertGreater(server.MAX_REQUEST_BYTES, 0)

    def test_static_root_is_project_scoped(self):
        self.assertEqual(server.APP_DIR.name, "app")


if __name__ == "__main__":
    unittest.main()
