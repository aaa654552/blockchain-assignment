from rsa_crypto import decrypt_int, encrypt_int, generate_keys
from sha256 import sha256


def _hash_to_int(message, modulus):
    digest_hex = sha256(message)
    h = int(digest_hex, 16)
    if h >= modulus:
        h = h % modulus
    return h


def sign(message, private_key):
    h = _hash_to_int(message, private_key["n"])
    sig_int = decrypt_int(h, private_key)
    return f"{sig_int:x}"


def verify(message, signature, public_key):
    if not isinstance(signature, str) or not signature:
        return False
    try:
        sig_int = int(signature, 16)
    except ValueError:
        return False
    n = public_key["n"]
    if sig_int < 0 or sig_int >= n:
        return False
    h = _hash_to_int(message, n)
    recovered = encrypt_int(sig_int, public_key)
    return recovered == h


def demo_signatures():
    pub1, priv1 = generate_keys(512)
    pub2, _ = generate_keys(512)
    msg = "Alice pays Bob 30 coins"
    sig = sign(msg, priv1)

    case_valid = verify(msg, sig, pub1)
    case_changed = verify("Alice pays Bob 300 coins", sig, pub1)
    case_wrong_key = verify(msg, sig, pub2)

    print("Digital signature demo:")
    print(f"  1. Valid signature:   {case_valid}")
    print(f"  2. Changed message:   {case_changed}")
    print(f"  3. Wrong public key:  {case_wrong_key}")
    return case_valid, case_changed, case_wrong_key


if __name__ == "__main__":
    demo_signatures()
