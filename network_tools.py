"""Tools 111-120: internet and network (all offline)."""
import ipaddress
import mimetypes
import re
import urllib.parse
from http import HTTPStatus

from .common import BN_DIGITS, L, Result, ToolError, code, esc, integer, output


def _ipv4(s: str) -> ipaddress.IPv4Address:
    try:
        return ipaddress.IPv4Address(s.translate(BN_DIGITS).strip())
    except ValueError:
        raise ToolError("সঠিক IPv4 দিন, যেমন 192.168.1.1", "Enter a valid IPv4, e.g. 192.168.1.1")


def ipv4_validate(v):
    ip = _ipv4(v["ip"])
    kind = ("Loopback" if ip.is_loopback else "Link-local" if ip.is_link_local else
            "Multicast" if ip.is_multicast else "Private/Special" if ip.is_private else
            "Public" if ip.is_global else "Special")
    first = int(ip) >> 24
    cls = "A" if first < 128 else "B" if first < 192 else "C" if first < 224 else "D" if first < 240 else "E"
    return Result(f"✅ <code>{ip}</code>\n{L(v, 'ধরন', 'Type')}: {kind}\nClass: {cls}\nInteger: {int(ip)}")


def ipv4_binary(v):
    ip = _ipv4(v["ip"])
    return Result(code(".".join(f"{b:08b}" for b in ip.packed)))


def subnet(v):
    try:
        net = ipaddress.IPv4Network(v["cidr"].translate(BN_DIGITS).replace(" ", ""), strict=False)
    except ValueError:
        raise ToolError("যেমন 192.168.1.10/24 লিখুন।", "Write e.g. 192.168.1.10/24.")
    n = net.num_addresses
    if net.prefixlen >= 31:
        first, last, usable = net[0], net[-1], n
    else:
        first, last, usable = net[1], net[-2], n - 2
    return Result(code(f"Network:   {net.network_address}/{net.prefixlen}\nNetmask:   {net.netmask}\n"
                       f"Wildcard:  {net.hostmask}\nBroadcast: {net.broadcast_address}\n"
                       f"First:     {first}\nLast:      {last}\nTotal:     {n}\nUsable:    {usable}"))


def mac_format(v):
    s = v["mac"].strip()
    if not re.fullmatch(r"[0-9A-Fa-f]{2}([:\- ]?[0-9A-Fa-f]{2}){5}|([0-9A-Fa-f]{4}\.){2}[0-9A-Fa-f]{4}", s):
        raise ToolError("১২টি hex অঙ্কের MAC দিন।", "Enter a 12 hex digit MAC.")
    h = re.sub(r"[^0-9A-Fa-f]", "", s).upper()
    pairs = [h[i:i + 2] for i in range(0, 12, 2)]
    return Result(code("\n".join([":".join(pairs), "-".join(pairs), ":".join(pairs).lower(),
                                  ".".join(h[i:i + 4] for i in (0, 4, 8)).lower(), h])))


def domain_format(v):
    s = v["domain"].strip()
    try:
        host = urllib.parse.urlsplit(s if "//" in s else "//" + s).hostname or ""
        host = host.rstrip(".")
        ascii_host = host.encode("idna").decode()
    except (ValueError, UnicodeError):
        host = ascii_host = ""
    labels = ascii_host.split(".")
    ok = (len(ascii_host) <= 253 and len(labels) >= 2 and not labels[-1].isdigit()
          and all(re.fullmatch(r"(?!-)[a-z0-9-]{1,63}(?<!-)", x) for x in labels))
    if not ok:
        raise ToolError("সঠিক ডোমেইন দিন।", "Enter a valid domain.")
    bare = host[4:] if host.startswith("www.") else host
    return Result(f"Domain: <code>{esc(bare)}</code>\nASCII: <code>{ascii_host}</code>\nTLD: .{esc(host.split('.')[-1])}")


def url_parser(v):
    s = v["url"].strip()
    try:
        u = urllib.parse.urlsplit(s)
        port = u.port
    except ValueError:
        raise ToolError("ভুল URL।", "Invalid URL.")
    if not u.scheme or not u.netloc:
        raise ToolError("https:// সহ পূর্ণ URL দিন।", "Give a full URL with a scheme.")
    out = [f"Scheme: {u.scheme}", f"Host: {u.hostname}", f"Port: {port or 'default'}",
           f"Path: {u.path or '/'}", f"Query: {u.query or '-'}", f"Fragment: {u.fragment or '-'}"]
    out += [f"  {k} = {val}" for k, val in urllib.parse.parse_qsl(u.query, keep_blank_values=True)]
    return output("\n".join(out))


