[**wallet-frontend**](../../README.md)

***

[wallet-frontend](../../README.md) / [voteBridge](../README.md) / voteBoxes

# Function: voteBoxes()

> **voteBoxes**(`req`): `object`[]

Defined in: [voteBridge.ts:76](https://github.com/asastats/frontend/blob/main/wallet/src/voteBridge.ts#L76)

Box references the `vote` call needs; the names match `dapp/helpers.py`.

## Parameters

### req

[`VoteRequest`](../interfaces/VoteRequest.md)

The vote.

## Returns

`object`[]

session box `s`+id, ballot box `v`+id+seat, and the Permission dApp's seat box.
