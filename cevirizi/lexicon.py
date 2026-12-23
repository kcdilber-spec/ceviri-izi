"""Sürümlü, küçük ve açık işaret listesi. Eşleşme bir anlam hükmü değildir.

Türkçe kalıplar küçük harfli metinde, ek zinciriyle aranır. Liste kapsamlı
değildir; bulunmayan öge "sorun yok" anlamına gelmez.
"""
# Ad çekimi: çoğul, iyelik, hâl, ilgi, ek-fiil. Ünlü uyumu denetlenmez.
TR_SUFFIX = (r"(?:l[ae]r)?"
             r"(?:s[ıiuü]|[ıiuü]m[ıiuü]z|[ıiuü]n[ıiuü]z|m[ıiuü]z|n[ıiuü]z|l[ae]r[ıi]|[ıiuü]m|[ıiuü]n|m|n|[ıiuü])?"
             r"(?:y[ae]|y[ıiuü]|n?[dt][ae]n?|n[ıiuü]n|[ıiuü]n|y?l[ae]|n[ae]|n[ıiuü]|[ae])?"
             r"(?:ki)?(?:y?d[ıiuü]|y?m[ıiuü]ş|d[ıiuü]r)?")

def tr(stem):
    return r"(?<!\w)(?:" + stem + r")" + TR_SUFFIX + r"(?!\w)"

def en(words):
    return r"(?<![\w-])(?:" + words + r")(?![\w-])"

# Her kavram: TR tetik, EN tetik (EN→TR için), hedefte aranacak karşılık sınıfları.
# aktarım = ödünçleme/yerleşik ad; genel = üst kavram; ikame = hedef kültür ögesi.
def concept(key, group, function, tr_stem, en_words=None, *, borrow=None, general=None, substitute=None,
            general_tr=None, signals=None):
    return {"key": key, "group": group, "function": function,
            "tr": tr(tr_stem), "en": en(en_words) if en_words else None,
            "borrow": en(borrow) if borrow else None,
            "general": en(general) if general else None,
            "substitute": en(substitute) if substitute else None,
            "general_tr": tr(general_tr) if general_tr else None,
            "signals": signals or {}}

