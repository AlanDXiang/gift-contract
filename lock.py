import os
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
    datum_hash,
)
from gift import WithdrawDatum

# --- CONFIGURATION HELPER ---
def get_env_val(key):
    val = os.environ.get(key)
    if not val:
        raise Exception(f"Environment variable {key} is not set!")
    return val

# --- SETUP ---
network = Network.TESTNET # Use TESTNET for Preprod/Preview

# 1. Load Chain Context
chain_context = BlockFrostChainContext(
    project_id=get_env_val("BLOCKFROST_ID"),
    base_url=ApiUrls.preprod.value,
)

# 2. Load Giver Keys (The person sending funds)
giver_skey = PaymentSigningKey.load(get_env_val("GIVER_KEY_PATH"))
giver_vkey = PaymentVerificationKey.from_signing_key(giver_skey)
giver_address = Address(giver_vkey.hash(), network=network)

# 3. Load Taker Keys (The person receiving the gift)
# We load the SKey here just to derive the VKey for the datum
taker_skey = PaymentSigningKey.load(get_env_val("TAKER_KEY_PATH"))
taker_vkey = PaymentVerificationKey.from_signing_key(taker_skey)

# 4. Load Script
# Ensure you have run `opshin build gift.py` before this
gift_script = PlutusV3Script.load("build/gift/script.plutus")
script_hash = plutus_script_hash(gift_script)
script_address = Address(script_hash, network=network)

print(f"Script Address: {script_address}")
print(f"Giver Address: {giver_address}")

# --- BUILD TRANSACTION ---
builder = TransactionBuilder(chain_context)
builder.add_input_address(giver_address)

# Create the Datum: We wrap the Taker's PubKeyHash
datum = WithdrawDatum(taker_vkey.hash().to_primitive())

# Add the output: Script Address + 50 ADA + Datum Hash
builder.add_output(
    TransactionOutput(
        script_address,
        50000000, # 50 ADA
        datum_hash=datum_hash(datum)
    )
)

# --- SIGN AND SUBMIT ---
signed_tx = builder.build_and_sign([giver_skey], giver_address)

print("Submitting Lock Transaction...")
chain_context.submit_tx(signed_tx.to_cbor_hex())
print(f"TxID: {signed_tx.id}")