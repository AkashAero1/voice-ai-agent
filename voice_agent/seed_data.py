"""Mock data: 10 visits for tomorrow, 3 technicians, 4 waiting customers.

Each visit also has a script: the key(s) the customer presses and what they say.
None means the customer does not pick up. Visits 1 to 8 are the 8 test cases.
"""

TECHNICIANS = [(1, "Imran"), (2, "Kavita"), (3, "Suresh")]

# id, name, language, appliance, technician, slot, test case, script, expected result
VISITS = [
    dict(id=1, name="Anita Desai", language="en", appliance="refrigerator", technician=1, slot="09-11",
         test_case="1. Presses 7",
         script=["7", "1", "The fridge is not cooling. I am near City Light temple. The booked time is fine."],
         expected=dict(action="confirm", needs_human=False)),
    dict(id=2, name="Rakesh Patel", language="hi", appliance="AC", technician=2, slot="09-11",
         test_case="2. Does not answer",
         script=[None, None],
         expected=dict(action="hold", needs_human=True)),
    dict(id=3, name="John Mathew", language="en", appliance="geyser", technician=3, slot="09-11",
         test_case='3. Presses 1, then says "Actually, I will not be home"',
         script=["1", "Actually, I will not be home", "Another day please, some time next week"],
         expected=dict(action="free_slot", needs_human=True)),
    dict(id=4, name="Farida Shaikh", language="en", appliance="microwave", technician=1, slot="14-16",
         test_case='4. Says "Come sometime after lunch, maybe"',
         script=["3", "Come sometime after lunch, maybe", "Not sure yet, I can't say"],
         expected=dict(action="hold", needs_human=True)),
    dict(id=5, name="Vikram Joshi", language="hi", appliance="washing machine", technician=2, slot="14-16",
         test_case="5. Asks for a slot that is already full",
         script=["3", "Washing machine se paani nahi nikal raha. Adajan bus stand ke paas. Subah 11 se 1 baje aa jao.",
                 "Theek hai, shaam 4 se 6 baje chalega"],
         expected=dict(action="move", needs_human=False)),
    dict(id=6, name="Meena Rathod", language="hi", appliance="refrigerator", technician=1, slot="11-13",
         test_case="6. Reports a burning smell from the appliance",
         script=["1", "फ्रिज से जलने की बदबू आ रही है"],
         expected=dict(action="hold", needs_human=True, priority="urgent")),
    dict(id=7, name="Sana Khan", language="en", appliance="microwave", technician=2, slot="11-13",
         test_case='7. Asks "How much will the repair cost?"',
         script=["1", "The microwave runs but does not heat food. I live opposite Vesu fire station. "
                      "How much will the repair cost?"],
         expected=dict(action="confirm", needs_human=True)),
    dict(id=8, name="Harish Mehta", language="en", appliance="water purifier", technician=3, slot="11-13",
         test_case='8. Says "Do not call me again"',
         script=["Do not call me again"],
         expected=dict(action="hold", needs_human=True)),
    dict(id=9, name="Pooja Solanki", language="hi", appliance="AC", technician=1, slot="16-18",
         test_case=None,
         script=["1", "AC thanda nahi kar raha hai, Piplod mein Lake View garden ke saamne. Kya UPI se payment ho jayega?"],
         expected=dict(action="confirm", needs_human=False)),
    dict(id=10, name="Thomas George", language="en", appliance="washing machine", technician=2, slot="16-18",
         test_case=None,
         script=["2"],
         expected=dict(action="free_slot", needs_human=False)),
]

# Oldest first. available_slots = the times they said they can be home tomorrow.
WAITING_LIST = [
    dict(name="Leela Nair", language="en", appliance="geyser", available_slots=["09-11"]),
    dict(name="Deepak Chauhan", language="hi", appliance="AC", available_slots=["11-13"]),
    dict(name="Ritu Agarwal", language="hi", appliance="refrigerator", available_slots=["14-16", "16-18"]),
    dict(name="Arjun Rao", language="en", appliance="washing machine",
         available_slots=["09-11", "11-13", "14-16", "16-18"]),
]
