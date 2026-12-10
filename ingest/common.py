"""Shared rules: NDC normalisation, ingredient keys, form class, registrant masking.

These follow the behind_the_label kill check (context/killchecks/behind_the_label/scripts/common.py and
build_universe.py), copied here so the product does not import from context/."""
import re

PAR = {"INTRAVENOUS", "INTRAMUSCULAR", "SUBCUTANEOUS", "INTRATHECAL", "EPIDURAL", "INTRADERMAL", "INTRAVITREAL",
       "INTRA-ARTERIAL", "INTRA-ARTICULAR", "INTRACAVERNOUS", "INTRACARDIAC", "INTRAOSSEOUS", "INTRAPERITONEAL",
       "INTRALESIONAL", "INTRAVENTRICULAR", "INTRASYNOVIAL", "INTRACAMERAL", "PERINEURAL", "INFILTRATION",
       "INTRACAVITARY", "INTRAPLEURAL", "INTRAVASCULAR", "SUBARACHNOID", "INTRAOCULAR", "INTRASPINAL",
       "INTRABURSAL", "INTRAMEDULLARY", "INTRACORONARY", "INTRAVESICAL", "SUBMUCOSAL", "INTRATYMPANIC",
       "INTRA-AMNIOTIC", "INTRACAUDAL", "INTRAEPIDERMAL", "INTRALYMPHATIC", "INTRAUTERINE", "RETROBULBAR",
       "SOFT TISSUE", "PERIARTICULAR", "INTRATUMORAL", "INTRADISCAL", "CAUDAL BLOCK", "NERVE BLOCK", "PARENTERAL",
       "EXTRACORPOREAL"}  # added: extracorporeal solutions (ACD-A, citrate) enter the blood path


def form_class(dosage_form, routes):
    """INJ for any parenteral route or an injection/infusion dosage form, ORAL_SOLID, else OTHER."""
    df = (dosage_form or "").upper()
    rs = {r.upper() for r in routes or []}
    if "INJECT" in df or "INFUSION" in df or (rs & PAR and "IMPLANT" not in df):
        return "INJ"
    if ("TABLET" in df or "CAPSULE" in df or "PILL" in df or "LOZENGE" in df) and (
            not rs or "ORAL" in rs or "SUBLINGUAL" in rs or "BUCCAL" in rs):
        return "ORAL_SOLID"
    return "OTHER"


SALT = re.compile(r"\b(HYDROCHLORIDE|HCL|SODIUM|POTASSIUM|CALCIUM|MAGNESIUM|SULFATE|SULPHATE|ACETATE|PHOSPHATE|"
                  r"CITRATE|TARTRATE|BITARTRATE|MALEATE|MESYLATE|BESYLATE|SUCCINATE|FUMARATE|BROMIDE|HYDROBROMIDE|"
                  r"CHLORIDE|NITRATE|LACTATE|GLUCONATE|DISODIUM|DIHYDRATE|MONOHYDRATE|TRIHYDRATE|HEMIHYDRATE|"
                  r"HEMIPENTAHYDRATE|HEPTAHYDRATE|PENTAHYDRATE|ANHYDROUS|"
                  r"HYCLATE|TROMETHAMINE|MEGLUMINE|DIPROPIONATE|PROPIONATE|VALERATE|CYPIONATE|ENANTHATE|DECANOATE|"
                  r"PALMITATE|PAMOATE|TOSYLATE|ESTOLATE|STEARATE|LYSINE|ARGININE|BENZOATE|OXALATE|SALICYLATE)\b")


HYDRATE = re.compile(r"\b(MONOHYDRATE|DIHYDRATE|TRIHYDRATE|HEMIHYDRATE|HEMIPENTAHYDRATE|HEPTAHYDRATE|PENTAHYDRATE|"
                     r"HEXAHYDRATE|SESQUIHYDRATE|ANHYDROUS)\b")


