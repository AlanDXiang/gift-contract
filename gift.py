from opshin.prelude import *


@dataclass()
class WithdrawDatum(PlutusData):
    """
    The Datum holds the public key hash of the authorized withdrawer.
    """
    pubkeyhash: bytes


def validator(context: ScriptContext) -> None:
    # Retrieve the datum attached to the UTxO being validated
    datum: WithdrawDatum = own_datum_unsafe(context)

    # Check if the transaction's signatories include the hash in the datum
    sig_present = False
    for s in context.transaction.signatories:
        if datum.pubkeyhash == s:
            sig_present = True

    assert sig_present, "Required signature missing"