def user_agent(v):
    ua = v["ua"]

    def first(table):
        for name, pattern in table:
            m = re.search(pattern, ua)
            if m:
                ver = next((g for g in m.groups() if g), "")
                return f"{name} {ver.replace('_', '.')}".strip()
        return "Unknown"

    browser = first([("Edge", r"Edg(?:e|A|iOS)?/([\d.]+)"), ("Opera", r"(?:OPR|Opera)/([\d.]+)"),
                     ("Samsung Internet", r"SamsungBrowser/([\d.]+)"), ("Firefox", r"(?:Firefox|FxiOS)/([\d.]+)"),
                     ("Chrome", r"(?:Chrome|CriOS)/([\d.]+)"), ("Safari", r"Version/([\d.]+).*Safari"),
                     ("curl", r"curl/([\d.]+)")])
    system = first([("Windows NT", r"Windows NT ([\d.]+)"), ("Android", r"Android ([\d.]+)"),
                    ("iOS", r"(?:iPhone|iPad).*?OS ([\d_]+)"), ("macOS", r"Mac OS X ([\d_.]+)"), ("Linux", r"Linux")])
    device = ("Bot" if re.search(r"(?i)bot|crawler|spider", ua) else
              "Tablet" if "iPad" in ua or ("Android" in ua and "Mobile" not in ua) else
              "Mobile" if re.search(r"Mobi|iPhone", ua) else "Desktop")
    return Result(f"Browser: {esc(browser)}\nOS: {esc(system)}\nDevice: {device}")


def http_status(v):
    n = integer(v["code"], 100, 599)
    try:
        s = HTTPStatus(n)
    except ValueError:
        raise ToolError("এই কোডটি তালিকায় নেই।", "That code is not in the reference.")
    group = {1: "Informational", 2: "Success", 3: "Redirection", 4: "Client error", 5: "Server error"}[n // 100]
    return Result(f"<b>{n} {s.phrase}</b>\n{group}\n{esc(s.description)}")


def mime_type(v):
    s = v["value"].strip().lower()
    if "/" in s and not s.startswith(".") and re.fullmatch(r"[\w.+-]+/[\w.+-]+", s):
        ext = mimetypes.guess_all_extensions(s)
        if not ext:
            raise ToolError("কোনো extension পাওয়া যায়নি।", "No extension found.")
        return Result(f"{esc(s)} → <code>{' '.join(ext)}</code>")
    ext = "." + s.rsplit(".", 1)[-1]
    mt = mimetypes.types_map.get(ext) or {".webp": "image/webp", ".md": "text/markdown",
                                          ".yaml": "application/yaml", ".apk": "application/vnd.android.package-archive"}.get(ext)
    if not mt:
        raise ToolError("অজানা extension।", "Unknown extension.")
    return Result(f"{esc(ext)} → <code>{mt}</code>")


PORTS = {20: "FTP data", 21: "FTP control", 22: "SSH / SFTP", 23: "Telnet", 25: "SMTP", 53: "DNS",
         67: "DHCP server", 68: "DHCP client", 69: "TFTP", 80: "HTTP", 110: "POP3", 123: "NTP",
         143: "IMAP", 161: "SNMP", 389: "LDAP", 443: "HTTPS", 445: "SMB", 465: "SMTPS", 514: "Syslog",
         587: "SMTP submission", 636: "LDAPS", 993: "IMAPS", 995: "POP3S", 1433: "MS SQL Server",
         1521: "Oracle DB", 1883: "MQTT", 2049: "NFS", 3000: "Common dev server", 3306: "MySQL",
         3389: "RDP", 5432: "PostgreSQL", 5672: "AMQP", 5900: "VNC", 6379: "Redis", 8080: "HTTP alternate",
         8443: "HTTPS alternate", 9200: "Elasticsearch", 11211: "Memcached", 27017: "MongoDB"}


def port_reference(v):
    q = v["value"].translate(BN_DIGITS).strip().lower()
    if q.isdigit():
        n = integer(q, 0, 65535)
        rng = "Well-known" if n < 1024 else "Registered" if n < 49152 else "Dynamic/Private"
        return Result(f"Port <b>{n}</b>: {PORTS.get(n, L(v, 'তালিকায় নেই', 'not in list'))}\nRange: {rng}")
    found = [f"{p}  {name}" for p, name in PORTS.items() if q and q in name.lower()]
    if not found:
        raise ToolError("কিছু পাওয়া যায়নি।", "Nothing found.")
    return Result(code("\n".join(found)))