def norm_ing(name):
    """One active ingredient name to a moiety key (salt and hydrate words removed).
    openFDA's ", UNSPECIFIED FORM" marker and hydrate words go first, and TRISODIUM CITRATE is read as SODIUM
    CITRATE, so one solution does not split across keys by how a label spells the citrate salt. When removing
    salt words would leave nothing (SODIUM CITRATE, MAGNESIUM SULFATE), the whole salt name is the key."""
    s = (name or "").upper()
    s = re.sub(r",?\s*UNSPECIFIED( FORM)?\b", " ", s)
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"[^A-Z0-9 ]", " ", s)
    s = HYDRATE.sub(" ", s)
    s = re.sub(r"\bTRISODIUM CITRATE\b", "SODIUM CITRATE", " ".join(s.split()))
    full = " ".join(s.split())
    t = " ".join(SALT.sub(" ", full).split())
    return t if t else full


def ing_key(names):
    ks = sorted({norm_ing(n) for n in names if norm_ing(n)})
    return " + ".join(ks)


def ndc54(code):
    """Product NDC in any of 4-4, 5-3, 5-4 to the padded 5-4 form, e.g. 0942-0641 -> 00942-0641.
    Package NDCs (three segments) keep only the first two. Returns None for anything else."""
    if not code:
        return None
    parts = code.strip().split("-")
    if len(parts) < 2 or not parts[0].isdigit() or not parts[1].isdigit():
        return None
    lab, prod = parts[0], parts[1]
    if len(lab) > 5 or len(prod) > 4:
        return None
    return lab.zfill(5) + "-" + prod.zfill(4)


# A name counts as a company if one of its words is a company marker, or starts with a marker stem.
# Anything else may be a private person's name, so we store "(masked)". Whole words only: a substring test would
# pass "Susan" because it contains "usa".
CO_WORDS = {"inc", "llc", "ltd", "limited", "gmbh", "corp", "corporation", "co", "company", "sa", "srl", "spa",
            "ag", "plc", "lp", "bv", "nv", "kg", "pvt", "private", "dba", "sas", "ab", "as", "oy", "kk", "sro",
            "pte", "pty", "sdn", "bhd", "ulc", "lda", "sl", "spolka", "kft", "zao", "ooo", "jsc", "group",
            "holdings", "international", "industries", "enterprises", "partners", "products", "manufacturing",
            "solutions", "services", "technologies", "health", "healthcare", "medical", "sciences", "hospital",
            "university", "institute", "pharmacy", "drug", "drugs", "usa", "america", "global", "operating",
            "steriles", "lifesciences", "biologics", "biotech", "chemicals", "chemical", "therapeutics",
            "nutrition", "compounding", "outsourcing", "facility", "center", "centre", "foundation", "ltda", "sarl",
            "mbh", "sau", "hf", "cdmo", "incorporated", "llp", "se", "ad", "cv", "sirketi", "oxygen", "gases",
            "feed", "feeds", "exports", "logistics", "nutraceuticals", "kimya", "gyar", "fabrik", "formulations"}
CO_STEMS = ("pharm", "laborat", "lab", "biomed", "bioscien", "chemi", "farma", "industr", "manufactur",
            "medic", "scien", "therapeut", "technolog", "healthc", "corpor", "compan")


def is_company(name):
    low = (name or "").lower()
    if "a/s" in low:
        return True
    words = re.findall(r"[a-z0-9]+", low.replace(".", ""))
    return any(w in CO_WORDS or w.startswith(CO_STEMS) for w in words)


def _reviewed():
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reviewed_companies.txt")
    with open(path) as f:
        return {" ".join(x.split()).lower() for x in f if x.strip() and not x.startswith("#")}


REVIEWED = _reviewed()


def mask_name(name):
    """(name_to_store, masked). Masks names with no company marker that are not on the hand-reviewed list,
    since those may be private people."""
    n = " ".join((name or "").split())
    if n and (is_company(n) or n.lower() in REVIEWED):
        return n, False
    return "(masked)", True
