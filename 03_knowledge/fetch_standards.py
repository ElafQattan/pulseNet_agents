import io
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent / "standards"
MIRROR = "https://huggingface.co/datasets/GSMA/{}/resolve/main/marked/{}/raw.md"
RFC = "https://www.rfc-editor.org/rfc/rfc{}.txt"
ITU_LICENCE = "ITU-T, free to read; fetched, not redistributed"

SOURCES = [
    {"id": "ITU-T-X.733", "title": "ITU-T X.733 Alarm reporting function", "body": "ITU-T", "version": "02/1992",
     "mirror": ("itu", "X/T-REC-X.733-199202-I_PDF-E"), "licence": ITU_LICENCE, "cited_by": "AGENTS.md",
     "keywords": "alarm, event type, probable cause, perceived severity, communications alarm, equipment alarm, "
                 "environmental alarm", "faults": ""},
    {"id": "ITU-T-X.736", "title": "ITU-T X.736 Security alarm reporting function", "body": "ITU-T",
     "version": "01/1992", "mirror": ("itu", "X/T-REC-X.736-199201-I_PDF-E"), "licence": ITU_LICENCE,
     "cited_by": "", "keywords": "security alarm, integrity violation, unauthorized access, intrusion",
     "faults": "iot_compromise"},
    {"id": "ITU-T-M.3703", "title": "ITU-T M.3703 Common management services, alarm management", "body": "ITU-T",
     "version": "06/2010", "mirror": ("itu", "M/T-REC-M.3703-201006-I_PDF-E"), "licence": ITU_LICENCE,
     "cited_by": "", "keywords": "alarm management, alarm list, acknowledge, clear, correlation, root cause",
     "faults": ""},
    {"id": "ITU-T-G.7715", "title": "ITU-T G.7715 Routing in automatically switched optical networks, shared risk "
     "link groups", "body": "ITU-T", "version": "06/2002", "mirror": ("itu", "G/T-REC-G.7715-200206-I_PDF-E"),
     "licence": ITU_LICENCE, "cited_by": "",
     "keywords": "SRLG, shared risk link group, diverse route, routing, link failure", "faults": "fiber_cut"},
    {"id": "ITU-T-G.8032", "title": "ITU-T G.8032 Ethernet ring protection switching", "body": "ITU-T",
     "version": "03/2020", "mirror": ("itu", "G/T-REC-G.8032-202003-I_PDF-E"), "licence": ITU_LICENCE,
     "cited_by": "RB-01", "keywords": "ring protection, ERP, RPL, signal fail, protection switching",
     "faults": "fiber_cut"},
    {"id": "ITU-T-L.1397", "title": "ITU-T L.1397 Battery systems with integrated monitoring and control (telecom "
     "sites)", "body": "ITU-T", "version": "10/2025", "mirror": ("itu", "L/T-REC-L.1397-202510-I_PDF-E"),
     "licence": ITU_LICENCE, "cited_by": "",
     "keywords": "battery, backup power, mains failure, autonomy time, energy saving, radio site",
     "faults": ""},
    {"id": "ITU-T-Y.3172", "title": "ITU-T Y.3172 Architectural framework for machine learning in future networks",
     "body": "ITU-T", "version": "06/2019", "mirror": ("itu", "Y/T-REC-Y.3172-201906-I_PDF-E"),
     "licence": ITU_LICENCE, "cited_by": "RB-11",
     "keywords": "machine learning pipeline, intent, closed loop, management, orchestration", "faults": ""},
    {"id": "ITU-T-Y.3173", "title": "ITU-T Y.3173 Framework for evaluating intelligence levels of future networks",
     "body": "ITU-T", "version": "02/2020", "mirror": ("itu", "Y/T-REC-Y.3173-202002-I_PDF-E"),
     "licence": ITU_LICENCE, "cited_by": "AGENTS.md, RB-10",
     "keywords": "autonomy level, intelligence level, L3, human in the loop", "faults": ""},
    {"id": "3GPP-TS-24.301", "title": "3GPP TS 24.301 Non-Access-Stratum (NAS) protocol for EPS", "body": "3GPP",
     "version": "V18.5.0 (2023-12), Release 18", "mirror": ("3GPP", "Rel-18/24_series/24301"),
     "licence": "3GPP, free to read; fetched, not redistributed", "cited_by": "RB-15",
     "keywords": "NAS, tracking area update, periodic timer, T3412, mobility management, congestion control, "
                 "back-off timer, attach, signalling load", "faults": "signalling_storm"},
    {"id": "GSMA-TS.34", "title": "GSMA TS.34 IoT Device Connection Efficiency Guidelines", "body": "GSMA",
     "version": "12.0 (May 2025)",
     "mirror": ("gsma", "TSG/TS.34 v12.0 IoT Device Connection Efficiency Guidelines"),
     "licence": "GSMA, non-confidential; fetched, not redistributed", "cited_by": "RB-15",
     "keywords": "IoT device, connection efficiency, signalling storm, synchronised reconnection, back-off, "
                 "randomisation, network friendly", "faults": "signalling_storm"},
    {"id": "IETF-RFC-7454", "title": "IETF RFC 7454 (BCP 194) BGP Operations and Security", "body": "IETF",
     "version": "February 2015", "rfc": 7454, "licence": "IETF Trust, may be copied", "cited_by": "RB-14",
     "keywords": "BGP, route filtering, prefix limit, maximum prefixes, route leak, peering", "faults": "config_route_flood"},
    {"id": "IETF-RFC-2182", "title": "IETF RFC 2182 (BCP 16) Selection and Operation of Secondary DNS Servers",
     "body": "IETF", "version": "July 1997", "rfc": 2182, "licence": "IETF Trust, may be copied",
     "cited_by": "RB-16", "keywords": "DNS, secondary name server, redundancy, diversity, resolver",
     "faults": "dns_failure"},
    {"id": "IETF-RFC-8633", "title": "IETF RFC 8633 (BCP 223) Network Time Protocol Best Current Practices",
     "body": "IETF", "version": "July 2019", "rfc": 8633, "licence": "IETF Trust, may be copied",
     "cited_by": "RB-17", "keywords": "NTP, time source, clock, leap second, diverse time sources, GPS",
     "faults": "time_fault"},
    {"id": "NIST-SP-800-61r3", "title": "NIST SP 800-61 Rev. 3 Incident Response Recommendations and Considerations "
     "for Cybersecurity Risk Management", "body": "NIST", "version": "Revision 3, April 2025",
     "pdf": "https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r3.pdf",
     "licence": "US Government work, public domain", "cited_by": "RB-08",
     "keywords": "incident response, containment, eradication, recovery, evidence, CSF", "faults": "iot_compromise"},
    {"id": "OWASP-LLM01-2025", "title": "OWASP Top 10 for LLM Applications 2025, LLM01 Prompt Injection",
     "body": "OWASP", "version": "2025",
     "markdown": "https://raw.githubusercontent.com/OWASP/www-project-top-10-for-large-language-model-applications/"
                 "main/2_0_vulns/LLM01_PromptInjection.md",
     "licence": "OWASP, CC BY-SA 4.0", "cited_by": "RB-08",
     "keywords": "prompt injection, indirect prompt injection, untrusted content, LLM, agent", "faults": "iot_compromise"},
    {"id": "3GPP-TS-32.500", "title": "3GPP TS 32.500 Self-Organizing Networks (SON), concepts and requirements",
     "body": "3GPP", "version": "Release 18", "mirror": ("3GPP", "Rel-18/32_series/32500"),
     "licence": "3GPP, free to read; fetched, not redistributed", "cited_by": "RB-04",
     "keywords": "SON, self-configuration, automatic PCI configuration, neighbour relation, self-optimisation",
     "faults": "pci_conflict"},
    {"id": "3GPP-TS-32.541", "title": "3GPP TS 32.541 SON self-healing, concepts and requirements", "body": "3GPP",
     "version": "Release 18", "mirror": ("3GPP", "Rel-18/32_series/32541"),
     "licence": "3GPP, free to read; fetched, not redistributed", "cited_by": "RB-05",
     "keywords": "self-healing, cell outage detection, cell outage compensation, sleeping cell, recovery",
     "faults": "sleeping_cell"},
    {"id": "IETF-RFC-8326", "title": "IETF RFC 8326 Graceful BGP Session Shutdown", "body": "IETF",
     "version": "March 2018", "rfc": 8326, "licence": "IETF Trust, may be copied", "cited_by": "RB-18",
     "keywords": "BGP, graceful shutdown, local preference, drain traffic, maintenance, upstream", "faults": "upstream_loss"},
    {"id": "IETF-RFC-7999", "title": "IETF RFC 7999 BLACKHOLE Community", "body": "IETF", "version": "October 2016",
     "rfc": 7999, "licence": "IETF Trust, may be copied", "cited_by": "RB-19",
     "keywords": "DDoS, blackhole, remote triggered black hole, BGP community, mitigation", "faults": "ddos_attack"},
    {"id": "IETF-RFC-8955", "title": "IETF RFC 8955 Dissemination of Flow Specification Rules", "body": "IETF",
     "version": "December 2020", "rfc": 8955, "licence": "IETF Trust, may be copied", "cited_by": "RB-19",
     "keywords": "FlowSpec, DDoS, traffic filtering, rate limit, BGP flow specification", "faults": "ddos_attack"},
    {"id": "IETF-RFC-4594", "title": "IETF RFC 4594 Configuration Guidelines for DiffServ Service Classes",
     "body": "IETF", "version": "August 2006", "rfc": 4594, "licence": "IETF Trust, may be copied",
     "cited_by": "RB-06", "keywords": "DiffServ, DSCP, service class, expedited forwarding, QoS, best effort",
     "faults": "slice_qos"},
]
NOT_AVAILABLE = {"TM Forum intent model and autonomy levels (RB-10, RB-11)": "member-only documents",
                 "3GPP-TS-36.300": "free to read, but a 1.5 MB overall description; RB-04 cites clauses 22.3.2a and 22.3.5",
                 "3GPP-TS-23.501": "free to read, but a very large system architecture; RB-06 cites clause 5.7"}


