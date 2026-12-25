"""Tools 61-70: passwords and randomness (all use the secrets module)."""
import math
import secrets
import string

from .common import L, Result, ToolError, code, esc, integer, lines

rng = secrets.SystemRandom()

FIRST = "Arif Nusrat Rahim Sadia Tanvir Farzana Imran Mitu Rafiq Sumaiya Hasan Jannat Sakib Tahmina Nayeem Ayesha Fahim Lamia Shuvo Priya".split()
LAST = "Ahmed Akter Islam Rahman Hossain Khan Chowdhury Sarkar Das Mia Karim Sultana".split()
FIRST_BN = "আরিফ নুসরাত রহিম সাদিয়া তানভীর ফারজানা ইমরান মিতু রফিক সুমাইয়া হাসান জান্নাত সাকিব তাহমিনা নাঈম আয়েশা ফাহিম লামিয়া শুভ প্রিয়া".split()
LAST_BN = "আহমেদ আক্তার ইসলাম রহমান হোসেন খান চৌধুরী সরকার দাস মিয়া করিম সুলতানা".split()

WORDS = """apple river cloud stone tiger mango paper light green ocean forest window garden
silver planet rocket candle bridge market pencil orange violin desert island meadow thunder
copper marble falcon rabbit lantern harbor canyon summer winter autumn spring valley pebble
feather anchor basket button carpet castle cherry circle coffee cotton dragon engine fabric
flower guitar hammer helmet jacket jungle kettle ladder lemon magnet mirror monkey needle
nickel orchid palace parrot pepper pillow pocket puzzle quartz ribbon saddle salmon shadow
signal socket spider sponge stream sugar tablet temple ticket timber tomato tunnel turtle
velvet walnut wallet whistle willow wizard yellow zipper almond badger bamboo banana beacon
beetle bottle branch breeze brick bucket butter cactus camera canvas carrot cedar chalk
cheese cobalt comet coral cricket crystal dolphin donkey eagle ember fiddle finger flame
flute fossil galaxy garlic ginger glacier globe granite grape gravel hazel honey hornet
ivory jasmine jelly jewel kernel kitten koala lagoon lizard lobster lotus lumber maple
melon meteor mitten muffin mustard napkin nectar nutmeg olive onion otter oyster paddle
panda peach peanut pearl pelican pigeon pine plum pony poppy potato prism pumpkin quail
radish raven reef rose ruby saffron sail sapphire seal shell shovel sparrow squash star
storm sunset swan teapot thistle tulip vapor vessel wagon water wheat wheel zebra""".split()


def random_number(v):
    lo, hi = integer(v["lo"]), integer(v["hi"])
    n = integer(v["count"], 1, 100)
    if lo > hi:
        lo, hi = hi, lo
    return Result(code(", ".join(str(lo + secrets.randbelow(hi - lo + 1)) for _ in range(n))))


def password(v):
    n = integer(v["length"], 8, 128)
    groups = [string.ascii_lowercase, string.ascii_uppercase, string.digits]
    if v["symbols"] == "yes":
        groups.append("!@#$%^&*()-_=+[]{}?")
    pool = "".join(groups)
    chars = [secrets.choice(g) for g in groups] + [secrets.choice(pool) for _ in range(n - len(groups))]
    rng.shuffle(chars)
    return Result(f"<code>{esc(''.join(chars))}</code>\n~{int(n * math.log2(len(pool)))} bits")


def random_name(v):
    n = integer(v["count"], 1, 20)
    first, last = (FIRST_BN, LAST_BN) if v["_lang"] == "bn" else (FIRST, LAST)
    return Result(code("\n".join(f"{secrets.choice(first)} {secrets.choice(last)}" for _ in range(n))))


def random_color(v):
    out = []
    for _ in range(integer(v["count"], 1, 10)):
        r, g, b = (secrets.randbelow(256) for _ in range(3))
        out.append(f"#{r:02X}{g:02X}{b:02X}  rgb({r}, {g}, {b})")
    return Result(code("\n".join(out)))


def coin_toss(v):
    n = integer(v["count"], 1, 1000)
    heads = sum(secrets.randbelow(2) for _ in range(n))
    if n == 1:
        return Result("🪙 <b>" + (L(v, "হেড", "Heads") if heads else L(v, "টেল", "Tails")) + "</b>")
    return Result(f"🪙 {L(v, 'হেড', 'Heads')}: {heads}\n{L(v, 'টেল', 'Tails')}: {n - heads}")


def dice(v):
    n, sides = integer(v["count"], 1, 50), integer(v["sides"], 2, 1000)
    rolls = [secrets.randbelow(sides) + 1 for _ in range(n)]
    return Result(f"🎲 {', '.join(map(str, rolls))}\n{L(v, 'যোগফল', 'Total')}: <b>{sum(rolls)}</b>")


def pin(v):
    n = integer(v["length"], 4, 12)
    return Result(f"PIN: <code>{''.join(secrets.choice(string.digits) for _ in range(n))}</code>")


def otp_demo(v):
    n = integer(v["length"], 4, 8)
    otp = "".join(secrets.choice(string.digits) for _ in range(n))
    return Result(f"<code>{otp}</code>\n" + L(v, "🧪 শুধু পরীক্ষার জন্য নমুনা OTP। এটি কোথাও পাঠানো হয় না, কোনো অ্যাকাউন্টে কাজ করবে না।",
                                              "🧪 Sample OTP for testing only. It is not sent anywhere and unlocks no account."))


def list_picker(v):
    items = [x.strip() for x in lines(v["items"].replace(",", "\n")) if x.strip()]
    if len(items) < 2:
        raise ToolError("কমপক্ষে ২টি আইটেম দিন।", "Provide at least 2 items.")
    n = integer(v["count"], 1, len(items))
    return Result("🎯 " + "\n🎯 ".join(esc(x) for x in rng.sample(items, n)))


def passphrase(v):
    n = integer(v["count"], 4, 10)
    words = sorted(set(WORDS))
    phrase = "-".join(secrets.choice(words) for _ in range(n))
    bits = int(n * math.log2(len(words)) + math.log2(100))
    return Result(f"<code>{phrase}-{secrets.randbelow(100):02d}</code>\n~{bits} bits")