CONCEPTS = [
    concept("aşure", "kültürel_nesne_ritüel", "yemek", "aşure", r"ashura pudding|ashure|noah[’']s pudding",
            borrow=r"ashure|aşure|noah[’']s pudding|ashura pudding", general=r"desserts?|sweets?|pudding|food|dish",
            general_tr=r"tatlı|yemek",
            signals={"tr": {r"dağıt|komşu|pişir|kazan|muharrem": "paylaşım/anma uygulaması bağlamı"},
                     "en": {r"neighbou?r|shared|handed|muharram|cauldron": "paylaşım/anma uygulaması bağlamı"}}),
    concept("lokum", "kültürel_nesne_ritüel", "yemek", "lokum", r"turkish delight|lokum",
            borrow=r"turkish delight|lokum", general=r"sweets?|cand(?:y|ies)", general_tr="şeker|tatlı"),
    concept("baklava", "kültürel_nesne_ritüel", "yemek", "baklava", r"baklava",
            borrow=r"baklava", general=r"desserts?|pastr(?:y|ies)|sweets?"),
    concept("börek", "kültürel_nesne_ritüel", "yemek", "böre[kğ]", r"b[oö]rek",
            borrow=r"b[oö]reks?", general=r"pastr(?:y|ies)|pies?"),
    concept("helva", "kültürel_nesne_ritüel", "yemek", "helva", r"halva|helva",
            borrow=r"halva|helva", general=r"desserts?|sweets?"),
    concept("simit", "kültürel_nesne_ritüel", "yemek", "simit", r"simit",
            borrow=r"simits?", general=r"bread|rolls?|pretzels?|bagels?"),
    concept("rakı", "kültürel_nesne_ritüel", "yemek", "rakı", r"rak[ıi]",
            borrow=r"rak[ıi]", general=r"drinks?|liquor|booze"),
    concept("kına_gecesi", "kültürel_nesne_ritüel", "ritüel", "kına gece", r"henna night",
            borrow=r"henna night|k[ıi]na(?: night)?", substitute=r"hen (?:night|party|do)|bachelorette(?: party)?",
            general=r"party|celebration|ceremony"),
    concept("bayram", "kültürel_nesne_ritüel", "ritüel", "bayram", r"eid(?: al-fitr| al-adha)?|bayram",
            borrow=r"eid(?: al-fitr| al-adha)?|bayram", substitute=r"christmas|easter|thanksgiving",
            general=r"holidays?|festivals?|feasts?"),
    concept("mevlit", "kültürel_nesne_ritüel", "ritüel", "mevl[iu][td]|mevlid", r"mawlid|mevl[iu][td]",
            borrow=r"mawlid|mevl[iu][td]", substitute=r"mass|wake", general=r"prayer gathering|ceremony|memorial"),
    concept("iftar", "kültürel_nesne_ritüel", "ritüel", "iftar", r"iftar",
            borrow=r"iftar", general=r"dinner|supper|meal"),
    concept("sünnet_töreni", "kültürel_nesne_ritüel", "ritüel", "sünnet düğün", r"circumcision (?:feast|ceremony|party)",
            borrow=r"circumcision", general=r"party|celebration|ceremony"),
    concept("nazar", "kültürel_nesne_ritüel", "inanç", "nazar", r"evil eye",
            borrow=r"evil eye|nazar", general=r"bad luck|envy", general_tr="kem göz|uğursuzluk"),
    concept("türbe", "kültürel_nesne_ritüel", "inanç", "türbe", r"shrine|t[uü]rbe",
            borrow=r"shrine|t[uü]rbe|mausoleum", general=r"tomb|grave|building"),
    concept("dinî_kalıp_söz", "kültürel_nesne_ritüel", "inanç", "inşallah|maşallah|hamdolsun", None,
            borrow=r"inshallah|mashallah", general=r"god willing|hopefully|thank god|god bless"),
    concept("unvan_tarihî", "kültürel_nesne_ritüel", "tarih", "paşa|efendi|ağa", r"pasha|effendi|agha",
            borrow=r"pasha|effendi|agha|aga", general=r"sir|master|general|lord"),
    # 0.4 adayları (uzman gözden geçirmesi bekliyor).
    concept("türk_kahvesi", "kültürel_nesne_ritüel", "yemek", "türk kahve", r"turkish coffee",
            borrow=r"turkish coffee", general=r"coffee"),
    concept("dolma_sarma", "kültürel_nesne_ritüel", "yemek", "dolma|sarma", r"dolmas?|sarmas?",
            borrow=r"dolmas?|sarmas?", general=r"stuffed (?:peppers?|leaves|vine leaves|grape leaves)|dish(?:es)?"),
    concept("mantı", "kültürel_nesne_ritüel", "yemek", "mantı", r"mant[ıi]",
            borrow=r"mant[ıi]", general=r"dumplings?|ravioli|pasta"),
    concept("ayran", "kültürel_nesne_ritüel", "yemek", "ayran", r"ayran",
            borrow=r"ayran", general=r"yogh?urt drink|buttermilk|drinks?"),
    concept("semaver", "kültürel_nesne_ritüel", "nesne", "semaver", r"samovars?",
            borrow=r"samovars?|semaver", general=r"urns?|kettles?|teapots?"),
    concept("tespih", "kültürel_nesne_ritüel", "nesne", "tesbih|tespih", r"prayer beads|worry beads|tesbih",
            borrow=r"tesbih|tespih", substitute=r"rosar(?:y|ies)", general=r"beads"),
    concept("seccade", "kültürel_nesne_ritüel", "nesne", "seccade", r"prayer (?:rug|mat)s?",
            borrow=r"prayer (?:rug|mat)s?|seccade", general=r"rugs?|carpets?|mats?"),
    concept("hamam", "kültürel_nesne_ritüel", "nesne", "hamam", r"hamm?ams?|turkish baths?",
            borrow=r"hamm?ams?|turkish baths?", substitute=r"saunas?|spas?", general=r"bath(?:house)?s?"),
    concept("mahalle", "kültürel_nesne_ritüel", "kültürel_gönderge", "mahalle", r"mahalle",
            borrow=r"mahalle", general=r"neighbou?rhoods?|quarters?|distric?ts?|streets?"),
    concept("konak", "kültürel_nesne_ritüel", "kültürel_gönderge", "kona[kğ]", r"konak",
            borrow=r"konak", general=r"mansions?|villas?|houses?"),
    concept("kahvehane", "kültürel_nesne_ritüel", "kültürel_gönderge", "kahvehane|kıraathane", r"coffee ?houses?",
            borrow=r"coffee ?houses?|kahvehane", substitute=r"pubs?|bars?", general=r"caf[eé]s?"),
    concept("kurban", "kültürel_nesne_ritüel", "ritüel", "kurban", r"kurban|eid al-adha",
            borrow=r"kurban|eid al-adha", general=r"sacrifices?|offerings?"),
    concept("kız_isteme", "kültürel_nesne_ritüel", "ritüel", "kız iste(?:me|mek|meye|meğe)", r"ask(?:ed|ing)? for (?:her|the girl[’']s) hand",
            borrow=r"ask(?:ed|ing)? for (?:her|the girl[’']s) hand", substitute=r"propos(?:al|ed|e)",
            general=r"engagement|visit"),
    concept("sahur", "kültürel_nesne_ritüel", "ritüel", "sahur", r"suhoor|sahur",
            borrow=r"suhoor|sahur", general=r"breakfast|(?:pre-dawn|early) meal"),
    concept("kısmet", "kültürel_nesne_ritüel", "inanç", "kısmet", r"kismet",
            borrow=r"kismet", general=r"fate|destiny|luck"),
    concept("muska", "kültürel_nesne_ritüel", "inanç", "muska", r"amulets?|talismans?",
            borrow=r"amulets?|talismans?|muska", general=r"charms?"),
    concept("hacı", "kültürel_nesne_ritüel", "tarih", "hacı", r"hajj?is?|hadji",
            borrow=r"hajj?i|hadji", general=r"pilgrims?"),
    concept("hoca", "kültürel_nesne_ritüel", "tarih", "hoca", r"hodja|hoja",
            borrow=r"hodja|hoja", general=r"teachers?|imams?|preachers?|masters?"),
    concept("kadı", "kültürel_nesne_ritüel", "tarih", "kadı", r"[ckq]adis?",
            borrow=r"[ckq]adi", general=r"judges?"),
    # 0.4 ikinci dalga adayları (uzman gözden geçirmesi bekliyor).
    concept("lahmacun", "kültürel_nesne_ritüel", "yemek", "lahmacun", r"lahmacun",
            borrow=r"lahmacuns?", substitute=r"pizzas?", general=r"flatbreads?|bread"),
    concept("pide", "kültürel_nesne_ritüel", "yemek", "pide", r"pide",
            borrow=r"pides?", substitute=r"pizzas?", general=r"flatbreads?|bread"),
    concept("tarhana", "kültürel_nesne_ritüel", "yemek", "tarhana", r"tarhana",
            borrow=r"tarhana", general=r"soups?"),
    concept("gözleme", "kültürel_nesne_ritüel", "yemek", "gözleme", r"g[oö]zleme",
            borrow=r"g[oö]zlemes?", substitute=r"cr[eê]pes?|pancakes?", general=r"flatbreads?|pastr(?:y|ies)"),
    concept("salep", "kültürel_nesne_ritüel", "yemek", "salep", r"salep|sahlab",
            borrow=r"salep|sahlab", general=r"hot (?:milk )?drinks?|drinks?"),
    concept("boza", "kültürel_nesne_ritüel", "yemek", "boza", r"boza",
            borrow=r"boza", general=r"drinks?|beverages?"),
    concept("şerbet", "kültürel_nesne_ritüel", "yemek", "şerbet", r"sherbets?|sharbat",
            borrow=r"sherbets?|sharbat|şerbet", general=r"syrups?|drinks?|juices?"),
    concept("nargile", "kültürel_nesne_ritüel", "nesne", "nargile", r"nargile|hookahs?|water ?pipes?",
            borrow=r"nargile|hookahs?|narghiles?|shishas?|water ?pipes?", general=r"pipes?"),
    concept("kilim", "kültürel_nesne_ritüel", "nesne", "kilim", r"kilims?",
            borrow=r"kilims?", general=r"rugs?|carpets?|mats?"),
    concept("mangal", "kültürel_nesne_ritüel", "nesne", "mangal", r"mangal|braziers?",
            borrow=r"mangal|braziers?", substitute=r"barbecues?|bbq|grills?", general=r"stoves?|heaters?|fires?"),
    concept("çeyiz", "kültürel_nesne_ritüel", "kültürel_gönderge", "çeyiz", r"trousseaus?|dowr(?:y|ies)|bottom drawer|hope chest",
            borrow=r"trousseaus?|dowr(?:y|ies)", substitute=r"bottom drawer|hope chest", general=r"belongings|things|linens?"),
    concept("hıdrellez", "kültürel_nesne_ritüel", "ritüel", "h[ıi]d[ıi]?rellez", r"h[ıi]d[ıi]?rellez",
            borrow=r"h[ıi]d[ıi]?rellez", substitute=r"may ?day", general=r"spring (?:festival|feast|celebration)|festival"),
    concept("nevruz", "kültürel_nesne_ritüel", "ritüel", "nevruz|nevroz", r"nowruz|norouz|nevruz",
            borrow=r"nowruz|norouz|nevruz|newroz", general=r"new year|spring (?:festival|celebration)|festival"),
    concept("kandil", "kültürel_nesne_ritüel", "ritüel", "kandil gece", r"kandil",
            borrow=r"kandil", general=r"holy night|religious (?:holiday|night)|night"),
    concept("adak", "kültürel_nesne_ritüel", "inanç", "ada[kğ]", r"votive offerings?",
            borrow=r"votive offerings?|adak", general=r"vows?|offerings?|promises?"),
    concept("unvan_saray", "kültürel_nesne_ritüel", "tarih", "sadrazam|padişah", r"grand viziers?|padishahs?",
            borrow=r"grand viziers?|sadrazam|padishahs?|padişah", substitute=r"prime ministers?|kings?|emperors?",
            general=r"sultans?|rulers?|ministers?"),
    # 0.4 üçüncü dalga adayları (uzman gözden geçirmesi bekliyor).
    concept("kebap", "kültürel_nesne_ritüel", "yemek", "keba[pb]", r"kebabs?|kebap",
            borrow=r"kebabs?|kebap|kabobs?", general=r"grilled meat|meat|roast"),
    concept("köfte", "kültürel_nesne_ritüel", "yemek", "köfte", r"k[oö]fte",
            borrow=r"k[oö]ftes?", general=r"meatballs?|patt(?:y|ies)|burgers?"),
    concept("kaymak", "kültürel_nesne_ritüel", "yemek", "kayma[kğ]", r"kaymak",
            borrow=r"kaymak", substitute=r"clotted cream", general=r"cream"),
    concept("pekmez", "kültürel_nesne_ritüel", "yemek", "pekmez", r"pekmez|grape molasses",
            borrow=r"pekmez|grape molasses", substitute=r"treacle|maple syrup", general=r"molasses|syrup"),
    concept("sucuk", "kültürel_nesne_ritüel", "yemek", "sucu[kğ]", r"sucuk|sujuk",
            borrow=r"sucuk|sujuk", substitute=r"pepperoni|chorizo|salami", general=r"sausages?"),
    concept("pastırma", "kültürel_nesne_ritüel", "yemek", "pastırma", r"pastirma|basturma",
            borrow=r"past[ıi]rma|basturma", substitute=r"pastrami|bacon|ham", general=r"cured meat|dried meat|meat"),
    concept("künefe", "kültürel_nesne_ritüel", "yemek", "künefe", r"k[uü]nefe|kn[ae]f[eh]h?",
            borrow=r"k[uü]nefe|kn[ae]f[eh]h?", general=r"desserts?|pastr(?:y|ies)|sweets?"),
    concept("şalvar", "kültürel_nesne_ritüel", "nesne", "şalvar", r"shalwars?|salwars?",
            borrow=r"shalwars?|salwars?|şalvar", substitute=r"harem pants|pyjamas?|pajamas?",
            general=r"(?:baggy )?trousers|pants"),
    concept("fes", "kültürel_nesne_ritüel", "nesne", "fes", r"fez(?:zes)?",
            borrow=r"fez(?:zes)?", general=r"hats?|caps?"),
    concept("sedir", "kültürel_nesne_ritüel", "nesne", "sedir", r"divans?",
            borrow=r"divans?|sedir", substitute=r"couch(?:es)?|sofas?", general=r"benches|bench|seats?"),
    concept("cumba", "kültürel_nesne_ritüel", "kültürel_gönderge", "cumba", r"oriels?|bay windows?",
            borrow=r"cumba|oriel(?: windows?)?", substitute=r"bay windows?", general=r"windows?|balcon(?:y|ies)"),
    concept("yalı", "kültürel_nesne_ritüel", "kültürel_gönderge", "yalı", r"yal[ıi]",
            borrow=r"yal[ıi]", general=r"waterside (?:mansion|house|villa)s?|mansions?|villas?|houses?"),
    concept("bedesten", "kültürel_nesne_ritüel", "kültürel_gönderge", "bedesten|kapalıçarşı", r"bedesten|grand bazaar|covered (?:bazaar|market)",
            borrow=r"bedesten|grand bazaar|covered (?:bazaar|market)", substitute=r"shopping (?:mall|centre|center)s?|malls?",
            general=r"bazaars?|markets?"),
    concept("kervansaray", "kültürel_nesne_ritüel", "kültürel_gönderge", "kervansaray|kervan saray", r"caravanserai|caravansary",
            borrow=r"caravanserai|caravansary|kervansaray", substitute=r"motels?|hotels?", general=r"inns?|hostels?"),
    concept("cenaze_namazı", "kültürel_nesne_ritüel", "ritüel", "cenaze namaz", r"funeral prayers?|janazah?",
            borrow=r"janazah?(?: prayer)?|funeral prayers?", substitute=r"requiem|mass", general=r"funeral|service|ceremony"),
    concept("asker_uğurlama", "kültürel_nesne_ritüel", "ritüel", "asker uğurlama", r"send-?off",
            borrow=r"asker u[gğ]urlama", substitute=r"farewell party|leaving do", general=r"send-?offs?|farewells?|part(?:y|ies)"),
    concept("lohusa", "kültürel_nesne_ritüel", "ritüel", "lohusa|loğusa", r"lohusa",
            borrow=r"lohusa|lo[gğ]usa", general=r"new mothers?|mothers?|confinement"),
    concept("kurşun_dökme", "kültürel_nesne_ritüel", "inanç", "kurşun dök\\w*", r"lead[- ]pouring",
            borrow=r"lead[- ]pouring", substitute=r"fortune[- ]telling", general=r"rituals?|ceremon(?:y|ies)"),
    concept("dilek_ağacı", "kültürel_nesne_ritüel", "inanç", "dilek ağac", r"wishing trees?",
            borrow=r"wishing trees?", general=r"trees?"),
    concept("derviş", "kültürel_nesne_ritüel", "tarih", "derviş", r"dervish(?:es)?",
            borrow=r"dervish(?:es)?|derviş", substitute=r"monks?|friars?", general=r"holy m[ae]n|mystics?|ascetics?"),
    concept("yeniçeri", "kültürel_nesne_ritüel", "tarih", "yeniçeri", r"janiss?aries|janiss?ary",
            borrow=r"janiss?ar(?:y|ies)|yeniçeri", general=r"soldiers?|infantry|guards?"),
    concept("molla", "kültürel_nesne_ritüel", "tarih", "molla", r"mullahs?|mollas?",
            borrow=r"mullahs?|mollas?", substitute=r"priests?|vicars?", general=r"clerics?|scholars?|preachers?"),
]

