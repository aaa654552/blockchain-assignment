# Assignment 2 draft

## Statement of contribution (first page)

I wrote the code for all 7 tasks, the unit tests, and the explanations in this draft myself. AI was not used anywhere in the code except for reviewing the repository against the requirements, adding the `va_print_view_footer` footer in `pos_client.py`, and updating `README.md` and `PROMPTS.md` (done by Antigravity / Gemini).

## Git repository

- Repository: https://github.com/aaa654552/blockchain-assignment
- Branch: `assignment-2`
- Last commit of Assignment 1: `10364de557899d6934f590ef16e3aa2f5e0d51fd`
- Full hash of last commit of Assignment 2: `<PASTE git rev-parse HEAD HERE>`

```text
    18	aaa654552
     3	Gemini

12fe0df [AI] update README.md and PROMPTS.md by Gemini
8471c0b view by assistant
07ad7be add unit tests for Assignment 2
4cc8f64 task 6: full chain verification and 4 attacks demo
abc2e2c task 5: Proof of Stake consensus and 100-block experiment
354dfc2 task 4: UTXO transactions and 8 validation rules
f2d9164 task 3: accounts and separate wallet file
a8b2b73 task 2: digital signature using custom sha256 and rsa
bb89043 task 1: RSA encryption from scratch
10364de Another correction
```

## Contribution by task

| Task | Done by me | Done by others or by tools (which) | Commits |
| --- | --- | --- | --- |
| 1. Asymmetric encryption | RSA math (`mod_pow`, `gcd`, `extended_gcd`, `mod_inverse`, Miller-Rabin), key generation, `encrypt`/`decrypt` | none | `bb89043` |
| 2. Digital signature | `sign`, `verify`, and 3-case demo importing own `sha256` and `rsa_crypto` | none | `a8b2b73` |
| 3. Accounts and wallets | Accounts, separate wallet file (`wallet.json`), address formatting, and faucet | none | `f2d9164` |
| 4. Transactions and UTXO | UTXO set calculation, transaction builders, and all 8 validation rules | none | `354dfc2` |
| 5. Proof of Stake | Validator selection, block signing, 10-coin rewards, and 100-block experiment | none | `abc2e2c` |
| 6. Full verification | Full chain verification from genesis and 4-attack demo | none | `4cc8f64` |
| 7. Console client and explorer | Console client, block explorer, account history, and transaction search | Gemini: `va_print_view_footer` helper and footer calls | `8471c0b` |

## Screenshots checklist

1. 3 accounts (Victor, Alice, Bob) with available and locked balances.
2. 3 transactions between them.
3. Blocks with these transactions opened in the explorer.
4. Two clients open with the same `pos_chain.json` file, a valid `Verify`, and one detected attack.
5. Output of the 100-block Proof of Stake experiment.

---

## Task 1. Asymmetric encryption (`rsa_crypto.py`, lines 4–16)
- **Written by:** Me
- **Use of tools:** not used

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

This function calculates `(base ** exp) % mod` from scratch without using Python's built-in `pow(a, b, m)`. It checks the bits of the exponent one by one, squaring `base` each step and multiplying into `result` when the bit is 1. This is the main math part of RSA because we use it for prime checks, encrypting, decrypting, and signing.

## Task 2. Digital signature (`signature.py`, lines 13–31)
- **Written by:** Me
- **Use of tools:** not used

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

This code creates and checks digital signatures by importing our own `sha256` from Assignment 1 and our own RSA functions from Task 1. To sign a message, we hash it to a number and apply the private key. To verify, we apply the public key to the signature and check if we get the same hash back. If the message changed or the wrong public key is used, `verify` returns `False`.

## Task 3. Accounts and wallets (`wallet.py`, lines 18–31)
- **Written by:** Me
- **Use of tools:** not used

    def create_wallet_account(wallet_path, name, bits=512):
        name = name.strip()
        if not name:
            raise ValueError("Account name cannot be empty")
        public_key, private_key = generate_keys(bits=bits)
        address = public_key_to_address(public_key)
        wallet = load_wallet(wallet_path)
        wallet["accounts"][address] = {
            "name": name,
            "public_key": public_key,
            "private_key": private_key,
        }
        save_wallet(wallet_path, wallet)
        return name, address, public_key

This function makes a new account by generating a fresh 512-bit RSA key pair. The public key becomes the account address, and the private key is saved only in the separate `wallet.json` file (never in the shared blockchain file). Each account also gets a short readable name so it is easy to read in the console.