def keep_lines(text):
    lines = []
    for line in text.splitlines():
        if line.startswith("![") or re.search(r"\.{5,}", line) or re.fullmatch(r"[|\s-]*", line or "x"):
            continue
        lines.append(line)
    return "\n".join(lines)


def clean_markdown(text):
    start = re.search(r"(?m)^#+\s*\**\s*(Summary|1\s+(Scope|Introduction))\b", text)
    text = text[start.start() if start else 0:]
    end = re.search(r"(?m)^#+.*(SERIES (OF ITU-T )?RECOMMENDATIONS|Change history|Document Management|"
                    r"Reference Links)", text)
    text = text[:end.start()] if end else text
    text = re.sub(r"(?ms)^#+\s*\**\s*FOREWORD\b.*?(?=^#+\s*\**\s*1\s+Scope\b)", "", text)
    return keep_lines(text)


def numbered_headings(lines):
    out = []
    for line in lines:
        head = re.fullmatch(r"(\d+(?:\.\d+)*)\.?\s+([A-Z][^.]{2,90})", line.strip()) if not line.startswith(" ") else None
        out.append(f"{'#' * (head[1].count('.') + 2)} {head[1]} {head[2].strip()}" if head else line)
    return out


def clean_rfc(text):
    text = text.replace("\f", "\n")
    lines = [line for line in text.splitlines()
             if not re.fullmatch(r"RFC \d+ .*\d{4}", line.strip()) and not re.search(r"\[Page \d+\]\s*$", line)]
    start = next(i for i, line in enumerate(lines) if re.match(r"1\.\s+\S", line))
    end = next((i for i, line in enumerate(lines) if i > start and
                re.match(r"(\d+(\.\d+)*\.\s+((Normative|Informative) )?References|Authors?' Address)", line)), len(lines))
    body = [line[3:] if line.startswith("   ") else line for line in numbered_headings(lines[start:end])]
    return keep_lines(re.sub(r"\n{3,}", "\n\n", "\n".join(body)))


