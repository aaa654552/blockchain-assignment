<!-- This file (README.md) was written by Gemini. [AI] -->

# Blockchain Assignment 1

A simple educational console blockchain implementing Bitcoin-style Proof-of-Work mining, a custom SHA-256 hash function, Merkle trees with Merkle proofs, and chain verification.

*Note: This `README.md` file was written with the help of Gemini. The source code and tests were written by Uvazyrov Akylzhan.*

## Warning: Learning Project Only

> **This code is simplified and has not been audited. Never use it for real data or real money.**

**Files containing machine-generated lines:**
- Source code files: `none`
- Documentation: `README.md` (written by Gemini)

## Hash Algorithm

- **Chosen algorithm:** **SHA-256** (implemented from scratch in `sha256.py` using only standard Python variables, bitwise/arithmetic operators, loops, lists, and byte/hex conversions — without `hashlib` or any other cryptographic library).
- **Separation:** The hash function is placed in its own standalone module (`sha256.py`) and imported by the blockchain modules (`merkle.py`, `blocks.py`) using standard Python `import`.

## Project Structure

- `sha256.py` — standalone SHA-256 implementation (`sha256`) and avalanche effect helpers (`count_changed_bits`, `show_avalanche`).
- `merkle.py` — Merkle tree root calculation (`merkle_root`), Merkle proof generation (`merkle_proof`), and proof verification (`verify_merkle_proof`).
- `blocks.py` — block header hashing (`compute_block_hash`), genesis block creation (`create_genesis_block`), and shared JSON storage (`load_chain`, `save_chain`, `add_record`).
- `mining.py` — Proof-of-Work block mining (`mine_block`) searching for a nonce whose block hash starts with `00`.
- `verify.py` — full blockchain validation (`check_blockchain`) from the genesis block.
- `client.py` — interactive console client supporting multiple simultaneous instances sharing one file.
- `test_blockchain.py` — unit tests for SHA-256, Merkle tree/proofs, mining, and verification.
- `PROMPTS.md` — log of prompts sent to AI tools.
- `report/draft.md` — student-written draft of report explanations.

**Parts with `_generated` ending (Section 1.2):** None. All modules and functions have ordinary names because they were designed and written manually by the author without automated code generation.

## Authorship of the Merkle Tree Code (Task 2)

The Merkle tree and Merkle proof code in `merkle.py` was written manually by **Uvazyrov Akylzhan**.

## How to Run

### Requirements
- Python 3.8+ (standard library only, no external packages required).

### Start the Console Client
You can run one or multiple clients in separate terminal windows sharing the same blockchain file (`chain.json` by default):

```bash
# Terminal 1
python3 client.py Miner1 chain.json

# Terminal 2
python3 client.py Miner2 chain.json
```

If arguments are omitted (`python3 client.py`), the client asks for the miner's name and uses `chain.json`. Before every command, each client reloads the shared file so blocks mined in another window appear immediately.

### Run Unit Tests
```bash
python3 -m unittest test_blockchain.py -v
```

## Known Limits

- **Educational prototype only:** not audited and unsafe for real funds or sensitive data.
- **No cryptography beyond hashing:** no accounts, public/private keys, digital signatures, or balance checks.
- **No network or concurrency control:** clients share a single local JSON file (`chain.json`); simultaneous mining by two clients at the exact same moment is not handled with file locks.
- **Minimal Proof-of-Work difficulty:** fixed to two leading hexadecimal zeros (`00`, ~256 attempts on average), so an attacker could easily re-mine altered blocks locally.
- **Console only:** no smart contracts or graphical/web interface.