## Task 4. Transactions and UTXO (`transactions.py`, lines 149–167)
- **Written by:** Me
- **Use of tools:** not used

    for inp in inputs:
        key = (inp.get("tx_id"), inp.get("output_index"))
        if key in seen_in_tx or key in waiting_spent:
            return False, "same output is used twice (double spend)"
        seen_in_tx.add(key)

        utxo = utxo_set.get(key)
        if utxo is None:
            return False, "input does not exist or is already spent"

        owner = utxo["address"]
        if sender_address is None:
            sender_address = owner
        elif owner != sender_address:
            return False, "input does not belong to the sender"

        if tx_type in ("transfer", "stake") and utxo["locked"]:
            return False, f"{tx_type} cannot spend a locked output"

This loop checks every input of a transaction against the current UTXO set before we accept it. It makes sure the output really exists, is not spent twice in the same transaction or in waiting transactions, and belongs to the sender. It also blocks normal transfers and stakes from spending locked coins, and checks the sender's signature right after.

## Task 5. Proof of Stake (`pos_blockchain.py`, lines 106–120)
- **Written by:** Me
- **Use of tools:** not used

    def choose_validator(previous_hash, block_number, stakes):
        total_stake = sum(s for s in stakes.values() if s > 0)
        if total_stake <= 0:
            raise ValueError("Total stake must be positive to choose a validator")
        seed = int(sha256(f"{previous_hash}{block_number}"), 16)
        ticket = seed % total_stake
        running = 0
        for address in sorted(stakes.keys()):
            stake = stakes[address]
            if stake <= 0:
                continue
            running += stake
            if running > ticket:
                return address

This function picks which validator creates the next block instead of Proof of Work mining. It hashes the previous block hash plus the block number to get a `ticket` from `0` to `total_stake - 1`. Then it loops through validators sorted by address and adds up their stakes until the sum is bigger than `ticket`. Because everyone uses the same formula and the stakes from before the block, anyone can check that the right validator was chosen.

## Task 6. Full verification (`pos_verify.py`, lines 57–74)
- **Written by:** Me
- **Use of tools:** not used

    if expected_index > 0:
        stakes_before = get_stakes(utxo_set)
        if not stakes_before:
            return False, f"Block {expected_index}: no stakes exist before this block"
        expected_validator = choose_validator(
            blocks[expected_index - 1]["hash"],
            expected_index,
            stakes_before,
        )
        actual_validator = header.get("validator")
        if actual_validator != expected_validator:
            return False, f"Block {expected_index}: wrong validator"
        val_pub = address_to_public_key(actual_validator)
        if not verify(block["hash"], header.get("signature", ""), val_pub):
            return False, f"Block {expected_index}: wrong signature"

During full verification, we start from an empty UTXO set and replay every block from genesis. Before applying a block's transactions, this part checks that the block was created by the validator chosen by the stakes that existed before this block, and that the validator's signature on the block hash is valid. Together with UTXO replay and total coin count checks, this catches changed amounts, double spends, fake signatures, and wrong validators.

## Task 7. Console client and explorer (`pos_client.py`, lines 82–87)
- **Written by:** Me (this snippet); Gemini added `va_print_view_footer` and view footer calls in `pos_client.py`
- **Use of tools:** Asked Gemini to review repository compliance and add the missing `View:` footer on every screen.

    def show_account_history(data, address):
        names = data.get("account_names", {})
        utxo_set = build_utxo_set(data["blocks"])
        avail, locked = get_balance(utxo_set, address)
        print(f"\nAccount: {format_account(address, names)}   Available: {avail}   Locked: {locked}")
        print(f"{'Block':<7} {'Type':<10} {'From / To':<22} {'Amount':>8}")

This function shows one account's available balance, locked balance, and full list of confirmed transactions in a clean table. It calculates the balance directly from the UTXO set and scans all blocks to display faucets, rewards, transfers, stakes, and unstakes for that account. Because the client reloads `pos_chain.json` before every menu action, two clients open on the same file always see up-to-date data.

---

## Statement of contribution (last page)

I wrote the code for all 7 tasks, the unit tests, and the explanations in this draft myself. AI was not used anywhere in the code except for reviewing the repository against the requirements, adding the `va_print_view_footer` footer in `pos_client.py`, and updating `README.md` and `PROMPTS.md` (done by Gemini).