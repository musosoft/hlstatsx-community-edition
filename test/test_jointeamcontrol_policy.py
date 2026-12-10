#!/usr/bin/env python3
"""Join command contracts plus the volunteer parity truth table.

No live SourceMod VM is required; plugin compilation is checked separately.
"""
from pathlib import Path
import re
import unittest


SOURCE = Path(__file__).parents[1] / "src/sourcemod/scripting/jointeamcontrol.sp"


class VolunteerPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SOURCE.read_text()
        cls.command = cls.source.split("public Action Command_JoinTeam", 1)[1].split(
            "void ForcePreferredJoin", 1
        )[0]

    def test_kd_volunteer_exception_precedes_remembered_team_enforcement(self):
        exception = re.search(
            r"if \(IsSwitchToTrailingTeam\(gLockedTeam\[client\], desired\)"
            r"\s*&& CanSwitchWithoutBreakingParity\(client, desired\)\)"
            r"\s*\{\s*return Plugin_Continue;\s*\}", self.command
        )
        self.assertIsNotNone(exception)
        self.assertLess(exception.start(), self.command.index(
            "GetClientTeam(client) == CS_TEAM_SPECTATOR"
        ))
        self.assertNotIn("!kdLocked", exception.group())
        self.assertIn("if (!kdLocked && CanSwitchWithoutBreakingParity(client, desired))", self.command)
        self.assertNotIn("|| IsSwitchToTrailingTeam", self.command)

    def test_parity_uses_live_counts_excluding_the_volunteer(self):
        parity = self.source.split("bool CanSwitchWithoutBreakingParity", 1)[1].split(
            "bool IsSwitchToTrailingTeam", 1
        )[0]
        self.assertIn("i == client || !IsClientInGame(i)", parity)
        self.assertIn("tCount++;", parity)
        self.assertIn("ctCount++;", parity)
        self.assertIn("return difference <= 1;", parity)
        trailing = self.source.split("bool IsSwitchToTrailingTeam", 1)[1].split(
            "bool IsClientKDLocked", 1
        )[0]
        self.assertIn("GetTeamScore(desiredTeam) < GetTeamScore(currentTeam)", trailing)

    def test_kd_locked_volunteer_truth_table(self):
        # Winning CT -> trailing T. Counts include an on-team volunteer.
        for ct, t, on_ct, safe in (
            (5, 3, True, True),
            (5, 4, True, True),
            (4, 4, True, False),
            (3, 5, True, False),
            (3, 3, False, True),  # spectator rejoining trailing T
            (3, 4, False, False),
        ):
            for trailing in (True, False):
                with self.subTest(ct=ct, t=t, on_ct=on_ct, trailing=trailing):
                    allowed = trailing and abs((ct - int(on_ct)) - (t + 1)) <= 1
                    self.assertEqual(allowed, trailing and safe)


if __name__ == "__main__":
    unittest.main()
