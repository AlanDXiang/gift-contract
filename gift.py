from opshin.prelude import *


@dataclass()
class WithdrawDatum(PlutusData):
    pubkeyhash: bytes
    deadline: POSIXTime


def validator(context: ScriptContext) -> None:
    datum: WithdrawDatum = own_datum_unsafe(context)

    # 1. Check Signature
    sig_present = False
    for s in context.transaction.signatories:
        if datum.pubkeyhash == s:
            sig_present = True
    assert sig_present, "Required signature missing"

    # 2. Check Deadline
    # We retrieve the lower bound limit of the transaction validity range.
    lower_limit = context.transaction.validity_range.lower_bound.limit

    # The limit is a Union: NegInf | Finite | PosInf.
    # We must ensure it is 'Finite' (an actual number) before comparing.
    if isinstance(lower_limit, FinitePOSIXTime):
        # Unwrap the integer timestamp from the wrapper
        current_tx_time = lower_limit.time

        assert current_tx_time >= datum.deadline, "Error: Vesting deadline not yet reached."

    else:
        # If the lower bound is Infinite (NegInf), we cannot verify the time passed.
        assert False, "Error: Transaction validity lower bound must be finite."