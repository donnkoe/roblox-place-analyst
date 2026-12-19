# Does the shortcut stay worth taking?

**Prompt** · “I have a small island and no art budget. What can I learn from Natural Disaster Survival? Give me one route decision to prototype and a free tree pack.”

**Build first** · Mark a short pier and a longer ridge with grey blocks. Show a tide warning halfway to the fork. Watch whether players change route without a tutorial. Keep the sky clear and omit decoration until the choice works.

## What the sources establish

Checked 18 December 2026. This is a focused desk review using public metadata and written guides. No live session, video playback or Studio test was performed.

| Claim | Evidence |
|---|---|
| **Verified** · [Natural Disaster Survival](https://www.roblox.com/games/189707/Natural-Disaster-Survival) by Stickmasterluke has root place 189707 and universe 65241. | [Place lookup](https://apis.roblox.com/universes/v1/places/189707/universe) and [game metadata](https://games.roblox.com/v1/games?universeIds=65241) |
| **Verified in secondary sources** · Players enter a map, see a hazard warning, reposition and try to survive. Height can help during a flood and become a liability when structures fail. | [Bloxism round guide](https://bloxism.com/natural-disaster-survival/guides/how-rounds-work) and [Walkthrough Wizard's flood guide](https://walkthroughwizard.com/all-posts/simulation-games/roblox/how-to-survive-in-natural-disaster-survival-on-roblox/) |
| **Inferred** · A familiar map can stay interesting when a new warning changes the value of a route. | Compare route choices after alternating calm and rising tides. If players always choose the ridge, examine sightlines and route times. |
| **Unknown** · Original tree pack, exact warning timing in the current build and server code. | None of the checked sources establishes pack provenance or implementation. An author credit could settle the first question. |

## Original prototype · Beacon Run

Players carry a battery from a boathouse to a beacon. The pier wins on speed when the tide stays low. A rising tide closes the pier. The ridge costs time but always stays open. Delivering the battery lights the beacon for everyone. Missing the window resets the battery for another run.

```mermaid
flowchart LR
  A[Boathouse] --> B{Tide signal}
  B -->|Calm| C[Short pier]
  B -->|Rising| D[High ridge]
  C --> E[Beacon]
  D --> E
  C -->|Flooded| F[Return battery]
  F --> A
```

**Readability.** Put a water gauge at the fork, flash the pier lamps and show a rising arrow with a short audio cue. Keep the beacon visible from both approaches. Make the last turnaround possible before the pier closes.

**Similar asset.** [Classic Trees Pack](https://create.roblox.com/store/asset/2031925980) by TacticKitten, ID 2031925980. The [Store API](https://apis.roblox.com/toolbox-service/v1/items/details?assetIds=2031925980) listed it as free, with two tropical trees and three regular trees in the description, `hasScripts=false` and zero scripts in the instance counts. Metadata only. Check availability and inspect dependencies in isolation before use. Place tropical trees near the boathouse and regular trees along the ridge, outside the sightline. Start with two Parts for a trunk and crown.

**Local inventory.** The [synthetic XML sample](island.rbxmx) has five instances, one ModuleScript and two unique asset IDs. Two MeshParts reference the same ID. This is a parser example. It does not identify a tree pack or tell us how the island is laid out.

### Studio plan

| Location | Responsibility |
|---|---|
| Workspace / Routes | Pier, ridge, gauge and two interaction points |
| ServerScriptService / RunServiceController | Own round ID, phase, deadline, carrier and delivery state |
| ReplicatedStorage / RunState | Replicate the current phase and deadline for late joiners |
| StarterPlayerScripts / TideView | Render gauge, sound and the next objective |

The server tracks one active battery and one team score per session. A player requests delivery at the beacon. Resolve player identity from the event, then check the current round, time, carrier and proximity. Mark the battery delivered before any yielding operation. Broadcast the result. A departing carrier returns the battery to the boathouse. Keep permanent saves out of the first test.

```lua
-- Proposed server pseudocode
if requestRound ~= round.id or round.phase ~= "Running" then return end
if round.carrier ~= player or round.delivered then return end
if now() >= round.deadline or not nearBeacon(player) then return end
round.delivered = true
round.carrier = nil
teamScore += 1
publishState()
```

### Test sequence

1. **Greybox** · Time both routes. During calm water the pier should beat the ridge. After a warning, a player who turns at the fork should still reach the beacon in time.
2. **Failure and reset** · Stay on the flooded pier. The battery returns and no point is awarded. Finish the next run to confirm the previous failure does not block delivery.
3. **Two clients** · Request delivery twice and try it as the non-carrier. Expect exactly one point. Disconnect the carrier during the next run. The second player must be able to pick up the returned battery.
4. **Later** · Add trees only after the beacon stays visible on both approaches. Defer shops, persistent rewards and additional maps.

**Open question** · Is the signal early enough? Give five new players a calm run and a rising-tide run. If fewer than four switch to the ridge before flooding, move the cue closer to spawn and repeat. This is a proposed threshold, not a measured result.
