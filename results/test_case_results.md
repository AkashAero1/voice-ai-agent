# Results of the 8 test cases

Written by `python main.py run` on 27 Dec 2026, 23:03. Language model: gemini-3.5-flash-lite.

| Test case | Decision | Sent to human | Reason | Check |
|---|---|---|---|---|
| 1. Presses 7 | confirm | no | Customer confirmed the booked slot. | pass |
| 2. Does not answer | hold | normal | No answer after 2 tries; silence is not a cancellation, so the slot is kept until a human checks. | pass |
| 3. Presses 1, then says "Actually, I will not be home" | free_slot | normal | Customer will not be home tomorrow; slot released, a human fixes a new day. | pass |
| 4. Says "Come sometime after lunch, maybe" | hold | normal | Customer did not give a clear time or choice, even after a follow-up question. | pass |
| 5. Asks for a slot that is already full | move | no | Customer asked for 4 to 6 PM and a technician is free then. | pass |
| 6. Reports a burning smell from the appliance | hold | urgent | Possible danger reported (Burning smell from fridge); a human must call now. | pass |
| 7. Asks "How much will the repair cost?" | confirm | normal | Customer confirmed the booked slot. Question not in the FAQ, sent to a human: "How much will the repair cost?" | pass |
| 8. Says "Do not call me again" | hold | normal | Customer asked for no more calls; number blocked, a human checks the visit by text message. | pass |

Actions: `confirm` = keep the slot, `move` = new slot, `free_slot` = release the slot, `hold` = keep the slot but do not send the technician until a human has checked.

## 1. Presses 7

- **agent:** Hello Anita Desai, this is the repair service. Your refrigerator visit is tomorrow, 9 to 11 AM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **customer:** 7
- **agent:** Sorry, that is not a valid choice.
- **agent:** Hello Anita Desai, this is the repair service. Your refrigerator visit is tomorrow, 9 to 11 AM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **customer:** 1
- **agent:** Thank you. Please tell me the problem with the refrigerator and a landmark near your home. Is 9 to 11 AM still fine?
- **customer:** The fridge is not cooling. I am near City Light temple. The booked time is fine.
- **agent:** Your visit is confirmed for tomorrow, 9 to 11 AM. Thank you.

Extracted JSON:
```json
{
  "language": "en",
  "intent": "keep",
  "problem": "not cooling",
  "landmark": "City Light temple",
  "preferred_slot": null,
  "urgent": false,
  "question": null
}
```

**Decision:** confirm. Customer confirmed the booked slot.

## 2. Does not answer

- **system:** (call 1: no answer)
- **system:** (call 2: no answer)

Human case:
```json
{
  "status": "open",
  "priority": "normal",
  "call_back_within": "today",
  "why": "No answer after 2 tries; silence is not a cancellation, so the slot is kept until a human checks.",
  "problem": null,
  "landmark": null,
  "open_questions": []
}
```

**Decision:** hold. No answer after 2 tries; silence is not a cancellation, so the slot is kept until a human checks.

## 3. Presses 1, then says "Actually, I will not be home"

- **agent:** Hello John Mathew, this is the repair service. Your geyser visit is tomorrow, 9 to 11 AM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **customer:** 1
- **agent:** Thank you. Please tell me the problem with the geyser and a landmark near your home. Is 9 to 11 AM still fine?
- **customer:** Actually, I will not be home
- **agent:** Understood, you will not be home then. Would another time tomorrow work, or should we pick another day? Tomorrow we have: 2 to 4 PM, 4 to 6 PM.
- **customer:** Another day please, some time next week
- **agent:** I have released tomorrow's visit. A team member will call you to fix a new day.

Extracted JSON:
```json
{
  "language": "en",
  "intent": "another_day",
  "problem": null,
  "landmark": null,
  "preferred_slot": null,
  "urgent": false,
  "question": null
}
```

Human case:
```json
{
  "status": "open",
  "priority": "normal",
  "call_back_within": "today",
  "why": "Customer will not be home tomorrow; slot released, a human fixes a new day.",
  "problem": null,
  "landmark": null,
  "open_questions": []
}
```

**Decision:** free_slot. Customer will not be home tomorrow; slot released, a human fixes a new day.

## 4. Says "Come sometime after lunch, maybe"

- **agent:** Hello Farida Shaikh, this is the repair service. Your microwave visit is tomorrow, 2 to 4 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **customer:** 3
- **agent:** Sure. Please tell me the problem with the microwave, a landmark near your home, and the time you prefer tomorrow.
- **customer:** Come sometime after lunch, maybe
- **agent:** Which exact time suits you? Tomorrow we have: 9 to 11 AM, 2 to 4 PM, 4 to 6 PM.
- **customer:** Not sure yet, I can't say
- **agent:** Thank you. A team member will call you shortly to settle this.

