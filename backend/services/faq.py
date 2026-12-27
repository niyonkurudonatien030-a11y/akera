"""Answers to common questions, in English and Kinyarwanda, for the help chat.

Matching is simple keyword scoring, so it works with no AI key and no cost. If Gemini is configured and no FAQ
entry matches well, Gemini may answer, but only from this FAQ text (it is told not to invent rules).
The Kinyarwanda text should be checked by a fluent speaker before the pilot.
"""
import re

FAQ = [
    {"id": "what", "keys": ['what is', 'akera', 'ni iki', 'ikora iki', 'about'],
     "en": 'Akera is a market and a service desk for farming. In Market mode you buy or sell food products, animals and farm materials. In Services mode you look for a vet or an agronomist, or offer your own work. Every deal and booking keeps one record that both sides see. Akera holds no money and does not certify goods, animals or work.',
     "rw": "Akera ni isoko n'ahashakirwa serivisi z'ubuhinzi n'ubworozi. Mu 'Isoko' ugura cyangwa ugurisha ibiribwa, amatungo n'ibikoresho by'ubuhinzi. Muri 'Serivisi' ushaka muganga w'amatungo cyangwa agoronome, cyangwa ugatanga serivisi yawe. Buri sezerano rigira inyandiko imwe impande zombi zibona. Akera ntibika amafaranga kandi ntiyemeza ubuziranenge bw'ibicuruzwa, amatungo cyangwa akazi."},
    {"id": "pay", "keys": ['pay', 'paid', 'payment', 'money', 'momo', 'kwishyura', 'amafaranga', 'ishyur', 'bank'],
     "en": 'Akera never moves money. After the buyer accepts the goods, or after a service is done, the payer pays the other person directly (MoMo or bank) and reports it with the reference. The receiver checks their own balance and confirms. If the receiver rejects a payment for goods, a payment dispute opens.',
     "rw": "Akera ntijya yohereza amafaranga. Umuguzi amaze kwemera ibicuruzwa, cyangwa serivisi imaze gukorwa, uwishyura yishyura undi ubwe (MoMo cyangwa banki) agatangaza ko yishyuye ashyiramo nimero y'iyishyurwa. Uwakira areba konti ye akabona kwemeza. Iyo ahakanye ko yishyuwe ibicuruzwa, hafungurwa impaka z'iyishyurwa."},
    {"id": "booking", "keys": ['book', 'booking', 'confirm', 'expire', 'minutes', 'minute', '180', 'seconds', 'iminota', 'gutumiza', 'itumiza', 'rangiye', 'isegonda', 'vanished'],
     "en": 'When you book goods, the other person must confirm within a short time (3 minutes unless the server is set differently). If not, the booking expires and the quantity goes back to the listing. You may book a part: for example 20 of 50 bags. Service bookings are different: the professional answers with a price and you decide when you are ready.',
     "rw": 'Iyo utumije ibicuruzwa, undi muntu agomba kwemeza mu gihe gito (iminota 3 keretse seriveri ishyizweho ukundi). Iyo atabikoze, itumiza rirarangira ingano igasubira ku itangazo. Ushobora gutumiza igice: urugero imifuka 20 kuri 50. Serivisi zo ziratandukanye: utanga serivisi asubiza avuga igiciro, ukemeza igihe ubishakiye.'},
    {"id": "sell", "keys": ['how to sell', 'sell', 'post a product', 'label', 'brand', 'standard', 's-mark', 'ingredients', 'kugurisha', 'gucuruza', 'ikirango'],
     "en": "Press Market, then Sell, then 'Post something for sale'. Choose the product, add a photo, the quantity and the price, then the label: brand, standard mark and its ID number, package size, quality, ingredients and safety. Write only what is true: buyers can compare the mark with the public RSB list.",
     "rw": "Kanda Isoko, hanyuma Kugurisha, hanyuma 'Shyiraho ikigurishwa'. Hitamo igicuruzwa, ongeraho ifoto, ingano n'igiciro, hanyuma ikirango: izina ry'ubucuruzi, ikimenyetso cy'ubuziranenge na nimero yacyo, ingano y'ipaki, ubwiza, ibigize igicuruzwa n'umutekano. Andika ukuri gusa: abaguzi bashobora kugereranya n'urutonde rwa RSB."},
    {"id": "animals", "keys": ['animal', 'cow', 'goat', 'chicken', 'movement permit', 'permit', 'inka', 'ihene', 'inkoko', 'amatungo', 'itungo', 'uruhushya'],
     "en": 'Choose the animal and its category (for example Cattle, Heifer) and write breed, sex, age, vaccinations and health. Before animals travel, ask the sector veterinary officer for a movement permit at least 48 hours earlier and add its photo to the deal as evidence.',
     "rw": "Hitamo itungo n'icyiciro cyaryo (urugero Inka, Ishashi) wandike ubwoko, igitsina, imyaka, inkingo n'ubuzima. Mbere yo kwimura amatungo, saba umuganga w'amatungo w'umurenge uruhushya rwo kuyimura nibura amasaha 48 mbere, wongere ifoto yarwo mu bimenyetso by'isezerano."},
    {"id": "services", "keys": ['vet', 'veterinary', 'doctor', 'agronomist', 'agronomy', 'service', 'visit', 'sick animal', 'soil', 'veterineri', 'muganga', 'agoronome', 'serivisi', 'irwaye'],
     "en": "Press Services at the top. 'Look for' shows vets and agronomists; you can also tell what you need and wait for prices. You accept a price before anything starts. After the visit you keep a record: the work, the advice, the medicine and the days to wait before selling milk, meat or harvest. If many animals fall sick or die, also tell the sector veterinary officer at once.",
     "rw": "Kanda Serivisi hejuru. 'Shakisha' yerekana abaganga b'amatungo n'abagoronome; ushobora no kuvuga icyo ukeneye ugategereza ibiciro. Wemera igiciro mbere y'uko hagira igitangira. Nyuma yo gusurwa ubikana inyandiko: ibyakozwe, inama, umuti n'iminsi yo gutegereza mbere yo kugurisha amata, inyama cyangwa umusaruro. Iyo amatungo menshi arwaye cyangwa apfuye, bwira n'umuganga w'amatungo w'umurenge ako kanya."},
    {"id": "licence", "keys": ['licence', 'license', 'pesticide', 'insecticide', 'animal medicine', 'umuti', 'imiti', 'icyemezo'],
     "en": 'Veterinary services, insecticides and other pesticides, and animal medicines need a licence. Upload it in Me > Verification > Upload a licence or certificate. After staff approve it you can post. Agronomists can add a certificate; it shows as a badge.',
     "rw": "Serivisi z'ubuvuzi bw'amatungo, imiti yica udukoko n'imiti y'amatungo bisaba icyemezo. Cyohereze muri Njye > Kwemezwa > Ohereza icyemezo. Abakozi nibacyemeza uzashobora gushyiraho itangazo. Abagoronome bashobora kongeraho impamyabushobozi; igaragara nk'ikimenyetso."},
    {"id": "sell_after_booking", "keys": ['sell elsewhere', 'elsewhere', 'booked', 'ahandi', 'fake'],
     "en": 'After a booking is confirmed, the seller must not sell those goods or animals to someone else. A buyer who expects them and does not get them can report it. Posting fake things leads to a temporary restriction; doing it 3 times leads to a permanent ban.',
     "rw": "Itumiza rimaze kwemezwa, umugurisha ntagomba kugurisha ibyo bicuruzwa cyangwa ayo matungo undi muntu. Umuguzi wabitegereje ntabibone ashobora kubitangaza. Gutangaza ibinyoma bihanishwa guhagarikwa by'igihe gito; kubikora inshuro 3 bihanishwa gufungirwa burundu."},
    {"id": "reject", "keys": ['reject', 'rejected', 'quality', 'lactometer', 'sour', 'reading', 'match', 'kwanga', 'ubuziranenge', 'igipimo'],
     "en": 'At pickup and on arrival a person takes a photo and says how much there is and whether it matches the listing. For milk the lactometer reading is written too. If the goods do not match at pickup, the buyer decides whether they still leave. On arrival the buyer accepts all, accepts a part, or rejects; a rejection opens a dispute where both sides see everything.',
     "rw": "Igihe cyo gufata ibicuruzwa n'igihe bigezeyo, umuntu afata ifoto akavuga ingano yabyo niba bihuye n'itangazo. Ku mata handikwa n'igipimo cya lactometer. Iyo bidahuye igihe cyo kubifata, umuguzi ni we uhitamo niba bigenda. Bigezeyo, umuguzi yemera byose, igice, cyangwa akabyanga; iyo abyanze hafungurwa impaka impande zombi zibona byose."},
    {"id": "password", "keys": ["password", "forgot", "reset", "ijambo", "banga", "nibagiwe", "code", "otp"],
     "en": "On the login page press 'Forgot password?'. Choose email (if your account has an email) or WhatsApp. "
           "With WhatsApp, the support team sends a 6-digit code from the official Akera number. Enter the code "
           "and a new password. Never share the code with anyone.",
     "rw": "Ku rupapuro rwo kwinjira kanda 'Wibagiwe ijambo ry'ibanga?'. Hitamo imeyili (niba konti yawe ifite imeyili) "
           "cyangwa WhatsApp. Kuri WhatsApp, itsinda ry'ubufasha rikoherereza kode y'imibare 6 rikoresheje nimero "
           "yemewe ya Akera. Andika kode n'ijambo ry'ibanga rishya. Ntuzigere uha undi muntu iyo kode."},
    {"id": "driver", "keys": ['driver', 'rider', 'job', 'wage', 'transport', 'umushoferi', 'akazi', 'umushahara', 'gutwara'],
     "en": 'Drivers find jobs in the Jobs tab and apply with their own wage. The buyer or seller chooses a driver and the driver accepts. The wage is paid after the buyer accepts the delivery. Do not carry live animals without the movement permit.',
     "rw": "Abashoferi babona akazi mu gice 'Akazi' bagasaba bavuga umushahara bifuza. Umuguzi cyangwa umugurisha ahitamo umushoferi, umushoferi akemera. Umushahara wishyurwa umuguzi amaze kwemera ibyazanywe. Ntutware amatungo nta ruhushya rwo kuyimura rufite."},
    {"id": "verify", "keys": ["verified", "verify", "badge", "id", "document", "passport", "licence", "kwemezwa", "emezwa", "indangamuntu", "icyangombwa"],
     "en": "To get the Verified badge, upload a document in 'Me > Verification'. Personal users: national ID, passport, "
           "driving licence or another ID document with its number. Companies and cooperatives: a document showing they "
           "operate legally. A staff member checks it. The badge is not a guarantee of honesty.",
     "rw": "Kugira ngo ubone ikimenyetso 'Yemejwe', ohereza icyangombwa muri 'Njye > Kwemezwa'. Abantu ku giti cyabo: "
           "indangamuntu, pasiporo, uruhushya rwo gutwara cyangwa ikindi cyangombwa kiranga umuntu n'inomero yacyo. "
           "Ibigo n'amakoperative: icyangombwa kigaragaza ko bikora byemewe n'amategeko. Umukozi aragisuzuma. "
           "Icyo kimenyetso si ingwate y'ubunyangamugayo."},
    {"id": "delete", "keys": ["delete", "deactivate", "close", "account", "gusiba", "guhagarika", "konti"],
     "en": "In 'Me > Settings' you can deactivate your account (log in again any time to reactivate it) or delete it. "
           "Deleting needs no open deals. Account details are deleted 3 months after closing; deal records and evidence "
           "are kept for 1 year because the other people in your deals may need them.",
     "rw": "Muri 'Njye > Igenamiterere' ushobora guhagarika konti yawe (wongera kwinjira igihe icyo ari cyo cyose ikongera "
           "gukora) cyangwa ukayisiba. Kuyisiba bisaba ko nta sezerano rifunguye ufite. Amakuru ya konti asibwa nyuma "
           "y'amezi 3; inyandiko z'amasezerano n'ibimenyetso bibikwa umwaka 1 kuko abo mwakoranye bashobora kubikenera."},
    {"id": "suspended", "keys": ["suspended", "banned", "blocked", "appeal", "innocent", "guhagarikwa", "gufungirwa", "kujurira"],
     "en": "If your account is suspended or banned, the login page tells you which document was not followed (Terms, "
           "Code of Conduct or your role agreement). Read it again. If you think you are innocent, send an appeal from the "
           "login page. A person who did not make the first decision reviews it.",
     "rw": "Iyo konti yawe yahagaritswe cyangwa yafungiwe, urupapuro rwo kwinjira rukubwira inyandiko itubahirijwe "
           "(Amategeko yo gukoresha, Imyitwarire, cyangwa amasezerano y'uruhare rwawe). Yisome bundi bushya. Niba wumva "
           "urengana, ohereza ubujurire uhereye ku rupapuro rwo kwinjira. Umuntu utarafashe icyemezo cya mbere arabusuzuma."},
    {"id": "free", "keys": ["free", "cost", "price", "subscription", "plan", "ubuntu", "kwiyandikisha", "ifatabuguzi", "fee"],
     "en": "Akera is free during the pilot. Optional pilot subscriptions may be offered: you pay by MoMo or bank, "
           "upload the proof of payment, and a staff member accepts it. No card or PIN is ever asked.",
     "rw": "Akera ni ubuntu mu gihe cy'igerageza. Hashobora gutangwa ifatabuguzi ry'igerageza ku bushake: wishyura "
           "kuri MoMo cyangwa banki, ugashyiraho gihamya y'uko wishyuye, umukozi akabyemeza. Nta karita cyangwa PIN "
           "bizigera bisabwa."},
    {"id": "privacy", "keys": ["privacy", "data", "phone", "who see", "cookie", "ibanga", "amakuru", "telefoni"],
     "en": "People in your deal see your name, district, phone and the deal's evidence; a driver sees your phone only "
           "after accepting the job. Akera uses one essential login cookie and saves your language, theme and alert "
           "choices in the browser. Chats are not stored. No advertising or tracking. Read the Privacy Policy for details.",
     "rw": "Abo muri mu isezerano rimwe babona izina ryawe, akarere, telefoni n'ibimenyetso by'iryo sezerano; umushoferi "
           "abona telefoni yawe amaze kwemera akazi gusa. Akera ikoresha kuki imwe y'ingenzi yo kwinjira kandi "
           "ibika ururimi n'isura wahisemo muri mushakisha. Nta kwamamaza cyangwa gukurikirana. Soma Politiki y'ibanga."},
    {"id": "report", "keys": ['report', 'scam', 'fraud', 'fake user', 'kurega', 'uburiganya', 'ubwambuzi'],
     "en": "Open the person's profile or the deal and press 'Report'. Choose the reason (fake user, scam, fake listing, booked goods sold elsewhere, harassment) and describe what happened. Report immediately: we confirm every report within 72 hours, look at scams and threats first, and take crimes to the authorities ourselves.",
     "rw": "Fungura umwirondoro w'uwo muntu cyangwa isezerano ukande 'Tanga ikirego'. Hitamo impamvu (umukoresha w'ikinyoma, uburiganya, itangazo ry'ikinyoma, ibyatumijwe byagurishijwe ahandi, kubangamira) usobanure uko byagenze. Bimenyeshe ako kanya: twemeza buri kirego mu masaha 72, uburiganya n'iterabwoba tubyitaho mbere, kandi ibyaha tubishyikiriza inzego zibishinzwe ubwacu."},
    {"id": "follow", "keys": ['follow', 'notification', 'notify', 'gukurikira', 'imenyesha', 'ubutumwa'],
     "en": "Open someone's profile and press 'Follow'. You get a notification when they post something. You can also make an alert for one product, for example beans in Musanze, in Market > Alerts and saved listings.",
     "rw": "Fungura umwirondoro w'umuntu ukande 'Kurikira'. Uzajya ubona imenyesha igihe ashyizeho ikintu. Ushobora no gushyiraho impuruza y'igicuruzwa kimwe, urugero ibishyimbo i Musanze, mu Isoko > Impuruza n'ibyabitswe."},
    {"id": "setup", "keys": ['cannot post', 'payment method', 'momo pay', 'wallet', 'document', 'kwamamaza', 'gushyiraho', 'uburyo bwo kwishyurwa'],
     "en": "Before you can post or book goods, add at least one way to be paid (MoMo Pay code, MoMo wallet number or bank account) in 'Me > How I can be paid', and upload your identity document (companies and cooperatives: legal documents). To ask for a service you only need the identity document. Your home page shows what is missing.",
     "rw": "Mbere yo gushyiraho cyangwa gutumiza ibicuruzwa, ongeraho nibura uburyo bumwe bwo kwishyurwa (kode ya MoMo Pay, nimero ya MoMo cyangwa konti ya banki) muri 'Njye > Uko nshobora kwishyurwa', kandi wohereze indangamuntu yawe (ibigo n'amakoperative: ibyangombwa byemewe). Gusaba serivisi bisaba indangamuntu gusa. Ahabanza herekana ibibura."},
    {"id": "login", "keys": ["login", "log in", "google", "email login", "kwinjira", "injira"],
     "en": "Log in with your phone number or your confirmed email and your password, or press 'Continue with Google'. "
           "Confirm your email in 'Me > Settings' first to use it for login.",
     "rw": "Injira ukoresheje nimero ya telefoni cyangwa imeyili yemejwe n'ijambo ry'ibanga, cyangwa ukande 'Continue with Google'. "
           "Banza wemeze imeyili yawe muri 'Njye > Igenamiterere' kugira ngo uyikoreshe winjira."},
    {"id": "alerts", "keys": ["alert", "sound", "ring", "impuruza", "ijwi", "vibrate"],
     "en": "Press 'Turn on alerts' (or Me > Settings > Alerts on this phone) and allow notifications. You then hear a loud "
           "sound and get a phone notification when something new happens while Akera is open. Turn the volume up.",
     "rw": "Kanda 'Fungura impuruza' (cyangwa Njye > Igenamiterere > Impuruza kuri iyi telefoni) wemere amamenyesha. "
           "Uzajya wumva ijwi riranguruye kandi ubone imenyesha kuri telefoni igihe hari igishya Akera ifunguye. Ongera ijwi."},
    {"id": "phone_change", "keys": ["change phone", "new phone", "new number", "lost phone", "sim", "guhindura nimero", "nimero nshya", "telefoni yatakaye"],
     "en": "Open 'Me > Settings > Phone number > Change my phone number', type the new number and your password. Support sends "
           "a code by WhatsApp to the new number; enter it to finish. Your account, deals and ratings stay the same. Lost your phone "
           "and cannot log in? Use 'Contact the team' on the login page.",
     "rw": "Fungura 'Njye > Igenamiterere > Nimero ya telefoni > Hindura nimero yanjye', wandike nimero nshya n'ijambo ry'ibanga. "
           "Ubufasha bwohereza kode kuri WhatsApp kuri nimero nshya; uyandike urangize. Konti yawe, amasezerano n'amanota bigumaho. "
           "Telefoni yatakaye ukaba udashobora kwinjira? Koresha 'Vugana n'itsinda' ku rupapuro rwo kwinjira."},
    {"id": "one_account", "keys": ["second account", "two accounts", "new account", "already used", "konti ebyiri", "konti nshya"],
     "en": "One person or company may have only one account. A document number already used by another account is refused, "
           "and a suspended or banned person cannot open a new account with the same document: send an appeal from the login page instead.",
     "rw": "Umuntu cyangwa ikigo bemerewe konti imwe gusa. Nimero y'icyangombwa isanzwe ikoreshwa n'indi konti ntiyemerwa, kandi "
           "uwahagaritswe cyangwa wafungiwe ntashobora gufungura konti nshya akoresheje icyangombwa kimwe: ahubwo yohereze ubujurire ku rupapuro rwo kwinjira."},
    {"id": "export", "keys": ["export", "pdf", "png", "print", "download", "invoice", "kumanura", "gucapa"],
     "en": "Open a deal and press 'Export' to download it as a PDF or a PNG picture. It is a copy of the record, not a tax invoice.",
     "rw": "Fungura isezerano ukande 'Kumanura' kugira ngo urikure nka PDF cyangwa ifoto ya PNG. Ni kopi y'inyandiko, si fagitire y'imisoro."},
    {"id": "sms", "keys": ["sms", "ussd", "offline", "internet", "basic phone", "telefoni isanzwe", "murandasi"],
     "en": "Akera needs an internet connection. Alerts come as a sound and a phone notification while the site is open, "
           "and by email when it is closed. SMS and USSD are being studied for a later version.",
     "rw": "Akera ikenera murandasi. SMS na USSD birimo kwigwa ngo bizaze mu verisiyo izakurikira."},
    {"id": "authorities", "keys": ["police", "polisi", "rib", "crime", "icyaha", "fraud", "scam", "scammed", "scammer", "natekewe", "batekeye", "nibwe", "banyibye", "uburiganya", "abatekamutwe",
                                   "ubujura", "stolen", "hacked", "hack", "authorities", "government", "leta", "ncsa", "rica", 
                                   "112", "was hacked", "been hacked", "natekewe umutwe", "nibwe amafaranga", "who do i call"],
     "en": "Tell Akera first, immediately: press 'Report' on the deal or on the person's profile (choose 'Scam or "
           "fraud' or 'Harassment'), or use Help > Feedback if your account was taken over. We look at scams and threats "
           "first, suspend the account, keep the evidence and, when it is a crime, report it to the authorities (for example "
           "RIB or NCSA) ourselves and work with them. You do not have to collect the evidence alone. Only if someone's life "
           "or health is in danger right now, call the Police on 112 first, then tell us. Nobody from Akera will ever "
           "ask for your PIN, password or a code.",
     "rw": "Banza ubimenyeshe Akera ako kanya: kanda 'Tanga ikirego' ku isezerano cyangwa ku mwirondoro w'uwo muntu "
           "(hitamo 'Uburiganya' cyangwa 'Kubangamira'), cyangwa ukoreshe Ubufasha > Feedback niba konti yawe yinjiriwe. "
           "Uburiganya n'iterabwoba tubyitaho mbere, tugahagarika konti, tukabika ibimenyetso, kandi iyo ari icyaha "
           "tubimenyesha inzego zibishinzwe (urugero RIB cyangwa NCSA) ubwacu tugafatanya na zo. Ntugomba gukusanya "
           "ibimenyetso wenyine. Igihe ubuzima bw'umuntu buri mu kaga ako kanya gusa, banza uhamagare Polisi kuri 112, "
           "hanyuma utumenyeshe. Nta muntu wa Akera uzigera agusaba PIN, ijambo ry'ibanga cyangwa kode."},
    {"id": "inka_corner", "keys": ['community', 'community post', 'farm photo', 'photo of my farm', 'amazina', 'ibyivugo', 'umugani', 'imigani', 'sayings', 'poem', 'share'],
     "en": "Open Community (on your Home page, or /community.html) and press 'Share something': a farming tip, a photo of your farm, amazina y'inka, ibyivugo, a saying or farm words. Posts are public: people without an account see your first name, role and district. You can delete your post at any time.",
     "rw": "Fungura 'Umuryango' (ku rupapuro rw'ibanze, cyangwa /community.html) ukande 'Sangiza ikintu': inama y'ubuhinzi, ifoto y'umurima wawe, amazina y'inka, ibyivugo, umugani cyangwa amagambo y'ubuhinzi. Ibyo ushyizeho bibonwa na bose: abatafite konti babona izina ryawe rya mbere, uruhare n'akarere. Ushobora kubisiba igihe icyo ari cyo cyose."},
]

