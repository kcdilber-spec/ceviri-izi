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
}
EN_KIN = en(r"aunt(?:ie|y)?|uncle|(?:older |elder |big )?(?:sister|brother)|sis|bro|(?:sister|brother)-in-law")
TR_KIN_ANY = tr("abla|abi|ağabey|teyze|hala|amca|dayı|yenge|enişte|bacanak|kardeş")

# Kalıp ifadeler. Karşılığın işlevi sözlükten çıkarılamaz; yalnız inceleme sorusu açılır.
FORMULAS = {
    "tr": {r"eline sağlık|ellerine sağlık|elinize sağlık": "emek takdiri",
           r"geçmiş olsun": "iyi dilek (hastalık/sıkıntı)",
           r"kolay gelsin": "iyi dilek (çalışana)",
           r"başın(?:ız)? sağ olsun": "başsağlığı",
           r"gözün(?:üz)? aydın": "sevinç paylaşımı",
           r"damlaya damlaya göl olur": "atasözü",
           r"armut piş ağzıma düş": "deyim"},
    "en": {r"break a leg": "deyim: iyi şans dileği",
           r"piece of cake": "deyim: kolaylık",
           r"raining cats and dogs": "deyim: sağanak",
           r"kick(?:ed)? the bucket": "deyim: ölüm (hafifseyici)",
           r"bless you": "iyi dilek kalıbı"},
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
}
NOT_MODAL = {"gümüş", "yemiş", "kamış", "yemişi"}
PERSON_TITLE_AFTER = r"\s+(?:[Bb]ey|[Hh]anım)(?!\w)"
EN_GENDERED = r"(?<!\w)(?:he|she|him|her|his|hers|himself|herself)(?!\w)"
EN_GENDER_NOUN = r"(?<!\w)(?:man|woman|boy|girl|mother|father|sister|brother|aunt|uncle|mr|mrs|miss|lady)(?!\w)"
TR_PRONOUN = r"(?<!\w)(?:o|onu|ona|onun|onda|ondan|onunla|kendisi\w*)(?!\w)"
TR_GENDER_NOUN = tr("adam|kadın|oğlan|kız|anne|baba|abla|abi|ağabey|teyze|hala|amca|dayı|bey|hanım")
