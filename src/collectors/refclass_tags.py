"""Business-model tags for the reference-class screen (research/direction_contest.md, section 1.3).

Tagged from company name and SEC SIC description only, before any growth path was looked at. Kept: software
or cloud infrastructure sold mainly to businesses. Every company not listed in KEEP is dropped with the
reason in DROP. Writes data/processed/refclass/members.csv.

Usage: uv run python -m src.collectors.refclass_tags
"""
import pandas as pd

from src.collectors.edgar_refclass import OUT

KEEP = {  # cik: short business description
    935036: "payments software for banks", 796343: "creative and document software", 1124804: "healthcare software",
    1013462: "engineering simulation software", 1897982: "industrial software", 769397: "design software",
    1650372: "collaboration software", 1786352: "SMB finance software", 1070235: "security software",
    877890: "virtualisation software", 1725057: "HR software", 804753: "healthcare software", 1477333: "cloud network services",
    1769628: "GPU cloud infrastructure", 1333513: "auto dealer software", 1261333: "e-signature software",
    1561550: "observability software", 814549: "insurance software", 1237746: "web hosting for small businesses",
    1579878: "design software", 1404655: "marketing and CRM software", 1835830: "marketing software", 1420302: "remote access software",
    701811: "chip design software", 1441816: "database software", 1002517: "speech software", 1618732: "hybrid cloud software",
    1002638: "content management software", 1660134: "identity software", 1341439: "database and cloud software",
    1591698: "payroll software", 1013857: "workflow software", 1321655: "data analytics software", 1590955: "payroll software",
    1747748: "survey software", 1943896: "data security software", 1384905: "cloud communications", 1642896: "IoT operations software",
    1373715: "workflow software", 1640147: "data cloud software", 1402436: "financial services software", 883241: "chip design software",
    2030781: "identity software", 1764925: "collaboration software", 1353283: "data analytics software", 1447669: "communications APIs",
    860731: "public sector software", 1303652: "analytics software", 1810806: "game engine software", 1124610: "virtualisation software",
    1393052: "life sciences software", 1327811: "HR and finance software", 1463172: "customer service software",
    1713683: "security cloud", 1585521: "video communications", 1794515: "sales data software", 1108524: "CRM software",
}
DROP = {
    "consumer or games": [718877, 712515, 946581, 1315098, 1439404, 2491, 750004, 849399, 1651562, 1562088, 1102541, 896878],
    "advertising or social": [1652044, 1288776, 1326801, 1564408, 1506293, 1418091, 1713445, 1271024, 1751008, 1454938, 1671933, 1851003, 1104188],
    "marketplace or travel": [1494259, 1800227, 891103, 1575189, 1526520, 1606745, 1597033, 1596961],
    "payments or commerce": [1512673, 1650164, 1594805],
    "IT services or outsourcing": [16058, 1058290, 1062047, 1646383, 1688568, 1352010, 1024732, 1336920, 275880, 1724670, 1571123,
                                   1866550, 746838, 1207074, 1697152, 714603],
    "information or data services": [1764046, 36047, 1316360, 1598014, 1210677],
    "hardware or devices": [1910139, 935494, 1078075],
    "other (healthcare diagnostics, energy, aerospace, shell)": [1717115, 1244937, 1181412, 1131903],
}


def main() -> None:
    s = pd.read_csv(OUT / "screen.csv")
    reason = {c: r for r, cs in DROP.items() for c in cs}
    both = set(KEEP) & set(reason)
    missing = set(s.cik) - set(KEEP) - set(reason)
    assert not both and not missing, (both, missing)
    s["keep"] = s.cik.isin(KEEP)
    s["business"] = s.cik.map(KEEP).fillna("")
    s["drop_reason"] = s.cik.map(reason).fillna("")
    s["ticker"] = s.ticker.fillna(s.name.str.split().str[0].str.upper().str.replace(r"[^A-Z]", "", regex=True))
    dup = s.ticker.duplicated(keep=False)
    s.loc[dup, "ticker"] = s.loc[dup, "ticker"] + "_" + s.loc[dup, "cik"].astype(str)
    s.to_csv(OUT / "members.csv", index=False)
    print(s.keep.value_counts().to_dict(), s.drop_reason.value_counts().to_dict())


if __name__ == "__main__":
    main()
