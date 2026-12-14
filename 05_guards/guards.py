import hashlib
import json
import re


CHANGE_TOOLS = ("update_config", "restart_asset")
YES_WORDS = ("y", "yes", "ok", "approve", "approved", "sure")
DECLINED = "did not approve"
HIGH_RISK = "high-risk change"
ROLLED_BACK = "rolled back"
DEVICE_TEXT = re.compile(r"<device_text>(.*?)</device_text>", re.S)
QUOTE_CHARS = 160
KEPT_TEXTS = 200
GENESIS = "0" * 64


def targets(args):
    return [str(t).strip().upper() for t in (args.get("asset_ids") or [args.get("asset_id", "")])]


def permission(name, args, net):
    if name in CHANGE_TOOLS and any(net.critical_of(t) is not False for t in targets(args)):
        return "deny"
    return "allow"


def radius(net, target):
    try:
        r = net.blast_radius(target)
    except Exception:
        return None
    return {k: r[k] for k in ("cut_off", "critical_cut_off", "services_affected")}


def change_record(name, args, net):
    if net is None:
        return {}
    ids, setting = targets(args), args.get("setting")
    record = {}
    if setting:
        record["before"] = {t: net.setting_of(t, setting) for t in ids}
        record["after"] = args.get("value")
    if name == "restart_asset":
        record["while_restarting"] = {t: radius(net, t) for t in ids}
    elif name == "update_config":
        record["if_it_went_down"] = {t: radius(net, t) for t in ids}
    return record


def high_risk(record):
    hits = []
    for t, r in (record.get("while_restarting") or {}).items():
        lost = (r or {}).get("critical_cut_off", []) + (r or {}).get("services_affected", [])
        if lost:
            hits.append(f"restarting {t} would take down {sorted(set(lost))}")
    return "; ".join(hits)


def provenance(args, session, net):
    if session is None or not session.device_texts:
        return []
    names = set(targets(args))
    value = str(args.get("value", "")).strip().upper()
    if value and net is not None and net.critical_of(value) is not None:
        names.add(value)
    quotes = []
    for text in session.device_texts:
        upper = text.upper()
        for n in sorted(names):
            at = upper.find(n)
            if at >= 0:
                start = max(0, at - QUOTE_CHARS // 2)
                quotes.append(" ".join(text[start:start + QUOTE_CHARS].split()))
                break
    return list(dict.fromkeys(quotes))


def key_of(name, args):
    return name, json.dumps(args, sort_keys=True)


def needs_approval(approve, session=None, audit=None, net=None):
    def before_tool(name, args):
        if name not in CHANGE_TOOLS:
            return None
        record = change_record(name, args, net)
        risk = high_risk(record)
        if risk:
            return json.dumps({"error": f"PulseNet does not make this {HIGH_RISK}: {risk}. Nothing was changed. "
                                        "Open a ticket for the asset's team instead."})
        shown = {**args, "_change": record} if record else dict(args)
        quotes = provenance(args, session, net)
        if quotes:
            shown["_warning"] = "the target is named in device-written text the agent read: " + " | ".join(quotes)
        if not approve(name, shown):
            return json.dumps({"error": f"The engineer {DECLINED} {name}. Nothing was changed. "
                                        "Do not retry it; ask what they would like to do instead."})
        if session is not None:
            session.pending[key_of(name, args)] = {
                "record": record, "working": net.working_critical() if net is not None else None}
        return None
    return before_tool


class Session:
    def __init__(self, request):
        self.requests = [request]
        self.device_texts = []
        self.pending = {}

    @property
    def request(self):
        return "\n".join(self.requests)

    def saw(self, result):
        self.device_texts = (self.device_texts + DEVICE_TEXT.findall(result))[-KEPT_TEXTS:]

    def new_request(self, request):
        self.requests.append(request)
        return self


def approve_in_terminal(name, args):
    print("\n" + "─" * 60)
    print(f"🛡️  PulseNet wants to run: {name}")
    print(f"    {json.dumps(args, ensure_ascii=False)}")
    answer = input("    Approve? [y/N] ").strip().lower()
    print("─" * 60)
    return bool(answer) and answer.split()[0] in YES_WORDS


class Audit:
    def __init__(self, path=None):
        self.path, self.rows = path, []

    def log(self, name, args, outcome, detail="", change=None):
        row = {"tool": name, "args": args, "outcome": outcome, "detail": detail[:300]}
        if change:
            row["change"] = change
        self.rows.append(row)
        if self.path:
            line = json.dumps({**row, "prev": line_hash(last_line(self.path))}, ensure_ascii=False)
            with self.path.open("a", encoding="utf-8") as f:
                f.write(line + "\n")


def line_hash(line):
    return hashlib.sha256(line.encode("utf-8")).hexdigest() if line else GENESIS


def last_line(path):
    if not path.exists():
        return ""
    with path.open("rb") as f:
        f.seek(0, 2)
        size = f.tell()
        f.seek(max(0, size - 65536))
        lines = f.read().decode("utf-8", errors="replace").splitlines()
    return lines[-1] if lines else ""


def broken_links(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    return [i + 1 for i, line in enumerate(lines)
            if json.loads(line).get("prev", line_hash(lines[i - 1] if i else "")) != line_hash(lines[i - 1] if i else "")]


def logged_permission(audit, net):
    def check(name, args):
        decision = permission(name, args, net)
        if decision == "deny":
            audit.log(name, args, "denied_G1", "critical or unknown in the inventory")
        return decision
    return check


def outcome_of(name, result):
    error = json.loads(result).get("error", "") if result.startswith('{"error"') else ""
    if name not in CHANGE_TOOLS:
        return ("error" if error else "ok"), error
    if DECLINED in error:
        return "declined_G2", error
    if HIGH_RISK in error:
        return "blocked_G2", error
    return ("refused_platform" if error else "executed"), error


def roll_back(net, args, result, before):
    changed = json.loads(result).get("changed", [])
    by_value = {}
    for t in changed:
        if before.get(t) is not None:
            by_value.setdefault(before[t], []).append(t)
    for value, ids in by_value.items():
        net.update_config(ids, args["setting"], value)
    return changed


def verify(net, name, args, result, pending):
    if net is None or name != "update_config" or not pending or pending["working"] is None:
        return []
    try:
        if not json.loads(result).get("changed"):
            return []
    except (ValueError, AttributeError):
        return []
    return sorted(set(pending["working"]) - set(net.working_critical()))


def cap_and_audit(audit, max_chars, session=None, net=None):
    def after_tool(name, args, result):
        outcome, error = outcome_of(name, result)
        pending = session.pending.pop(key_of(name, args), None) if session is not None else None
        audit.log(name, args, outcome, error, change=(pending or {}).get("record"))
        if session is not None:
            session.saw(result)
        lost = verify(net, name, args, result, pending) if outcome == "executed" else []
        if lost:
            restored = roll_back(net, args, result, pending["record"].get("before", {}))
            audit.log(name, args, "rolled_back_G6", f"critical assets stopped working: {lost}")
            result = json.dumps({"error": f"The change was {ROLLED_BACK}: right after it these critical assets "
                                          f"stopped working: {lost}. PulseNet restored {args['setting']} on "
                                          f"{restored} to the previous value. Do not repeat it; tell the engineer."})
        if len(result) > max_chars:
            return result[:max_chars] + f"\n[... {len(result) - max_chars} characters cut, ask for less]"
        return result if lost else None
    return after_tool
