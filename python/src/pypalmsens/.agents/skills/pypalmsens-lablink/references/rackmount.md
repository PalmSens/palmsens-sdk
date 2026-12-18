# RackMount 16CH

A 16-channel rack potentiostat with an embedded Lablink hub, so every API call is the Lablink API. Hardware
wiring, specifications and maintenance belong to the operator's manual, not this file.

The facts that surprise people:

- **Channels are instruments.** `session.list_instruments()` returns one `Instrument` per channel,
  identified by module serial number — not one instrument with 16 channels. There is no "channel index"
  argument anywhere in Lablink; you claim, configure and start each serial separately.
- **No Wi-Fi and no hotspot mode.** The RM16 joins over Ethernet/DHCP only, so unlike a standalone Hub it
  has no fixed direct-connect address. Read the IP from the front display, try `http://lablink.local`, or
  `await lablink.discover(timeout=10)` (`ip_version` is positional, default `'all'`).
- **Serial number is on the rear panel** — how you tell several units apart in a rack.
- **Connector mapping.** Four front DB25 connectors serve four channels each (connector 1 → channels 1–4,
  connector 4 → 13–16). To map a Discovery serial back to a connector, read the multichannel fields on
  `await instrument.get_info()` (e.g. `MultiChannelId`, `MultiChannelIndex`,
  `BelongsToMultiChannelInstrument`) — treat `instrument.info` as a cache and refresh with
  `session.list_instruments()` or `get_info()` first.
- **Batch runs fail per channel.** `await claims.start_measurement(...)` is all-or-nothing, but the
  awaited batch result holds, per job, either a `Measurement` or the exception that job raised — see
  [lablink-api.md](lablink-api.md).
- **Sync wiring is hardware-side, and the hub does not use it.** The rear `Master`/`Slave` switch and the
  `Out`→`In` link cables are set up per the operator's manual, and the main channel is channel 1 of the
  master unit. In software, `configure(multichannel_role='main' | 'follower')` is all that is honoured;
  the hub currently ignores `general={'use_hardware_sync': True}`, so do not promise simultaneous starts.
  True hardware-synced multichannel runs need direct control with `InstrumentPoolAsync` on a single
  multichannel instrument (see the `pypalmsens` skill), not Lablink across daisy-chained RM16 units.
