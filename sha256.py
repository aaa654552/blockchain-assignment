MASK_32 = 0xFFFFFFFF

INITIAL_HASH = [
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
    0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19,
]

ROUND_CONSTANTS = [
    0x428A2F98, 0x71374491, 0xB5C0FBCF, 0xE9B5DBA5, 0x3956C25B, 0x59F111F1, 0x923F82A4, 0xAB1C5ED5,
    0xD807AA98, 0x12835B01, 0x243185BE, 0x550C7DC3, 0x72BE5D74, 0x80DEB1FE, 0x9BDC06A7, 0xC19BF174,
    0xE49B69C1, 0xEFBE4786, 0x0FC19DC6, 0x240CA1CC, 0x2DE92C6F, 0x4A7484AA, 0x5CB0A9DC, 0x76F988DA,
    0x983E5152, 0xA831C66D, 0xB00327C8, 0xBF597FC7, 0xC6E00BF3, 0xD5A79147, 0x06CA6351, 0x14292967,
    0x27B70A85, 0x2E1B2138, 0x4D2C6DFC, 0x53380D13, 0x650A7354, 0x766A0ABB, 0x81C2C92E, 0x92722C85,
    0xA2BFE8A1, 0xA81A664B, 0xC24B8B70, 0xC76C51A3, 0xD192E819, 0xD6990624, 0xF40E3585, 0x106AA070,
    0x19A4C116, 0x1E376C08, 0x2748774C, 0x34B0BCB5, 0x391C0CB3, 0x4ED8AA4A, 0x5B9CCA4F, 0x682E6FF3,
    0x748F82EE, 0x78A5636F, 0x84C87814, 0x8CC70208, 0x90BEFFFA, 0xA4506CEB, 0xBEF9A3F7, 0xC67178F2,
]

def rotr(value, bits):
    return ((value >> bits) | (value << (32 - bits))) & MASK_32

def sha256(data):
    if isinstance(data, str):
        raw_bytes = bytearray(data.encode("utf-8"))
    else:
        raw_bytes = bytearray(data)

    bit_length = len(raw_bytes) * 8
    raw_bytes.append(0x80)

    while (len(raw_bytes) % 64) != 56:
        raw_bytes.append(0x00)

    for shift_index in range(7, -1, -1):
        raw_bytes.append((bit_length >> (shift_index * 8)) & 0xFF)

    hash_state = list(INITIAL_HASH)

    for offset in range(0, len(raw_bytes), 64):
        chunk = raw_bytes[offset : offset + 64]
        words = [0] * 64

        for word_index in range(16):
            base = word_index * 4
            words[word_index] = (
                (chunk[base] << 24)
                | (chunk[base + 1] << 16)
                | (chunk[base + 2] << 8)
                | chunk[base + 3]
            )

        for word_index in range(16, 64):
            s0 = (
                rotr(words[word_index - 15], 7)
                ^ rotr(words[word_index - 15], 18)
                ^ (words[word_index - 15] >> 3)
            )
            s1 = (
                rotr(words[word_index - 2], 17)
                ^ rotr(words[word_index - 2], 19)
                ^ (words[word_index - 2] >> 10)
            )
            words[word_index] = (
                words[word_index - 16]
                + s0
                + words[word_index - 7]
                + s1
            ) & MASK_32

        a, b, c, d, e, f, g, h = hash_state

        for round_index in range(64):
            big_s1 = (
                rotr(e, 6)
                ^ rotr(e, 11)
                ^ rotr(e, 25)
            )
            choice = (e & f) ^ ((~e & MASK_32) & g)
            temp1 = (
                h
                + big_s1
                + choice
                + ROUND_CONSTANTS[round_index]
                + words[round_index]
            ) & MASK_32
            big_s0 = (
                rotr(a, 2)
                ^ rotr(a, 13)
                ^ rotr(a, 22)
            )
            majority = (a & b) ^ (a & c) ^ (b & c)
            temp2 = (big_s0 + majority) & MASK_32

            h = g
            g = f
            f = e
            e = (d + temp1) & MASK_32
            d = c
            c = b
            b = a
            a = (temp1 + temp2) & MASK_32

        hash_state[0] = (hash_state[0] + a) & MASK_32
        hash_state[1] = (hash_state[1] + b) & MASK_32
        hash_state[2] = (hash_state[2] + c) & MASK_32
        hash_state[3] = (hash_state[3] + d) & MASK_32
        hash_state[4] = (hash_state[4] + e) & MASK_32
        hash_state[5] = (hash_state[5] + f) & MASK_32
        hash_state[6] = (hash_state[6] + g) & MASK_32
        hash_state[7] = (hash_state[7] + h) & MASK_32

    return "".join(f"{part:08x}" for part in hash_state)

def count_changed_bits(hash_a, hash_b):
    diff = int(hash_a, 16) ^ int(hash_b, 16)
    changed = 0
    while diff > 0:
        changed += diff & 1
        diff >>= 1
    return changed

def show_avalanche(first_text, second_text):
    first_hash = sha256(first_text)
    second_hash = sha256(second_text)
    bits_changed = count_changed_bits(first_hash, second_hash)
    print(f"Input 1: {first_text!r} -> {first_hash}")
    print(f"Input 2: {second_text!r} -> {second_hash}")
    print(f"Changed bits: {bits_changed} / 256 ({bits_changed / 256 * 100:.1f}%)")
    return bits_changed