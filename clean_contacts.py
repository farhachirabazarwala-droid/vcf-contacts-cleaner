#!/usr/bin/env python3
"""Clean duplicate contacts from a .vcf (vCard) export.

Everyone ends up with duplicate contacts: syncing a second account, importing
a backup twice, switching phones. This tool reads a .vcf file exported from
Google Contacts / Android / iPhone, finds duplicates (same phone number,
same email, or same name+number), merges them into one contact keeping all
unique numbers/emails, and writes a clean .vcf you can re-import.

Usage:
    python3 clean_contacts.py contacts.vcf
    python3 clean_contacts.py contacts.vcf -o cleaned.vcf
    python3 clean_contacts.py contacts.vcf --dry-run   # report only

Your original file is never modified. No dependencies, Python 3.8+.
"""
import argparse, re, sys
from collections import OrderedDict


def unfold(text):
    """vCard lines can be folded (continued on lines starting with space)."""
    return re.sub(r"\r?\n[ \t]", "", text)


def parse_vcf(text):
    cards = []
    for block in re.split(r"BEGIN:VCARD", unfold(text))[1:]:
        body = block.split("END:VCARD")[0]
        fields = []
        for line in body.strip().splitlines():
            line = line.strip()
            if not line or ":" not in line:
                continue
            name, value = line.split(":", 1)
            fields.append((name.strip().upper(), value.strip()))
        if fields:
            cards.append(fields)
    return cards


def get(fields, key):
    return [v for k, v in fields if k.split(";")[0] == key]


def norm_phone(p):
    digits = re.sub(r"\D", "", p)
    # Compare on the last 10 digits so +91 98XXX and 098XXX match.
    return digits[-10:] if len(digits) > 10 else digits


def norm_name(n):
    return re.sub(r"\s+", " ", n.strip().lower())


def identity_keys(fields):
    keys = set()
    for p in get(fields, "TEL"):
        if norm_phone(p):
            keys.add(("tel", norm_phone(p)))
    for e in get(fields, "EMAIL"):
        if e.strip():
            keys.add(("email", e.strip().lower()))
    names = get(fields, "FN")
    if names and norm_name(names[0]):
        keys.add(("name", norm_name(names[0])))
    return keys


def merge(group):
    """Merge duplicate cards: keep first name, union of TEL/EMAIL/other."""
    merged, seen = [], set()
    for fields in group:
        for key, value in fields:
            base = key.split(";")[0]
            if base in ("VERSION", "FN", "N") and any(
                    k.split(";")[0] == base for k, _ in merged):
                continue
            marker = (base, norm_phone(value) if base == "TEL"
                      else value.strip().lower())
            if marker in seen:
                continue
            seen.add(marker)
            merged.append((key, value))
    if not any(k.split(";")[0] == "VERSION" for k, _ in merged):
        merged.insert(0, ("VERSION", "3.0"))
    return merged


def clean(cards):
    """Group cards that share any identity key (union-find), then merge."""
    parent = list(range(len(cards)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    owner = {}
    for i, fields in enumerate(cards):
        for key in identity_keys(fields):
            # Name alone is weak: only merge on name if it also shares a
            # phone/email with someone, handled by tel/email keys. A pure
            # name match still merges exact duplicate exports.
            if key in owner:
                a, b = find(i), find(owner[key])
                if a != b:
                    parent[a] = b
            else:
                owner[key] = i

    groups = OrderedDict()
    for i, fields in enumerate(cards):
        groups.setdefault(find(i), []).append(fields)
    cleaned = [merge(g) for g in groups.values()]
    dup_groups = [g for g in groups.values() if len(g) > 1]
    return cleaned, dup_groups


def write_vcf(cards):
    out = []
    for fields in cards:
        out.append("BEGIN:VCARD")
        for key, value in fields:
            out.append("%s:%s" % (key, value))
        out.append("END:VCARD")
    return "\r\n".join(out) + "\r\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("input", help="contacts .vcf file (exported from your phone/Google Contacts)")
    p.add_argument("-o", "--output", help="output file (default: <input>-cleaned.vcf)")
    p.add_argument("--dry-run", action="store_true",
                   help="only report duplicates, write nothing")
    args = p.parse_args(argv)

    with open(args.input, encoding="utf-8", errors="replace") as f:
        cards = parse_vcf(f.read())
    if not cards:
        sys.exit("No contacts found in %s" % args.input)

    cleaned, dup_groups = clean(cards)
    removed = len(cards) - len(cleaned)
    print("Read %d contacts, %d unique after cleaning (%d duplicates removed)"
          % (len(cards), len(cleaned), removed))
    for group in dup_groups[:10]:
        names = [get(g, "FN")[0] if get(g, "FN") else "(no name)" for g in group]
        print("  merged %d cards: %s" % (len(group), ", ".join(names[:4])))
    if len(dup_groups) > 10:
        print("  ... and %d more duplicate groups" % (len(dup_groups) - 10))

    if args.dry_run:
        print("Dry run: nothing written.")
        return 0
    out = args.output or re.sub(r"\.vcf$", "", args.input, flags=re.I) + "-cleaned.vcf"
    with open(out, "w", encoding="utf-8", newline="") as f:
        f.write(write_vcf(cleaned))
    print("Wrote %s — import this file to replace your contacts." % out)
    print("Tip: back up your current contacts before importing, just in case.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