FALLBACK = {
    "en": "I am not sure about that. Try asking about payments, bookings, quality checks, passwords, verification, "
          "drivers, or your account. You can also send a message to the team in 'Help > Feedback'.",
    "rw": "Ntabwo mbizi neza. Gerageza kubaza ku kwishyura, gutumiza, igipimo cy'ubuziranenge, ijambo ry'ibanga, kwemezwa, "
          "abashoferi cyangwa konti yawe. Ushobora no kohereza ubutumwa ku itsinda muri 'Ubufasha > Ibitekerezo'.",
}


def _words(text):
    return set(re.findall(r"[a-z0-9']+", text.lower()))


def best_match(question):
    q = question.lower()
    words = _words(q)
    best, score = None, 0
    for item in FAQ:
        s = 0
        for k in item["keys"]:
            if " " in k:
                s += 2 if k in q else 0
            elif k in words:
                s += 2
            elif len(k) >= 5 and k in q:
                s += 1
        if s > score:
            best, score = item, s
    return best, score


def suggestions(lang):
    pick = ["pay", "booking", "password", "verify"]
    labels = {"en": {"pay": "How do I get paid?", "booking": "Why did my booking expire?", "password": "I forgot my password",
                     "verify": "How do I get verified?"},
              "rw": {"pay": "Nishyurwa nte?", "booking": "Kuki itumiza ryanjye ryarangiye?", "password": "Nibagiwe ijambo ry'ibanga",
                     "verify": "Nemezwa nte?"}}
    return [labels[lang][p] for p in pick]