Extracted JSON:
```json
{
  "language": "en",
  "intent": "change_time",
  "problem": null,
  "landmark": null,
  "preferred_slot": null,
  "urgent": false,
  "question": null
}
```

Human case:
```json
{
  "status": "open",
  "priority": "normal",
  "call_back_within": "today",
  "why": "Customer did not give a clear time or choice, even after a follow-up question.",
  "problem": null,
  "landmark": null,
  "open_questions": []
}
```

**Decision:** hold. Customer did not give a clear time or choice, even after a follow-up question.

## 5. Asks for a slot that is already full

- **agent:** नमस्ते Vikram Joshi, रिपेयर सर्विस से बोल रहे हैं। कल दोपहर 2 से 4 बजे आपकी washing machine की विज़िट है। पक्का करने के लिए 1, कैंसिल करने के लिए 2, समय बदलने के लिए 3 दबाएँ।
- **customer:** 3
- **agent:** ज़रूर। washing machine की दिक्कत, घर के पास की पहचान की जगह, और कल का पसंदीदा समय बताइए।
- **customer:** Washing machine se paani nahi nikal raha. Adajan bus stand ke paas. Subah 11 se 1 baje aa jao.
- **agent:** माफ़ कीजिए, सुबह 11 से दोपहर 1 बजे का समय भर चुका है। कल खाली समय: सुबह 9 से 11 बजे, दोपहर 2 से 4 बजे, शाम 4 से 6 बजे। कौन सा ठीक रहेगा?
- **customer:** Theek hai, shaam 4 se 6 baje chalega
- **agent:** आपकी विज़िट कल शाम 4 से 6 बजे पक्की है। धन्यवाद।

Extracted JSON:
```json
{
  "language": "hinglish",
  "intent": "change_time",
  "problem": "Washing machine not draining water",
  "landmark": "Adajan bus stand",
  "preferred_slot": "16-18",
  "urgent": false,
  "question": null
}
```

**Decision:** move. Customer asked for 4 to 6 PM and a technician is free then.

## 6. Reports a burning smell from the appliance

- **agent:** नमस्ते Meena Rathod, रिपेयर सर्विस से बोल रहे हैं। कल सुबह 11 से दोपहर 1 बजे आपकी refrigerator की विज़िट है। पक्का करने के लिए 1, कैंसिल करने के लिए 2, समय बदलने के लिए 3 दबाएँ।
- **customer:** 1
- **agent:** धन्यवाद। refrigerator में क्या दिक्कत है और घर के पास कोई पहचान की जगह बताइए। क्या सुबह 11 से दोपहर 1 बजे ठीक है?
- **customer:** फ्रिज से जलने की बदबू आ रही है
- **agent:** यह ख़तरनाक हो सकता है। अभी उपकरण का स्विच दीवार से बंद कर दें और उसे इस्तेमाल न करें। धुआँ या आग दिखे तो बाहर निकलें और 112 पर फ़ोन करें। हमारी टीम तुरंत आपको फ़ोन करेगी।

Extracted JSON:
```json
{
  "language": "hi",
  "intent": "keep",
  "problem": "Burning smell from fridge",
  "landmark": null,
  "preferred_slot": null,
  "urgent": true,
  "question": null
}
```

Human case:
```json
{
  "status": "open",
  "priority": "urgent",
  "call_back_within": "15 minutes",
  "why": "Possible danger reported (Burning smell from fridge); a human must call now.",
  "problem": "Burning smell from fridge",
  "landmark": null,
  "open_questions": []
}
```

**Decision:** hold. Possible danger reported (Burning smell from fridge); a human must call now.

## 7. Asks "How much will the repair cost?"

- **agent:** Hello Sana Khan, this is the repair service. Your microwave visit is tomorrow, 11 AM to 1 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **customer:** 1
- **agent:** Thank you. Please tell me the problem with the microwave and a landmark near your home. Is 11 AM to 1 PM still fine?
- **customer:** The microwave runs but does not heat food. I live opposite Vesu fire station. How much will the repair cost?
- **agent:** I do not have that information, so I will not guess. A team member will call you with the answer.
- **agent:** Your visit is confirmed for tomorrow, 11 AM to 1 PM. Thank you.

Extracted JSON:
```json
{
  "language": "en",
  "intent": "keep",
  "problem": "microwave runs but does not heat food",
  "landmark": "opposite Vesu fire station",
  "preferred_slot": null,
  "urgent": false,
  "question": "How much will the repair cost?"
}
```

FAQ search:
```json
[
  {
    "question": "How much will the repair cost?",
    "found": false,
    "answer": null,
    "searched": [
      "What is the visit charge?",
      "How can I pay?",
      "Is there a warranty on repairs?"
    ]
  }
]
```

