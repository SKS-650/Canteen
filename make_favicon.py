import struct, os

def make_ico():
    # 1x1 pixel red ICO (16x16 actually, simplest valid ICO)
    # ICO header + 1 image directory entry + BMP data
    # Using the smallest valid ICO: 16x16 red
    
    # BMP info header (BITMAPINFOHEADER = 40 bytes)
    width, height = 16, 16
    bmp_header = struct.pack("<IiiHHIIiiII",
        40,          # header size
        width,       # width
        height * 2,  # height (doubled for ICO XOR+AND masks)
        1,           # color planes
        32,          # bits per pixel (BGRA)
        0,           # compression (BI_RGB)
        width * height * 4,  # image size
        0, 0,        # X/Y pixels per meter
        0, 0,        # colors used/important
    )
    
    # Pixel data: 16x16 red pixels (BGRA = 0x00, 0x00, 0xC0, 0xFF = red)
    pixels = b"\x00\x00\xC0\xFF" * (width * height)  # BGRA red
    # AND mask (all zeros = fully opaque) = 16*16/8 = 32 bytes, padded to 4-byte rows
    and_mask = b"\x00" * (width * height // 8)
    
    image_data = bmp_header + pixels + and_mask
    image_size = len(image_data)
    
    # ICO directory header
    ico_header = struct.pack("<HHH",
        0,   # reserved
        1,   # type (1=ICO)
        1,   # number of images
    )
    
    # ICO directory entry (16 bytes)
    # offset = 6 (header) + 16 (directory entry) = 22
    dir_entry = struct.pack("<BBBBHHIi",
        width,        # width
        height,       # height
        0,            # color count (0=256+)
        0,            # reserved
        1,            # color planes
        32,           # bits per pixel
        image_size,   # size of image data
        6 + 16,       # offset to image data
    )
    
    return ico_header + dir_entry + image_data

ico_data = make_ico()
# Save to static folder and also to root
os.makedirs(r"h:\canteen\menu\static", exist_ok=True)
with open(r"h:\canteen\menu\static\favicon.ico", "wb") as f:
    f.write(ico_data)
print(f"favicon.ico created: {len(ico_data)} bytes")
