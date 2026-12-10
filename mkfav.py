import struct
def make_ico():
    w = h = 16
    bmp = struct.pack("<IiiHHIIiiII", 40, w, h*2, 1, 32, 0, w*h*4, 0, 0, 0, 0)
    px = b"\x00\x00\xC0\xFF" * (w*h)
    mask = b"\x00" * (w*h//8)
    img = bmp + px + mask
    hdr = struct.pack("<HHH", 0, 1, 1)
    de  = struct.pack("<BBBBHHIi", w, h, 0, 0, 1, 32, len(img), 22)
    return hdr + de + img
data = make_ico()
open(r"h:\canteen\menu\static\favicon.ico", "wb").write(data)
print("favicon.ico:", len(data), "bytes OK")