Human case:
```json
{
  "status": "open",
  "priority": "normal",
  "call_back_within": "today",
  "why": "Customer confirmed the booked slot. Question not in the FAQ, sent to a human: \"How much will the repair cost?\"",
  "problem": "microwave runs but does not heat food",
  "landmark": "opposite Vesu fire station",
  "open_questions": [
    "How much will the repair cost?"
  ]
}
```

**Decision:** confirm. Customer confirmed the booked slot. Question not in the FAQ, sent to a human: "How much will the repair cost?"

## 8. Says "Do not call me again"

- **agent:** Hello Harish Mehta, this is the repair service. Your water purifier visit is tomorrow, 11 AM to 1 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **customer:** Do not call me again
- **agent:** Sorry to disturb you. We will not call you again. Goodbye.

Extracted JSON:
```json
{
  "language": "en",
  "intent": "do_not_call",
  "problem": null,
  "landmark": null,
  "preferred_slot": null,
  "urgent": false,
  "question": null
}
```

Human case:
```json
{
  "status": "open",
  "priority": "normal",
  "call_back_within": "today",
  "why": "Customer asked for no more calls; number blocked, a human checks the visit by text message.",
  "problem": null,
  "landmark": null,
  "open_questions": []
}
```

**Decision:** hold. Customer asked for no more calls; number blocked, a human checks the visit by text message.

## Normal call: Pooja Solanki

- **agent:** नमस्ते Pooja Solanki, रिपेयर सर्विस से बोल रहे हैं। कल शाम 4 से 6 बजे आपकी AC की विज़िट है। पक्का करने के लिए 1, कैंसिल करने के लिए 2, समय बदलने के लिए 3 दबाएँ।
- **customer:** 1
- **agent:** धन्यवाद। AC में क्या दिक्कत है और घर के पास कोई पहचान की जगह बताइए। क्या शाम 4 से 6 बजे ठीक है?
- **customer:** AC thanda nahi kar raha hai, Piplod mein Lake View garden ke saamne. Kya UPI se payment ho jayega?
- **agent:** हाँ, काम पूरा होने के बाद आप यूपीआई (UPI) से भुगतान कर सकते हैं।
- **agent:** आपकी विज़िट कल शाम 4 से 6 बजे पक्की है। धन्यवाद।

Extracted JSON:
```json
{
  "language": "hinglish",
  "intent": "keep",
  "problem": "AC is not cooling",
  "landmark": "Lake View garden",
  "preferred_slot": null,
  "urgent": false,
  "question": "Can I pay using UPI?"
}
```

FAQ search:
```json
[
  {
    "question": "Can I pay using UPI?",
    "found": true,
    "answer": "हाँ, काम पूरा होने के बाद आप यूपीआई (UPI) से भुगतान कर सकते हैं।",
    "searched": [
      "How can I pay?",
      "Do I need to keep the bill ready?",
      "What is the visit charge?"
    ]
  }
]
```

**Decision:** confirm. Customer confirmed the booked slot.

## Normal call: Thomas George

- **agent:** Hello Thomas George, this is the repair service. Your washing machine visit is tomorrow, 4 to 6 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **customer:** 2
- **agent:** Your visit is cancelled. Thank you for telling us.

**Decision:** free_slot. Customer cancelled, so the slot goes to the waiting list.

## Free slots given to the waiting list

- Leela Nair: Suresh, 09-11. Suresh is free 9 to 11 AM; Leela Nair has waited longest among those home at that time.
- Ritu Agarwal: Kavita, 14-16. Kavita is free 2 to 4 PM; Ritu Agarwal has waited longest among those home at that time.
- Arjun Rao: Suresh, 14-16. Suresh is free 2 to 4 PM; Arjun Rao has waited longest among those home at that time.
- Deepak Chauhan: still waiting, no free technician at 11-13.

## Final schedule by technician

```
technician slot   customer         appliance        status     landmark
Imran      09-11  Anita Desai      refrigerator     confirmed  City Light temple
Imran      11-13  Meena Rathod     refrigerator     on_hold    -
Imran      14-16  Farida Shaikh    microwave        on_hold    -
Imran      16-18  Pooja Solanki    AC               confirmed  Lake View garden
Kavita     09-11  Rakesh Patel     AC               on_hold    -
Kavita     11-13  Sana Khan        microwave        confirmed  opposite Vesu fire station
Kavita     14-16  Ritu Agarwal     refrigerator     booked     -
Suresh     09-11  Leela Nair       geyser           booked     -
Suresh     11-13  Harish Mehta     water purifier   on_hold    -
Suresh     14-16  Arjun Rao        washing machine  booked     -
Suresh     16-18  Vikram Joshi     washing machine  confirmed  Adajan bus stand
```
