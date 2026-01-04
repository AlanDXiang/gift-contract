import os
import sys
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
    datum_hash,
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

# 1. Load Taker Keys (The person unlocking)
taker_skey = PaymentSigningKey.load(get_env_val("TAKER_KEY_PATH"))
taker_vkey = PaymentVerificationKey.from_signing_key(taker_skey)
taker_address = Address(taker_vkey.hash(), network=network)

# 2. Load Script
gift_script = PlutusV3Script.load("build/gift/script.plutus")
script_hash = plutus_script_hash(gift_script)
script_address = Address(script_hash, network=network)

# --- RECONSTRUCT DATUM ---
# We use the hash from our derived VKey to find the specific UTxO meant for us
datum = WithdrawDatum(taker_vkey.hash().to_primitive())
target_datum_hash = datum_hash(datum)

# --- FIND UTXO ---
print(f"Searching for UTxO at {script_address}...")
utxo_to_spend = None

for utxo in chain_context.utxos(str(script_address)):
    if utxo.output.datum_hash == target_datum_hash:
        utxo_to_spend = utxo
        break

if not utxo_to_spend:
    print("No matching UTxO found! Wait for confirmation.")
    sys.exit(1)

print(f"Found UTxO: {utxo_to_spend.input.transaction_id}")

# --- BUILD TRANSACTION ---
builder = TransactionBuilder(chain_context)

# 1. Script Input
# We use Unit() as the redeemer because our validator ignores it
redeemer = Redeemer(Unit())
builder.add_script_input(utxo_to_spend, gift_script, datum, redeemer)

# 2. Output to Taker
# We take approx 48 ADA (leaving 2 ADA buffer for fees/min-ada)
take_output = TransactionOutput(taker_address, 48000000)
builder.add_output(take_output)

# 3. REQUIRED SIGNER
# Crucial: We must explicitly state that the Taker is signing this
builder.required_signers = [taker_vkey.hash()]

# --- SIGN AND SUBMIT ---
signed_tx = builder.build_and_sign([taker_skey], taker_address)

print("Submitting Unlock Transaction...")
chain_context.submit_tx(signed_tx.to_cbor_hex())
print(f"TxID: {signed_tx.id}")