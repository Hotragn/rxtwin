"""Print the author, version, effective date and every establishment an SPL file names.

Usage: python3 -I research/spl_estab.py FILE.xml [FILE.xml ...]
Research scratch, used to re-check the opening case by hand. Not product code.
"""
import sys
import xml.etree.ElementTree as ET

NS = "{urn:hl7-org:v3}"


def text_of(el, path):
    found = el.find(path)
    return found.get("value") if found is not None and found.get("value") else (found.text if found is not None else None)


def ids(org):
    return [i.get("extension") for i in org.findall(f"{NS}id") if i.get("root") == "1.3.6.1.4.1.519.1"]


def main(paths):
    for p in paths:
        root = ET.parse(p).getroot()
        print(f"== {p}")
        print("  setId", root.find(f"{NS}setId").get("root"),
              "version", root.find(f"{NS}versionNumber").get("value"),
              "effective", root.find(f"{NS}effectiveTime").get("value"))
        author = root.find(f".//{NS}author/{NS}assignedEntity/{NS}representedOrganization")
        if author is not None:
            print("  labeler:", author.findtext(f"{NS}name"), "DUNS", ids(author))
        # An establishment is the assignedOrganization that sits next to <performance>
        # elements inside the same assignedEntity. Reading performance from the
        # entity, not with a deep search from the org, keeps the parent registrant
        # from inheriting its child's operations.
        for ent in root.iter(f"{NS}assignedEntity"):
            perf = ent.findall(f"{NS}performance")
            org = ent.find(f"{NS}assignedOrganization")
            if not perf or org is None:
                continue
            acts = [a for p in perf for a in p.iter(f"{NS}actDefinition")]
            ops = sorted({a.find(f"{NS}code").get("displayName") for a in acts
                          if a.find(f"{NS}code") is not None})
            prods = sorted({c.get("code") for a in acts
                            for c in a.iter(f"{NS}code") if c.get("codeSystem") == "2.16.840.1.113883.6.69"})
            print("  establishment:", org.findtext(f"{NS}name"), "DUNS", ids(org), "ops", ops, "ndcs", prods)
        ndcs = sorted({c.get("code") for c in root.iter(f"{NS}code")
                       if c.get("codeSystem") == "2.16.840.1.113883.6.69"})
        print("  ndcs on label:", ndcs)


if __name__ == "__main__":
    main(sys.argv[1:])
