"""Everything the agent says, in English and Hindi. Fixed text, so it can never be made up."""

from voice_agent.config import SLOTS, SLOTS_HINDI

MESSAGES = {
    "menu": {
        "en": "Hello {customer}, this is the repair service. Your {appliance} visit is tomorrow, {slot}. "
              "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.",
        "hi": "नमस्ते {customer}, रिपेयर सर्विस से बोल रहे हैं। कल {slot} आपकी {appliance} की विज़िट है। "
              "पक्का करने के लिए 1, कैंसिल करने के लिए 2, समय बदलने के लिए 3 दबाएँ।",
    },
    "wrong_key": {
        "en": "Sorry, that is not a valid choice.",
        "hi": "माफ़ कीजिए, यह सही विकल्प नहीं है।",
    },
    "ask_details_confirm": {
        "en": "Thank you. Please tell me the problem with the {appliance} and a landmark near your home. "
              "Is {slot} still fine?",
        "hi": "धन्यवाद। {appliance} में क्या दिक्कत है और घर के पास कोई पहचान की जगह बताइए। क्या {slot} ठीक है?",
    },
    "ask_details_reschedule": {
        "en": "Sure. Please tell me the problem with the {appliance}, a landmark near your home, "
              "and the time you prefer tomorrow.",
        "hi": "ज़रूर। {appliance} की दिक्कत, घर के पास की पहचान की जगह, और कल का पसंदीदा समय बताइए।",
    },
    "ask_missing": {
        "en": "Could you also tell me the problem with the {appliance} and a landmark near your home?",
        "hi": "कृपया {appliance} की दिक्कत और घर के पास की पहचान की जगह भी बता दीजिए।",
    },
    "ask_other_time": {
        "en": "Understood, you will not be home then. Would another time tomorrow work, or should we pick another day? "
              "Tomorrow we have: {free}.",
        "hi": "ठीक है, आप उस समय घर पर नहीं होंगे। कल कोई और समय ठीक रहेगा या किसी और दिन? कल खाली समय: {free}।",
    },
    "offer_slots": {
        "en": "Which exact time suits you? Tomorrow we have: {free}.",
        "hi": "कौन सा समय ठीक रहेगा? कल खाली समय: {free}।",
    },
    "slot_full": {
        "en": "Sorry, {wanted} is full. Tomorrow we still have: {free}. Which one suits you?",
        "hi": "माफ़ कीजिए, {wanted} का समय भर चुका है। कल खाली समय: {free}। कौन सा ठीक रहेगा?",
    },
    "ask_repeat": {
        "en": "Sorry, I did not understand. Do you want to keep the visit, change the time, or cancel it?",
        "hi": "माफ़ कीजिए, समझ नहीं आया। विज़िट रखनी है, समय बदलना है, या कैंसिल करनी है?",
    },
    "faq_unknown": {
        "en": "I do not have that information, so I will not guess. A team member will call you with the answer.",
        "hi": "यह जानकारी मेरे पास नहीं है, इसलिए अंदाज़ा नहीं लगाऊँगा। हमारी टीम आपको फ़ोन करके बताएगी।",
    },
    # Closing lines, one per kind of decision
    "bye_confirm": {
        "en": "Your visit is confirmed for tomorrow, {slot}. Thank you.",
        "hi": "आपकी विज़िट कल {slot} पक्की है। धन्यवाद।",
    },
    "bye_cancel": {
        "en": "Your visit is cancelled. Thank you for telling us.",
        "hi": "आपकी विज़िट कैंसिल कर दी है। बताने के लिए धन्यवाद।",
    },
    "bye_new_date": {
        "en": "I have released tomorrow's visit. A team member will call you to fix a new day.",
        "hi": "कल की विज़िट हटा दी है। नया दिन तय करने के लिए हमारी टीम आपको फ़ोन करेगी।",
    },
    "bye_human": {
        "en": "Thank you. A team member will call you shortly to settle this.",
        "hi": "धन्यवाद। हमारी टीम जल्दी ही आपको फ़ोन करेगी।",
    },
    "bye_urgent": {
        "en": "This can be dangerous. Please switch the appliance off at the wall socket now and do not use it. "
              "If you see smoke or fire, leave the room and call 112. A team member will call you right away.",
        "hi": "यह ख़तरनाक हो सकता है। अभी उपकरण का स्विच दीवार से बंद कर दें और उसे इस्तेमाल न करें। "
              "धुआँ या आग दिखे तो बाहर निकलें और 112 पर फ़ोन करें। हमारी टीम तुरंत आपको फ़ोन करेगी।",
    },
    "bye_do_not_call": {
        "en": "Sorry to disturb you. We will not call you again. Goodbye.",
        "hi": "माफ़ कीजिए। हम आपको दोबारा फ़ोन नहीं करेंगे। नमस्ते।",
    },
}


def say(key: str, visit: dict, wanted: str | None = None, free: list[str] = ()) -> dict:
    """Build one agent turn for the transcript, in the customer's language."""
    names = SLOTS_HINDI if visit["language"] == "hi" else SLOTS
    text = MESSAGES[key][visit["language"]].format(
        customer=visit["customer"], appliance=visit["appliance"], slot=names.get(visit["slot"], ""),
        wanted=names.get(wanted, ""), free=", ".join(names[s] for s in free))
    return {"speaker": "agent", "text": text}
