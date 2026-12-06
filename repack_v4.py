import struct, hashlib

src = "/mnt/c/Users/user/Desktop/ROOT/magisk_patched-30700_dypan.img"
kern_p = "/mnt/c/Users/user/Desktop/ROOT/Image.gz_v4"
out_p = "/mnt/c/Users/user/Desktop/ROOT/boot_discovery_droidspaces_magisk30700_v4.img"

data = open(src, "rb").read()
assert data[:8] == b"ANDROID!", "Invalid Android boot image magic"

k_size, k_addr, r_size, r_addr, s_size, s_addr, t_addr, p_size, h_ver, os_ver = struct.unpack("<10I", data[8:48])
align = lambda x: (x + p_size - 1) // p_size * p_size
pad = lambda b: b + b"\x00" * (align(len(b)) - len(b))

k_off = p_size
r_off = k_off + align(k_size)
s_off = r_off + align(r_size)

old_k_section = data[k_off:k_off + k_size]
fdt_idx = old_k_section.rfind(b"\xd0\x0d\xfe\xed")
assert fdt_idx != -1, "Embedded DTB not found in source boot image"
orig_dtb = old_k_section[fdt_idx:]

ramdisk = data[r_off:r_off + r_size]
second = data[s_off:s_off + s_size]

new_k = open(kern_p, "rb").read()
final_k = new_k + orig_dtb

h = hashlib.sha1()
for part in [final_k, ramdisk, second]:
    h.update(part)
    h.update(struct.pack("<I", len(part)))

out_hdr = bytearray(data[:p_size])
struct.pack_into("<I", out_hdr, 8, len(final_k))
out_hdr[576:608] = h.digest().ljust(32, b"\x00")

out = bytes(out_hdr) + pad(final_k) + pad(ramdisk) + pad(second)
open(out_p, "wb").write(out)
print("OK v4: new_k=%d orig_dtb=%d total_k=%d ramdisk=%d out_size=%d" % (len(new_k), len(orig_dtb), len(final_k), len(ramdisk), len(out)))
