"""Fixed replies. They are not generated, so they cannot invent anything.

The Telugu and Hindi texts have not yet been checked by a native speaker.
"""

from backend.agents.language import Language

GREETING = {
    "en": "Hello! How can I help you?",
    "hi": "नमस्ते! मैं आपकी क्या मदद कर सकता हूँ?",
    "hi-latin": "Namaste! Main aapki kya madad kar sakta hoon?",
    "te": "నమస్కారం! నేను మీకు ఎలా సహాయం చేయగలను?",
    "te-latin": "Namaskaram! Nenu meeku ela sahayam cheyagalanu?",
}

UNANSWERED = {
    "en": "I do not have that information.",
    "hi": "मेरे पास यह जानकारी नहीं है।",
    "hi-latin": "Mere paas yeh jaankari nahi hai.",
    "te": "నా దగ్గర ఆ సమాచారం లేదు.",
    "te-latin": "Naa daggara aa samacharam ledu.",
}

HANDOFF = {
    "en": "I have passed this to our team. Your reference is {ticket}. "
    "If you have not already, please send your phone number or email so they can reach you.",
    "hi": "मैंने यह हमारी टीम को भेज दिया है। आपका रेफ़रेंस {ticket} है। "
    "अगर नहीं भेजा है, तो कृपया अपना फ़ोन नंबर या ईमेल भेजें।",
    "hi-latin": "Maine yeh hamari team ko bhej diya hai. Aapka reference {ticket} hai. "
    "Agar nahi bheja hai, to apna phone number ya email bhejiye.",
    "te": "దీన్ని మా బృందానికి పంపాను. మీ రిఫరెన్స్ {ticket}. ఇంకా పంపకపోతే, దయచేసి మీ ఫోన్ నంబర్ లేదా ఈమెయిల్ పంపండి.",
    "te-latin": "Deenni maa team ki pampanu. Mee reference {ticket}. "
    "Inka pampakapothe, mee phone number leda email pampandi.",
}

CONTACT_NOTED = {
    "en": "Thank you. I have added that to your request {ticket}.",
    "hi": "धन्यवाद। मैंने यह आपके अनुरोध {ticket} में जोड़ दिया है।",
    "hi-latin": "Dhanyavaad. Maine yeh aapke request {ticket} mein jod diya hai.",
    "te": "ధన్యవాదాలు. దీన్ని మీ అభ్యర్థన {ticket} లో చేర్చాను.",
    "te-latin": "Dhanyavaadalu. Deenni mee request {ticket} lo cherchanu.",
}

REFUSAL = {
    "en": "I can't help with that. I can answer questions about this business.",
    "hi": "मैं इसमें मदद नहीं कर सकता। मैं इस व्यवसाय से जुड़े सवालों के जवाब दे सकता हूँ।",
    "hi-latin": "Main ismein madad nahi kar sakta. Is business ke baare mein poochiye.",
    "te": "ఈ విషయంలో నేను సహాయం చేయలేను. ఈ వ్యాపారం గురించిన ప్రశ్నలకు సమాధానం ఇవ్వగలను.",
    "te-latin": "Deenilo nenu sahayam cheyalenu. Ee business gurinchi adagandi.",
}

LANGUAGES = {
    "en": "Yes. You can use English, Hindi or Telugu, and I will reply in the same language.",
    "hi": "जी हाँ। आप हिंदी, तेलुगु या अंग्रेज़ी में बात कर सकते हैं। मैं उसी भाषा में जवाब दूँगा।",
    "hi-latin": "Ji haan. Aap Hindi, Telugu ya English mein baat kar sakte hain. "
    "Main usi bhasha mein jawab doonga.",
    "te": "అవును. మీరు తెలుగు, హిందీ లేదా ఇంగ్లీష్‌లో మాట్లాడవచ్చు. నేను అదే భాషలో సమాధానం ఇస్తాను.",
    "te-latin": "Avunu. Meeru Telugu, Hindi leda English lo matladavachu. "
    "Nenu ade bhashalo samadhanam istanu.",
}


# Booking. Telugu and Hindi are not yet checked by a native speaker.
ASK_SERVICE = {
    "en": "Which service would you like to book? {services}",
    "hi": "आप कौन सी सेवा बुक करना चाहेंगे? {services}",
    "hi-latin": "Aap kaunsi service book karna chahenge? {services}",
    "te": "మీరు ఏ సేవను బుక్ చేయాలనుకుంటున్నారు? {services}",
    "te-latin": "Meeru ee service book cheyalanukuntunnaru? {services}",
}

ASK_DAY = {
    "en": "Which day would you like? For example: tomorrow, Friday or a date.",
    "hi": "आपको कौन सा दिन चाहिए? जैसे: कल, शुक्रवार या कोई तारीख।",
    "hi-latin": "Aapko kaunsa din chahiye? Jaise: kal, Friday ya koi date.",
    "te": "మీకు ఏ రోజు కావాలి? ఉదాహరణకు: రేపు, శుక్రవారం లేదా ఒక తేదీ.",
    "te-latin": "Meeku ee roju kavali? Udaharanaku: repu, Friday leda oka date.",
}

