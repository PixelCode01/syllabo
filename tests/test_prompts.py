import io
import unittest
from unittest import mock

from rich.console import Console

import main


class AskIntTest(unittest.TestCase):
    def test_asks_again_until_it_gets_a_whole_number(self):
        app = main.SyllaboMain.__new__(main.SyllaboMain)
        app.console = Console(file=io.StringIO())
        with mock.patch.object(main.Prompt, "ask", side_effect=["abc", "0", "-3", " 12 "]) as ask:
            self.assertEqual(app._ask_int("Minutes", 25), 12)
        self.assertEqual(ask.call_count, 4)


if __name__ == "__main__":
    unittest.main()
