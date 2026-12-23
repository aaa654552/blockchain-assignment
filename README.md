# Blockchain Assignment 2

A simple educational console blockchain built on top of Assignment 1. It keeps the custom SHA-256 hash function and Merkle tree from Assignment 1 as imported libraries, and adds from-scratch RSA encryption, digital signatures, wallets, UTXO transactions, Proof of Stake consensus, full verification, and an explorer.

## Warning: Learning Project Only

> **Your keys are small and this code has not been audited. Never use it for real data or real money.**

Automatically written code: `pos_client.py` (view footer helper `va_print_view_footer` and calls by Antigravity / Gemini); all other code modules: none.

## Cryptographic Algorithms

- **Hash function & Merkle tree:** Imported directly from Assignment 1 (`sha256.py` and `merkle.py`) without rewriting them.
- **Asymmetric encryption (`rsa_crypto.py`):** **RSA** implemented from scratch in Python (no `hashlib`, `rsa`, `ecdsa`, `cryptography`, `math.gcd`, or `pow(a, b, m)`).
  - Key size: **512-bit modulus `n`**, using Python big integers only for `+ - * / // %`, comparisons, bit operations, and text/byte conversion.
  - Modular exponentiation (`mod_pow`), Euclidean algorithm (`gcd`, `extended_gcd`, `mod_inverse`), and Miller-Rabin primality test (`is_probable_prime`) are all written from scratch.
- **Digital signature (`signature.py`):** Imports `sha256` from Assignment 1 and RSA operations from `rsa_crypto.py`. Because our RSA modulus `n` is 512 bits and SHA-256 produces 256 bits, the hash `h` is always smaller than `n`. (In a 64-bit version where `h mod n` is needed, many different hashes map to the same remainder modulo `n`, making collisions much easier to find.)

## Project Structure

- `sha256.py` — Assignment 1 SHA-256 library (imported, unchanged).
- `merkle.py` — Assignment 1 Merkle tree and Merkle proof library (imported, unchanged).
- `rsa_crypto.py` — Task 1: from-scratch 512-bit RSA key generation, encryption, and decryption.
- `signature.py` — Task 2: digital signature creation (`sign`), verification (`verify`), and 3-case demo (`demo_signatures`).
- `wallet.py` — Task 3: separate local wallet file (`wallet.json`, git-ignored) for storing private keys and readable account names.
- `transactions.py` — Task 4: UTXO set calculation, transaction builders (`transfer`, `stake`, `unstake`, `faucet`, `reward`, `genesis`), and all 8 validation rules.
- `pos_blockchain.py` — Task 5: Proof of Stake validator selection, block signing, 10-coin validator rewards, and 100-block experiment.
- `pos_verify.py` — Task 6: full chain verification from genesis (blocks, signatures, UTXO, validator turns, faucet/reward rules, total coin supply) and 4-attack detector.
- `pos_client.py` — Task 7: interactive console client and explorer supporting multiple clients on one shared file.
- `test_pos_blockchain.py` — unit tests for RSA, signatures, transaction rules, Proof of Stake, full verification, 4 attacks, and the demonstration scenario.
- `report/draft-2.md` — draft of Assignment 2 report explanations.

*(The Proof-of-Work mining version from Assignment 1 stays unchanged in the `assignment-1` branch.)*

## How to Run

### Requirements
- Python 3.8+ (standard library only, no external packages required).

### Start the Console Client
You can run one or two clients in separate terminal windows sharing the same blockchain file (`pos_chain.json` by default) and wallet file (`wallet.json` by default):

```bash
# Terminal 1
python3 pos_client.py pos_chain.json wallet.json

# Terminal 2
python3 pos_client.py pos_chain.json wallet.json
```

If arguments are omitted (`python3 pos_client.py`), the client uses `pos_chain.json` and `wallet.json`. When starting a new chain, the client asks for the starting validator's name (default `Victor`) and creates the genesis block with 50 locked coins. Before every action, each client reloads `pos_chain.json` so changes made in another window appear immediately.

### Run Unit Tests
```bash
python3 -m unittest test_pos_blockchain.py -v
```

### Run Digital Signature Demo
```bash
python3 signature.py
```

## Known Limits

- **Educational prototype only:** 512-bit textbook RSA without padding (OAEP/PSS) is not audited and unsafe for real funds or real data.
- **No network or file locks:** clients share a single local JSON file (`pos_chain.json`); simultaneous writes at the exact same moment are not protected by file locks.
- **No slashing or fees:** validators get a fixed 10-coin block reward and there are no transaction fees or penalties.
- **Console only:** no smart contracts, website, or graphical interface.