# EN→TR yönünde yalnız hedefte görülürse "ekleme/yerlileştirme adayı" sayılmak için kullanılır.
KIN = {
    "abla": {"en": r"(?:older |elder |big )?sister|sis", "kind": "akrabalık"},
    "abi|ağabey": {"en": r"(?:older |elder |big )?brother|bro", "kind": "akrabalık"},
    "teyze": {"en": r"aunt(?:ie|y)?", "kind": "akrabalık"},
    "hala": {"en": r"aunt(?:ie|y)?", "kind": "akrabalık"},
    "amca": {"en": r"uncle", "kind": "akrabalık"},
    "dayı": {"en": r"uncle", "kind": "akrabalık"},
    "yenge": {"en": r"sister-in-law|aunt(?:ie|y)?", "kind": "akrabalık"},
    "enişte": {"en": r"brother-in-law|uncle", "kind": "akrabalık"},
    "bacanak": {"en": r"brother-in-law", "kind": "akrabalık"},
    # 0.4 adayları: Türkçedeki ayrım İngilizcede çoğu kez tek sözcüğe iner.
    "anneanne|babaanne": {"en": r"grand(?:mother|ma|mom|mum)|granny|nan(?:a|na)?", "kind": "akrabalık"},
    "dede": {"en": r"grand(?:father|pa|dad)|grandad", "kind": "akrabalık"},
    "görümce|baldız|elti": {"en": r"sister-in-law", "kind": "akrabalık"},
    "kayınbirader": {"en": r"brother-in-law", "kind": "akrabalık"},
    "kaynana|kayınvalide": {"en": r"mother-in-law", "kind": "akrabalık"},
    "kayınpeder": {"en": r"father-in-law", "kind": "akrabalık"},
    "torun": {"en": r"grand(?:child|children|son|daughter)s?", "kind": "akrabalık"},
}
EN_KIN = en(r"aunt(?:ie|y)?|uncle|(?:older |elder |big )?(?:sister|brother)|sis|bro|(?:sister|brother|mother|father)-in-law"
            r"|grand(?:mother|ma|mom|mum|father|pa|dad|child|children|son|daughter)s?|granny|grandad")
