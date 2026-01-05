import os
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
    # datum_hash, # We don't need this anymore for Inline Datums
)
# Ensure gift.py is in the same folder or python path
from gift import WithdrawDatum

# Load environment variables from .env file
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

# 1. Load Giver Keys (The person sending funds)
giver_skey = PaymentSigningKey.load(get_env_val("GIVER_KEY_PATH"))
giver_vkey = PaymentVerificationKey.from_signing_key(giver_skey)
giver_address = Address(giver_vkey.hash(), network=network)

# 2. Load Taker Address (The recipient)
taker_addr_str = get_env_val("TAKER_ADDRESS")
taker_address = Address.from_primitive(taker_addr_str)

# --- CRITICAL STEP: Extract Hash from Address ---
taker_pkh_bytes = taker_address.payment_part.to_primitive()

print(f"Loaded Giver: {giver_address}")
print(f"Target Taker: {taker_address}")

# 3. Load Script
# Ensure the script is built first using `opshin build gift.py`
try:
    gift_script = PlutusV3Script.load("build/gift/script.plutus")
except FileNotFoundError:
    raise Exception("Build file not found! Run 'opshin build gift.py' first.")

script_hash = plutus_script_hash(gift_script)
script_address = Address(script_hash, network=network)

print(f"Contract Address: {script_address}")

# --- NEW: CALCULATE DEADLINE ---
wait_minutes = 5  # <--- SET YOUR WAIT TIME HERE
current_time_ms = int(time.time() * 1000)
wait_ms = wait_minutes * 60 * 1000
deadline_ms = current_time_ms + wait_ms

print(f"Current Time (ms): {current_time_ms}")
print(f"Unlock Time (ms):  {deadline_ms} (+{wait_minutes} minutes)")

# --- BUILD TRANSACTION ---
builder = TransactionBuilder(chain_context)
builder.add_input_address(giver_address)

# Create the Datum with BOTH required fields
datum = WithdrawDatum(
    pubkeyhash=taker_pkh_bytes,
    deadline=deadline_ms
)

# Output: Script Address + 50 ADA + Inline Datum
# We use 'datum=datum' (Inline Datum) so the data is visible on-chain.
builder.add_output(
    TransactionOutput(
        script_address,
        52000000,
        datum=datum
    )
)

# --- SIGN AND SUBMIT ---
signed_tx = builder.build_and_sign([giver_skey], giver_address)

print("Submitting Lock Transaction...")
chain_context.submit_tx(signed_tx.to_cbor_hex())
print(f"TxID: {signed_tx.id}")
print("Funds locked! Wait for the deadline before running unlock.py.")