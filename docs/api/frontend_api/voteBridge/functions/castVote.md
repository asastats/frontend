[**wallet-frontend**](../../README.md)

***

[wallet-frontend](../../README.md) / [voteBridge](../README.md) / castVote

# Function: castVote()

> **castVote**(`req`, `deps`): `Promise`\<`string`\>

Defined in: [voteBridge.ts:122](https://github.com/asastats/frontend/blob/main/wallet/src/voteBridge.ts#L122)

Vote as `req.seat`: select its account, sign, submit and wait for confirmation.

## Parameters

### req

[`VoteRequest`](../interfaces/VoteRequest.md)

The vote.

### deps

[`VoteDeps`](../interfaces/VoteDeps.md)

Wallet and algod collaborators.

## Returns

`Promise`\<`string`\>

The confirmed transaction id.