TR_KIN_ANY = tr("abla|abi|ağabey|teyze|hala|amca|dayı|yenge|enişte|bacanak|kardeş"
                "|anneanne|babaanne|dede|görümce|baldız|elti|kayınbirader|kaynana|kayınvalide|kayınpeder|torun")

# Kalıp ifadeler. Karşılığın işlevi sözlükten çıkarılamaz; yalnız inceleme sorusu açılır.
FORMULAS = {
    "tr": {r"eline sağlık|ellerine sağlık|elinize sağlık": "emek takdiri",
           r"geçmiş olsun": "iyi dilek (hastalık/sıkıntı)",
           r"kolay gelsin": "iyi dilek (çalışana)",
           r"başın(?:ız)? sağ olsun": "başsağlığı",
           r"gözün(?:üz)? aydın": "sevinç paylaşımı",
           r"damlaya damlaya göl olur": "atasözü",
           r"armut piş ağzıma düş": "deyim",
           r"afiyet olsun": "iyi dilek (yemek)",
           r"hayırlı olsun": "kutlama/iyi dilek",
           r"allah rahmet eylesin|nur içinde yatsın": "başsağlığı (dinî kalıp)",
           r"sıhhatler olsun": "iyi dilek (yıkanma/tıraş sonrası)",
           r"güle güle kullan": "iyi dilek (yeni eşya)",
           r"üzümünü ye,? bağını sorma": "atasözü",
           r"kervan yolda düzülür": "atasözü",
           r"kusura bakma(?:yın|yınız)?": "özür kalıbı",
           r"ağzına sağlık|ağzınıza sağlık": "takdir (söz/yemek)",
           r"allah kavuştursun": "iyi dilek (ayrılık)",
           r"çok yaşa": "iyi dilek (hapşırık)",
           r"hayırlısı(?: olsun)?": "iyi dilek (belirsiz sonuç)",
           r"iti an,? çomağı hazırla": "atasözü",
           r"ellerin(?:ize)? dert görmesin": "emek takdiri",
           r"allah'?a emanet ol": "iyi dilek (vedalaşma)",
           r"bereketli olsun": "iyi dilek (kazanç/sofra)",
           r"nazar değmesin": "nazar kalıbı",
           r"sakla samanı,? gelir zamanı": "atasözü",
           r"ayağını yorganına göre uzat": "atasözü"},
    "en": {r"break a leg": "deyim: iyi şans dileği",
           r"piece of cake": "deyim: kolaylık",
           r"raining cats and dogs": "deyim: sağanak",
           r"kick(?:ed)? the bucket": "deyim: ölüm (hafifseyici)",
           r"bless you": "iyi dilek kalıbı",
           r"speak of the devil": "deyim: söz edilen kişinin gelişi",
           r"once in a blue moon": "deyim: çok seyrek",
           r"cost(?:s|ing)? an arm and a leg": "deyim: çok pahalı",
           r"spill(?:ed|ing)? the beans": "deyim: sır açma",
           r"bit(?:e|es|ing) the bullet": "deyim: katlanmak",
           r"under the weather": "deyim: hafif hasta",
           r"let(?:s|ting)? the cat out of the bag": "deyim: sır açma",
           r"(?:it'?s|it is) all greek to me": "deyim: anlaşılmazlık",
           r"the ball is in (?:your|his|her|their|my|our) court": "deyim: sıra karşı tarafta",
           r"beat(?:ing|s)? around the bush": "deyim: lafı dolandırmak",
           r"hit(?:s|ting)? the sack": "deyim: yatmak",
           r"when pigs fly": "deyim: asla"},
}

