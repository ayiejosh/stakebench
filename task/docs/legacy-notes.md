# TLM1 (legacy, retired)

magic "TLM1", count u16 BE, 12-byte records: id u16 BE, ts u32 BE (seconds),
value u32 BE (whole units), flags u8, reserved u8. No checksum. Not used now.
