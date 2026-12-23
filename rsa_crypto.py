import random


def mod_pow(base, exp, mod):
    if mod == 1:
        return 0
    if exp < 0:
        raise ValueError("Negative exponent is not supported")
    result = 1
    base = base % mod
    while exp > 0:
        if exp & 1:
            result = (result * base) % mod
        exp >>= 1
        base = (base * base) % mod
    return result


def gcd(a, b):
    a, b = abs(a), abs(b)
    while b != 0:
        a, b = b, a % b
    return a


def extended_gcd(a, b):
    old_r, r = a, b
    old_s, s = 1, 0
    old_t, t = 0, 1
    while r != 0:
        quotient = old_r // r
        old_r, r = r, old_r - quotient * r
        old_s, s = s, old_s - quotient * s
        old_t, t = t, old_t - quotient * t
    return old_r, old_s, old_t


def mod_inverse(a, m):
    g, x, _ = extended_gcd(a % m, m)
    if g != 1:
        raise ValueError("Modular inverse does not exist")
    return x % m


SMALL_PRIMES = [
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37,
    41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97,
]


def is_probable_prime(n, rounds=20):
    if n < 2:
        return False
    for p in SMALL_PRIMES:
        if n == p:
            return True
        if n % p == 0:
            return False

    r = 0
    d = n - 1
    while (d & 1) == 0:
        d >>= 1
        r += 1

    for _ in range(rounds):
        a = random.randrange(2, n - 1)
        x = mod_pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(r - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def generate_prime(bits):
    if bits < 2:
        raise ValueError("Bit length must be at least 2")
    while True:
        candidate = random.getrandbits(bits)
        candidate |= (1 << (bits - 1)) | (1 << (bits - 2)) | 1
        if is_probable_prime(candidate):
            return candidate


def generate_keys(bits=512):
    if bits < 16:
        raise ValueError("Key size must be at least 16 bits")
    half = bits // 2
    e = 65537
    while True:
        p = generate_prime(half)
        q = generate_prime(bits - half)
        if p == q:
            continue
        n = p * q
        if n.bit_length() < bits:
            continue
        phi = (p - 1) * (q - 1)
        if gcd(e, phi) == 1:
            d = mod_inverse(e, phi)
            public_key = {"e": e, "n": n}
            private_key = {"d": d, "n": n}
            return public_key, private_key


def public_key_to_address(public_key):
    return f"{public_key['n']:x}:{public_key['e']:x}"


def address_to_public_key(address):
    parts = address.split(":")
    if len(parts) != 2:
        raise ValueError("Invalid public key address format")
    return {"n": int(parts[0], 16), "e": int(parts[1], 16)}


def encrypt_int(m, public_key):
    n = public_key["n"]
    if m < 0 or m >= n:
        raise ValueError("Integer message must satisfy 0 <= m < n")
    return mod_pow(m, public_key["e"], n)


def decrypt_int(c, private_key):
    n = private_key["n"]
    if c < 0 or c >= n:
        raise ValueError("Integer ciphertext must satisfy 0 <= c < n")
    return mod_pow(c, private_key["d"], n)


def encrypt(message, public_key):
    raw = message.encode("utf-8") if isinstance(message, str) else bytes(message)
    n = public_key["n"]
    max_chunk = (n.bit_length() - 1) // 8 - 1
    if max_chunk < 1:
        raise ValueError("Modulus n is too small for byte-level encryption")

    if not raw:
        chunks = [b""]
    else:
        chunks = [raw[i : i + max_chunk] for i in range(0, len(raw), max_chunk)]

    encrypted_chunks = []
    for chunk in chunks:
        m = int.from_bytes(b"\x01" + chunk, "big")
        c = encrypt_int(m, public_key)
        encrypted_chunks.append(f"{c:x}")
    return encrypted_chunks


def decrypt(ciphertext, private_key):
    output = bytearray()
    for hex_chunk in ciphertext:
        c = int(hex_chunk, 16)
        m = decrypt_int(c, private_key)
        byte_len = (m.bit_length() + 7) // 8
        raw_chunk = m.to_bytes(max(1, byte_len), "big")
        if raw_chunk[0] == 1:
            output.extend(raw_chunk[1:])
        else:
            output.extend(raw_chunk)
    return output.decode("utf-8", errors="replace")
