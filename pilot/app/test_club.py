import unittest
from datetime import date

import club

MONDAY, SUNDAY = date(2027, 3, 1), date(2027, 3, 7)


def sample():
    return {"closed": ["Sunday"], "members": ["Ana"], "tools": ["saw", "drill"], "loans": {}}


class ClubTest(unittest.TestCase):
    def test_lend_and_return(self):
        data = sample()
        self.assertIn("2027-03-15", club.lend(data, "Ana", "saw", MONDAY))
        self.assertIn("returned by Ana", club.give_back(data, "saw", MONDAY))
        self.assertEqual(data["loans"], {})

    def test_a_tool_is_lent_once(self):
        data = sample()
        club.lend(data, "Ana", "saw", MONDAY)
        with self.assertRaises(club.Refused):
            club.lend(data, "Ana", "saw", MONDAY)

    def test_renew(self):
        data = sample()
        club.lend(data, "Ana", "saw", MONDAY)
        club.renew(data, "saw", date(2027, 3, 10))
        self.assertEqual(data["loans"]["saw"]["due"], "2027-03-24")

    def test_closed_on_sundays(self):
        with self.assertRaises(club.Refused):
            club.lend(sample(), "Ana", "saw", SUNDAY)


if __name__ == "__main__":
    unittest.main()