HOSPITALITY = {
    "strong": {"tr": r"başım(?:ın|ızın) üstünde yeri(?:n|niz) var|kendi ev(?:in|iniz) gibi",
               "en": r"make yourself at home|be my guest|my house is your house"},
    "weak": {"tr": r"(?<!\w)buyu?r(?:un|unuz|run)?(?!\w)",
             "en": r"(?<!\w)come (?:on )?in(?!\w)"},
    "offer": {"tr": r"(?<!\w)(?:koyayım|hazırlayayım|getireyim|aç mısın|aç mısınız|yemeden (?:git|bırakm)\w*)",
              "en": r"(?<!\w)(?:let me (?:make|get|bring)|are you hungry|you must eat|stay for)"},
    "guest": {"tr": r"(?<!\w)(?:kapı\w*|misafir\w*|konu[kğ]\w*|hoş geldin\w*|evimiz\w*|sofra\w*)",
              "en": r"(?<!\w)(?:door\w*|guests?|visitors?|welcome|our home|the table)"},
}

MODALITY = {
    "tr": r"(?<!\w)(?:sanırım|galiba|belki|herhalde|meğer|sözüm ona)(?!\w)|\w+(?:m[ıiuü]ş)(?!\w)",
    "en": r"(?<!\w)(?:maybe|perhaps|probably|apparently|supposedly|seemed|seems|might|i think|i guess)(?!\w)",
}
# Sınır turunda görülen yanlış eşleşmeler (küçük harfli metin üzerinde).
EXCLUDE = {
    "unvan_tarihî": r"efendim",
    "nazar": r"nazar(?:ım|ımız)?(?:da|ca)|nazarında",
    "hoca": r"hocam(?:ız)?|hocalarım(?:ız)?",  # bugünkü öğretmen/akademisyen hitabı
}
# Eşleşmenin hemen ardından gelirse kavram sayılmayan sözler (küçük harfli metin üzerinde).
EXCLUDE_AFTER = {
    "kurban": r"\s+ol(?:ay[ıi]m|ur|sun|dugum|duğum)",  # "kurban olayım" gibi sevgi sözleri
}
# Eşleşmenin hemen önünde gelirse kavram sayılmayan sözler (küçük harfli metin üzerinde).
EXCLUDE_BEFORE = {
    "dolma_sarma": r"(?:yara\w*|kol\w*|bacağ\w*|ayağ\w*|el\w*|baş\w*|bandaj\w*|sargı\w*|bez\w*)\s+$",  # sarmak fiili
}
# Akrabalık sözcüğünün ardından gelirse kart açılmayan özel adlar.
KIN_EXCLUDE_AFTER = {
    "dede": r"\s+korkut",
}
NOT_MODAL = {"gümüş", "yemiş", "kamış", "yemişi"}
PERSON_TITLE_AFTER = r"\s+(?:[Bb]ey|[Hh]anım)(?!\w)"
EN_GENDERED = r"(?<!\w)(?:he|she|him|her|his|hers|himself|herself)(?!\w)"
EN_GENDER_NOUN = r"(?<!\w)(?:man|woman|boy|girl|mother|father|sister|brother|aunt|uncle|mr|mrs|miss|lady)(?!\w)"
TR_PRONOUN = r"(?<!\w)(?:o|onu|ona|onun|onda|ondan|onunla|kendisi\w*)(?!\w)"
TR_GENDER_NOUN = tr("adam|kadın|oğlan|kız|anne|baba|abla|abi|ağabey|teyze|hala|amca|dayı|bey|hanım")