ASK_TIME = {
    "en": "What time on {date}? Free times include {slots}.",
    "hi": "{date} को कितने बजे? खाली समय: {slots}।",
    "hi-latin": "{date} ko kitne baje? Khali samay: {slots}.",
    "te": "{date} న ఏ సమయానికి? ఖాళీ సమయాలు: {slots}.",
    "te-latin": "{date} na ee samayaniki? Khali samayalu: {slots}.",
}

SLOT_TAKEN = {
    "en": "That time is not free on {date}. Free times include {slots}. Which one would you like?",
    "hi": "{date} को वह समय खाली नहीं है। खाली समय: {slots}। आपको कौन सा चाहिए?",
    "hi-latin": "{date} ko woh time khali nahi hai. Khali samay: {slots}. Kaunsa chahiye?",
    "te": "{date} న ఆ సమయం ఖాళీగా లేదు. ఖాళీ సమయాలు: {slots}. మీకు ఏది కావాలి?",
    "te-latin": "{date} na aa time khaliga ledu. Khali samayalu: {slots}. Meeku edi kavali?",
}

NO_SLOTS = {
    "en": "There is nothing free on {date}. Which other day would suit you?",
    "hi": "{date} को कोई समय खाली नहीं है। कोई और दिन बताइए।",
    "hi-latin": "{date} ko koi time khali nahi hai. Koi aur din bataiye.",
    "te": "{date} న ఖాళీ సమయం లేదు. వేరే రోజు చెప్పండి.",
    "te-latin": "{date} na khali time ledu. Vere roju cheppandi.",
}

ASK_PHONE = {
    "en": "Please send your phone number to book it.",
    "hi": "बुकिंग के लिए कृपया अपना फ़ोन नंबर भेजें।",
    "hi-latin": "Booking ke liye apna phone number bhejiye.",
    "te": "బుక్ చేయడానికి దయచేసి మీ ఫోన్ నంబర్ పంపండి.",
    "te-latin": "Book cheyadaniki mee phone number pampandi.",
}

CONFIRM = {
    "en": "Please check: {service} on {date} at {time}, {price}. Reply yes to book it, or no.",
    "hi": "कृपया जाँच लें: {service}, {date} को {time}, {price}। बुक करने के लिए हाँ लिखें, या नहीं।",
    "hi-latin": "Check kar lijiye: {service}, {date} ko {time}, {price}. Book karne ke liye haan "
    "likhiye, ya nahi.",
    "te": "దయచేసి సరిచూడండి: {service}, {date} న {time}, {price}. బుక్ చేయడానికి అవును అని, "
    "లేదంటే వద్దు అని పంపండి.",
    "te-latin": "Sarichudandi: {service}, {date} na {time}, {price}. Book cheyadaniki avunu ani, "
    "ledante vaddu ani pampandi.",
}

BOOKED = {
    "en": "Booked: {service} on {date} at {time}. Your reference is {ref}.",
    "hi": "बुक हो गया: {service}, {date} को {time}। आपका रेफ़रेंस {ref} है।",
    "hi-latin": "Book ho gaya: {service}, {date} ko {time}. Aapka reference {ref} hai.",
    "te": "బుక్ అయింది: {service}, {date} న {time}. మీ రిఫరెన్స్ {ref}.",
    "te-latin": "Book ayindi: {service}, {date} na {time}. Mee reference {ref}.",
}

PAY_NOW = {
    "en": "Pay {price} here: {url}",
    "hi": "{price} का भुगतान यहाँ करें: {url}",
    "hi-latin": "{price} yahan pay karein: {url}",
    "te": "{price} ఇక్కడ చెల్లించండి: {url}",
    "te-latin": "{price} ikkada pay cheyandi: {url}",
}

PAY_LATER = {
    "en": "Our team will tell you how to pay.",
    "hi": "भुगतान कैसे करना है, हमारी टीम आपको बताएगी।",
    "hi-latin": "Payment kaise karna hai, hamari team batayegi.",
    "te": "ఎలా చెల్లించాలో మా బృందం మీకు చెబుతుంది.",
    "te-latin": "Ela pay cheyalo maa team meeku cheptundi.",
}

DROPPED = {
    "en": "Okay, I have not booked anything.",
    "hi": "ठीक है, मैंने कुछ भी बुक नहीं किया है।",
    "hi-latin": "Theek hai, maine kuch book nahi kiya hai.",
    "te": "సరే, నేను ఏమీ బుక్ చేయలేదు.",
    "te-latin": "Sare, nenu emi book cheyaledu.",
}


def fixed(messages: dict[str, str], language: Language, **values: str) -> str:
    return messages[language.key].format(**values)
