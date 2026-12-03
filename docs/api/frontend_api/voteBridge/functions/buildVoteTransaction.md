[**wallet-frontend**](../../README.md)

***

[wallet-frontend](../../README.md) / [voteBridge](../README.md) / buildVoteTransaction

# Function: buildVoteTransaction()

> **buildVoteTransaction**(`req`, `suggestedParams`): `Transaction`

Defined in: [voteBridge.ts:95](https://github.com/asastats/frontend/blob/main/wallet/src/voteBridge.ts#L95)

Build the unsigned `vote` application call.

The fee is twice the minimum, flat: the call pays for its inner `votes_of` call.

## Parameters

### req

[`VoteRequest`](../interfaces/VoteRequest.md)

The vote.

### suggestedParams

`any`

algod suggested parameters.

## Returns

`Transaction`

The transaction.