def clean_pdf(data):
    from pypdf import PdfReader

    pages = [page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages]
    lines = [line for page in pages for line in page.splitlines()
             if not re.fullmatch(r"NIST SP 800-61r3\b.*|April 2025\b.*|\d+|[ivx]+", line.strip())]
    start = next(i for i, line in enumerate(lines) if re.fullmatch(r"1\.\s+Introduction", line.strip()))
    end = next((i for i, line in enumerate(lines) if i > start and re.fullmatch(r"References", line.strip())), len(lines))
    return keep_lines("\n".join(numbered_headings(lines[start:end])))


def download(url, tries=8):
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "pulsenet-research/1.0"})
            return urllib.request.urlopen(request, timeout=180).read()
        except OSError:
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"could not download {url}")


def text_of(source):
    if "mirror" in source:
        url = MIRROR.format(source["mirror"][0], urllib.parse.quote(source["mirror"][1]))
        return url, clean_markdown(download(url).decode("utf-8"))
    if "rfc" in source:
        url = RFC.format(source["rfc"])
        return url, clean_rfc(download(url).decode("utf-8"))
    if "pdf" in source:
        return source["pdf"], clean_pdf(download(source["pdf"]))
    return source["markdown"], clean_markdown(download(source["markdown"]).decode("utf-8"))


def fetch(only=()):
    OUT.mkdir(parents=True, exist_ok=True)
    keep = {f"{s['id']}.md" for s in SOURCES}
    for old in OUT.glob("*.md"):
        if old.name not in keep:
            old.unlink()
    for s in SOURCES:
        if only and s["id"] not in only:
            continue
        try:
            url, body = text_of(s)
        except RuntimeError as error:
            print(f"skipped {s['id']:<18} {error}")
            continue
        header = (f"---\nid: {s['id']}\ntitle: {s['title']}\nkeywords: standard, {s['body']}, {s['keywords']}\n"
                  f"source: {url}\nversion: {s['version']}\nlicence: {s['licence']}\nfaults: {s['faults']}\n---\n")
        (OUT / f"{s['id']}.md").write_text(header + body, encoding="utf-8", newline="\n")
        print(f"saved {s['id']:<20} {len(body):>9,} characters")
    for name, why in NOT_AVAILABLE.items():
        print(f"not included: {name}: {why}")


if __name__ == "__main__":
    fetch(sys.argv[1:])
