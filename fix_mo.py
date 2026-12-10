import struct, os

def make_mo(po_path, mo_path):
    msgs = {}
    msgid = None
    msgstr = None
    collecting = None

    with open(po_path, encoding="utf-8") as f:
        lines = f.readlines()

    def flush():
        if msgid is not None and msgstr is not None:
            msgs[msgid] = msgstr

    for line in lines:
        line = line.rstrip("\n")
        if line.startswith("msgid "):
            flush()
            msgid = line[7:-1]
            msgstr = None
            collecting = "id"
        elif line.startswith("msgstr "):
            msgstr = line[8:-1]
            collecting = "str"
        elif line.startswith('"'):
            val = line[1:-1]
            if collecting == "id":
                msgid += val
            elif collecting == "str":
                msgstr += val
        else:
            flush()
            msgid = None
            msgstr = None
            collecting = None
    flush()

    msgs.pop("", None)
    proper_header = "Content-Type: text/plain; charset=UTF-8\nContent-Transfer-Encoding: 8bit\n"

    keys = sorted(msgs.keys())
    all_keys = [""] + keys
    all_vals = [proper_header] + [msgs[k] for k in keys]
    n = len(all_keys)

    ids_buf  = b"".join(k.encode("utf-8") + b"\x00" for k in all_keys)
    strs_buf = b"".join(v.encode("utf-8") + b"\x00" for v in all_vals)

    header_sz = 7 * 4
    table_sz  = n * 8
    ids_start  = header_sz + 2 * table_sz
    strs_start = ids_start + len(ids_buf)

    id_off = str_off = 0
    id_table = str_table = b""
    for k, v in zip(all_keys, all_vals):
        kid  = k.encode("utf-8")
        vstr = v.encode("utf-8")
        id_table  += struct.pack("<II", len(kid),  ids_start  + id_off)
        str_table += struct.pack("<II", len(vstr), strs_start + str_off)
        id_off  += len(kid)  + 1
        str_off += len(vstr) + 1

    out = struct.pack("<IIIIIII", 0x950412de, 0, n,
        header_sz, header_sz + table_sz, 0, ids_start)
    out += id_table + str_table + ids_buf + strs_buf

    with open(mo_path, "wb") as f:
        f.write(out)
    print(f"{os.path.basename(mo_path)}: {n} msgs, {len(out)} bytes OK")

base = r"h:\canteen\locale"
for lang in ("en", "ne"):
    make_mo(
        os.path.join(base, lang, "LC_MESSAGES", "django.po"),
        os.path.join(base, lang, "LC_MESSAGES", "django.mo"),
    )
print("All done")
