import copy
import os
import tempfile
import unittest

from pos_blockchain import (
    add_waiting_transaction,
    choose_validator,
    create_account_with_faucet,
    create_pos_block,
    init_pos_chain,
    load_pos_chain,
    run_pos_experiment,
)
from pos_verify import run_four_attacks, verify_pos_blockchain, verify_pos_data
from rsa_crypto import (
    decrypt,
    decrypt_int,
    encrypt,
    encrypt_int,
    gcd,
    generate_keys,
    is_probable_prime,
    mod_inverse,
    mod_pow,
)
from signature import sign, verify
from transactions import (
    build_stake_tx,
    build_transfer_tx,
    build_unstake_tx,
    build_utxo_set,
    compute_tx_id,
    get_balance,
    validate_transaction,
)
from wallet import get_private_key


class TestAssignment2(unittest.TestCase):
    def test_rsa_math_and_textbook_example(self):
        self.assertEqual(gcd(48, 18), 6)
        self.assertEqual(mod_pow(2, 10, 1000), 24)
        self.assertEqual(mod_inverse(17, 3120), 2753)
        self.assertTrue(is_probable_prime(61))
        self.assertTrue(is_probable_prime(53))
        self.assertFalse(is_probable_prime(3233))

        pub = {"e": 17, "n": 3233}
        priv = {"d": 2753, "n": 3233}
        c = encrypt_int(65, pub)
        self.assertEqual(c, 2790)
        self.assertEqual(decrypt_int(c, priv), 65)

    def test_rsa_512bit_encrypt_decrypt_and_wrong_key(self):
        pub1, priv1 = generate_keys(512)
        pub2, priv2 = generate_keys(512)
        self.assertGreaterEqual(pub1["n"].bit_length(), 512)
        self.assertNotEqual(pub1["n"], pub2["n"])

        long_msg = "Blockchain Assignment 2: RSA encryption with multi-chunk support! " * 3
        ct = encrypt(long_msg, pub1)
        self.assertGreater(len(ct), 1)
        self.assertEqual(decrypt(ct, priv1), long_msg)
        self.assertNotEqual(decrypt(ct, priv2), long_msg)

    def test_digital_signature_three_cases(self):
        pub1, priv1 = generate_keys(512)
        pub2, _ = generate_keys(512)
        msg = "Alice -> Bob: 30"
        sig = sign(msg, priv1)

        self.assertTrue(verify(msg, sig, pub1))
        self.assertFalse(verify("Alice -> Bob: 300", sig, pub1))
        self.assertFalse(verify(msg, sig, pub2))

    def test_transaction_validation_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            chain_path = os.path.join(tmp, "pos_chain.json")
            wallet_path = os.path.join(tmp, "wallet.json")
            _, victor_addr = init_pos_chain(chain_path, wallet_path, "Victor", bits=512)
            _, alice_addr, _ = create_account_with_faucet(chain_path, wallet_path, "Alice", bits=512)
            _, bob_addr, _ = create_account_with_faucet(chain_path, wallet_path, "Bob", bits=512)
            ok, _, _ = create_pos_block(chain_path, wallet_path)
            self.assertTrue(ok)

            data = load_pos_chain(chain_path)
            utxo = build_utxo_set(data["blocks"])
            alice_priv = get_private_key(wallet_path, alice_addr)
            bob_priv = get_private_key(wallet_path, bob_addr)
            victor_priv = get_private_key(wallet_path, victor_addr)

            tx_ok, err = build_transfer_tx(alice_addr, alice_priv, bob_addr, 30, utxo)
            self.assertIsNone(err)
            self.assertEqual(len(tx_ok["outputs"]), 2)

            tx_bad1 = copy.deepcopy(tx_ok)
            tx_bad1["inputs"][0]["tx_id"] = "0" * 64
            tx_bad1["id"] = compute_tx_id(tx_bad1)
            ok1, _ = validate_transaction(tx_bad1, utxo)
            self.assertFalse(ok1)

            ok2, _ = validate_transaction(tx_ok, utxo, waiting_txs=[tx_ok])
            self.assertFalse(ok2)

            ok3, _ = validate_transaction(tx_ok, utxo, expected_sender=bob_addr)
            self.assertFalse(ok3)

            tx_bad4 = copy.deepcopy(tx_ok)
            tx_bad4["inputs"][0]["signature"] = "abcd1234"
            ok4, _ = validate_transaction(tx_bad4, utxo)
            self.assertFalse(ok4)

            _, err5a = build_transfer_tx(alice_addr, alice_priv, bob_addr, 0, utxo)
            _, err5b = build_transfer_tx(alice_addr, alice_priv, bob_addr, -5, utxo)
            _, err5c = build_transfer_tx(alice_addr, alice_priv, bob_addr, 10.5, utxo)
            self.assertIsNotNone(err5a)
            self.assertIsNotNone(err5b)
            self.assertIsNotNone(err5c)

            tx_bad6 = copy.deepcopy(tx_ok)
            tx_bad6["outputs"][0]["amount"] += 5
            tx_bad6["id"] = compute_tx_id(tx_bad6)
            ok6, _ = validate_transaction(tx_bad6, utxo)
            self.assertFalse(ok6)

            locked_key = next(k for k, v in utxo.items() if v["locked"] and v["address"] == victor_addr)
            tx_bad7 = {
                "type": "transfer",
                "inputs": [{"tx_id": locked_key[0], "output_index": locked_key[1], "signature": ""}],
                "outputs": [{"address": bob_addr, "amount": 50, "locked": False}],
                "note": "spend locked",
                "timestamp": "2026-01-01 00:00:00 UTC",
            }
            tx_bad7["id"] = compute_tx_id(tx_bad7)
            ok7, _ = validate_transaction(tx_bad7, utxo)
            self.assertFalse(ok7)

            _, err8 = build_unstake_tx(victor_addr, victor_priv, 50, utxo)
            self.assertIsNotNone(err8)

            with open(chain_path, "r", encoding="utf-8") as f:
                chain_text = f.read()
            self.assertNotIn("private_key", chain_text)
            self.assertNotIn(str(alice_priv["d"]), chain_text)

    def test_demonstration_scenario_and_four_attacks(self):
        with tempfile.TemporaryDirectory() as tmp:
            chain_path = os.path.join(tmp, "pos_chain.json")
            wallet_path = os.path.join(tmp, "wallet.json")
            empty_wallet = os.path.join(tmp, "wallet2.json")

            _, victor = init_pos_chain(chain_path, wallet_path, "Victor", bits=512)

            _, alice, _ = create_account_with_faucet(chain_path, wallet_path, "Alice", bits=512)
            _, bob, _ = create_account_with_faucet(chain_path, wallet_path, "Bob", bits=512)
            ok, _, _ = create_pos_block(chain_path, wallet_path)
            self.assertTrue(ok)

            utxo = build_utxo_set(load_pos_chain(chain_path)["blocks"])
            self.assertEqual(get_balance(utxo, alice), (100, 0))
            self.assertEqual(get_balance(utxo, bob), (100, 0))
            self.assertEqual(get_balance(utxo, victor), (10, 50))

            ok_no_key, msg_no_key, _ = create_pos_block(chain_path, empty_wallet)
            self.assertFalse(ok_no_key)
            self.assertIn("Victor", msg_no_key)

            alice_priv = get_private_key(wallet_path, alice)
            tx1, err = build_transfer_tx(alice, alice_priv, bob, 30, utxo, note="for lunch")
            self.assertIsNone(err)
            ok, _ = add_waiting_transaction(chain_path, tx1)
            self.assertTrue(ok)
            ok, _, _ = create_pos_block(chain_path, wallet_path)
            self.assertTrue(ok)

            utxo = build_utxo_set(load_pos_chain(chain_path)["blocks"])
            self.assertEqual(get_balance(utxo, alice), (70, 0))
            self.assertEqual(get_balance(utxo, bob), (130, 0))
            self.assertEqual(get_balance(utxo, victor), (20, 50))

            _, err = build_transfer_tx(alice, alice_priv, bob, 500, utxo)
            self.assertIsNotNone(err)

            bob_priv = get_private_key(wallet_path, bob)
            stake_tx, err = build_stake_tx(bob, bob_priv, 50, utxo)
            self.assertIsNone(err)
            ok, _ = add_waiting_transaction(chain_path, stake_tx)
            self.assertTrue(ok)
            ok, _, _ = create_pos_block(chain_path, wallet_path)
            self.assertTrue(ok)

            utxo = build_utxo_set(load_pos_chain(chain_path)["blocks"])
            self.assertEqual(get_balance(utxo, bob), (80, 50))
            _, err = build_transfer_tx(bob, bob_priv, alice, 130, utxo)
            self.assertIsNotNone(err)

            validators_seen = set()
            for _ in range(15):
                ok, _, blk = create_pos_block(chain_path, wallet_path)
                self.assertTrue(ok)
                validators_seen.add(blk["header"]["validator"])
            self.assertIn(victor, validators_seen)
            self.assertIn(bob, validators_seen)

            ok_v, msg_v = verify_pos_blockchain(chain_path)
            self.assertTrue(ok_v, msg_v)

            attack_results = run_four_attacks(chain_path)
            self.assertEqual(len(attack_results), 4)
            for label, ok_a, msg_a in attack_results:
                self.assertFalse(ok_a, f"Attack {label} was not detected!")

    def test_pos_100_block_experiment(self):
        results = run_pos_experiment(num_blocks=100, stakes_spec=(("Victor", 50), ("Bob", 30), ("Alice", 20)))
        self.assertEqual(sum(r["blocks"] for r in results), 100)
        by_name = {r["name"]: r for r in results}
        self.assertGreater(by_name["Victor"]["blocks"], by_name["Alice"]["blocks"])


if __name__ == "__main__":
    unittest.main()
