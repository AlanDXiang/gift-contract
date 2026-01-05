import os
import sys
import time
from dotenv import load_dotenv
from blockfrost import ApiUrls
from pycardano import (
    BlockFrostChainContext,
    PaymentVerificationKey,
    PaymentSigningKey,
    Address,
    PlutusV3Script,
    plutus_script_hash,
    Network,
    TransactionBuilder,
    TransactionOutput,
    Redeemer,
    Unit,
    RawCBOR  # Required to handle raw datum from Blockfrost
)
from gift import WithdrawDatum

load_dotenv()

def get_env_val(key):
    val = os.getenv(key)
    if not val:
        raise Exception(f"Environment variable {key} is not set!")
    return val

# --- CONFIGURATION ---
network = Network.TESTNET
chain_context = BlockFrostChainContext(
    project_id=get_env_val("BLOCKFROST_ID"),
    base_url=ApiUrls.preprod.value,
)

# 1. Load Taker Keys
taker_skey = PaymentSigningKey.load(get_env_val("TAKER_KEY_PATH"))
taker_vkey = PaymentVerificationKey.from_signing_key(taker_skey)
taker_address = Address(taker_vkey.hash(), network=network)

# 2. Load Script
try:
    gift_script = PlutusV3Script.load("build/gift/script.plutus")
except FileNotFoundError:
    raise Exception("Build file not found! Run 'opshin build gift.py' first.")

script_hash = plutus_script_hash(gift_script)
script_address = Address(script_hash, network=network)

# --- FIND UTXO ---
print(f"Searching for UTxO at {script_address}...")
utxo_to_spend = None
vesting_datum = None

# We use System Time (ms) ONLY for checking the deadline locally
current_time_ms = int(time.time() * 1000)
print(f"Current System Time: {current_time_ms}")

taker_pkh_bytes = taker_vkey.hash().to_primitive()

for utxo in chain_context.utxos(str(script_address)):
    # We are looking for UTxOs with Datums (specifically Inline Datums)
    if not utxo.output.datum:
        continue

    try:
        d = utxo.output.datum

        # --- Handle RawCBOR (PyCardano doesn't auto-convert generic bytes) ---
        if isinstance(d, RawCBOR):
            try:
                d = WithdrawDatum.from_cbor(d.cbor)
            except Exception as e:
                # If datum doesn't match our specific structure, ignore it
                print(f"Found a UTxO, but datum structure doesn't match WithdrawDatum: {e}")
                continue

        # Verify 1: Is this UTxO locked for ME?
        if d.pubkeyhash == taker_pkh_bytes:
            print(f"Found UTxO! Deadline: {d.deadline}")

            # Verify 2: Has the deadline passed?
            if current_time_ms >= d.deadline:
                print(" -> Deadline passed. Claimable!")
                utxo_to_spend = utxo
                vesting_datum = d
                break
            else:
                remaining_seconds = (d.deadline - current_time_ms) / 1000
                print(f" -> Locked! Wait {remaining_seconds:.1f} more seconds.")

    except Exception as e:
        print(f"Skipping UTxO (error processing datum): {e}")
        continue

if not utxo_to_spend:
    print("No valid, claimable UTxOs found.")
    sys.exit(1)

# --- BUILD TRANSACTION ---
print("Building transaction...")
builder = TransactionBuilder(chain_context)

# 1. Set Validity Range (CRITICAL FIX)
# We must use BLOCKCHAIN SLOTS for validity_start and ttl, not milliseconds.
current_slot = chain_context.last_block_slot
print(f"Current Chain Slot: {current_slot}")

builder.validity_start = current_slot
builder.ttl = current_slot + 120  # Valid for ~2 minutes (120 slots)

# 2. Script Input
redeemer = Redeemer(Unit())

# We pass 'None' for the datum because it is already INLINE on the UTxO.
# The blockchain will read it directly from the input.
builder.add_script_input(utxo_to_spend, gift_script, None, redeemer)

# 3. Output to Taker
# We calculate a flat amount (e.g. 48 ADA) or you could calculate (input_amount - fee)
builder.add_output(TransactionOutput(taker_address, 50000000))

# 4. Required Signer
builder.required_signers = [taker_vkey.hash()]

# --- SIGN AND SUBMIT ---
signed_tx = builder.build_and_sign([taker_skey], taker_address)

print("Submitting Unlock Transaction...")
chain_context.submit_tx(signed_tx.to_cbor_hex())
print(f"TxID: {signed_tx.id}")