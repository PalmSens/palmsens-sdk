# RackMount 16CH

A 16-channel rack potentiostat with an embedded Lablink hub; each channel is an EmStat4 LR or EmStat Pico XR
module. Hardware wiring, specifications and maintenance are in the operator's manual, not the API.

The facts that surprise people:

- **Channels are instruments.** `session.list_instruments()` returns one `Instrument` per channel, identified
  by module serial number — not one instrument with channels.
- **No Wi-Fi and no hotspot mode.** The RM16 joins via Ethernet/DHCP only, so unlike the Hub there is no
  fixed direct-connect address. Get the IP from the front display, `http://lablink.local`, or
  `await lablink.discover(ip_version='v4')`.
- **Serial number is on the rear panel**, which is how several units are told apart.
- **Connector mapping.** The four front DB25 connectors each serve four channels (connector 1 = 1-4, and so
  on). Map a serial back to a connector and channel with `MultiChannelId`, `MultiChannelIndex` and
  `BelongsToMultiChannelInstrument` on `instrument.info`, refreshed by `list_instruments()` or
  `instrument.get_info()`.
- **Batch runs return per-channel exceptions** — see [lablink-api.md](lablink-api.md).
- **Sync wiring is hardware-side.** Daisy-chain units with the link cables (`Out` → `In`), exactly one rear
  switch on `Master` and the rest on `Slave`; the main channel is channel 1 of the master device. Set
  `general={'use_hardware_sync': True}`, assign roles with `configure(multichannel_role=...)`, and start
  followers before the main channel. The hub currently ignores the sync flag, so do not promise simultaneous
  starts.
